"""Validate 26.6.24 → 25 → 26 provenance before joining scores."""
from collections import Counter, defaultdict
import math
from pathlib import Path

from decision27 import ROOT, REPORTS, POLICY, RUNS, SIZES, bench, prepare, read, sha, check, same
import verify_report as cpu25

VIDEO = REPORTS / "muc_26_6_26"
RATES = (POLICY["primary_hz"], POLICY["sensitivity_hz"])
GT = read(ROOT / "configs/ground_truth/v1.1/labels.json")
LABELS = {(g["video_id"], g["object_id"]): g["ground_truth_label"] for g in GT["ground_truth_items"]}
REG = {f"S{r['scene']:02}": r for r in read(REPORTS / "muc_13_4/inputs.json")["cases"]}
GRID = {(k,h) for k in RUNS for h in RATES}
CLIPS = set(GT["video_sources"]) | set(REG)


def files(root, stamp, required):
    items = read(root/stamp)["files"]
    check(set(required) <= set(items), "Thiếu chứng từ " + stamp)
    for name, digest in items.items():
        check(Path(name).name == name and sha(root/name) == digest, "Sai SHA-256 " + name)


def cpu(root, audit_sha, hashes):
    run = read(root/"run.json")
    m = read(root/"inputs.json")
    check(run["mode"] == "AUDITED_VALID" and m["mode"] == "audited", "Không xếp hạng TRIAL hoặc QUICK")
    check(m["version"] == "26.6.25" and m["audit_sha256"] == audit_sha and
          m["fit_sha256"] == prepare.P["dataset"]["sha256"] and m["metrics"] == prepare.P["metrics"]
          and {k:x["sha256"] for k,x in m["models"].items()} == hashes
          and len(m["images"]) == 198, "Sai mô hình hoặc nguồn đo CPU")
    cfg = run["config"]
    check((cfg["threads"], cfg["images"], cfg["rounds"], cfg["warmup"], cfg["seconds"]) ==
          (4, 198, 3, 20, 0) and run["profiles"] == [list(p) for p in bench.plan(m)],
          "Cần 10 cấu hình chuẩn, 4 luồng, 20 khởi động, 3 vòng valid")
    needed = {"summary.csv","inputs.json","run.json"}
    needed.update(f"{k}_{px}.{ext}" for k,px in run["profiles"] for ext in ("json","csv"))
    files(root, "complete.json", needed)
    cpu25.verify(root)
    host, rows = None, {}
    for r in cpu25.table(root/"summary.csv"):
        k, px = r["model"], int(r["px"])
        log = read(root/f"{k}_{px}.json")
        host = host or log["host"]
        check(log["host"] == host and log["model"] == k and log["size"] == px
              and log["config"] == cfg and log["manifest_sha256"] == run["manifest_sha256"]
              and int(r["samples"]) == 594 and len(log["rounds"]) == int(r["rounds"]) == 3
              and int(r["threads"]) == 4, "Điều kiện đo CPU khác nhau")
        rows[k, px] = {field:float(r[field]) for field in ("total_fps","total_p95_ms","rss_peak_mib")}
        check(all(math.isfinite(v) and v > 0 for v in rows[k,px].values()), "Số đo CPU không hợp lệ")
    return rows, run["manifest_sha256"], host


def video_source(root, audit_sha, hashes, manifest_sha):
    v = read(root/"inputs.json")
    check(v["mode"] == "audited", "Video TRIAL không tham gia xếp hạng")
    check(v["audit_sha"] == audit_sha and v["pack_sha"] == manifest_sha
          and {k:x["sha"] for k,x in v["models"].items()} == hashes, "Khác audit hoặc ONNX giữa CPU và video")
    check(len(v["rates"]) == 2 and set(v["rates"]) == set(RATES) and set(v["cases"]) == CLIPS,
          "Thiếu 13 video hoặc hai nhịp")
    for name,c in v["cases"].items():
        src = GT["video_sources"].get(name)
        expected = ("gt",src["sha256"],src["roi_sha256"],src["total_frames"]) if src else (
            "regression",REG[name]["sha"],REG[name]["roi_sha"],REG[name]["frames"])
        check((c["role"],c["sha"],c["roi_sha"],c["frames"]) == expected and c["fps"] == 24, name)
    config = {k.replace("\\","/"):h for k,h in v["config"].items()}
    for name in ("configs/settings.yaml","configs/bytetrack_custom.yaml","docs/reports/muc_26_6_26/video26.py",
                 "src/evaluation/scoring.py","src/tracking/verifier.py","src/tracking/tracker.py"):
        check(config[name] == sha(ROOT/name), "Thay đổi mã hoặc cấu hình " + name)
    for name,digest in config.items():
        p = (ROOT/name).resolve()
        check(p.is_relative_to(ROOT) and p.suffix in (".py",".json",".yaml") and sha(p)==digest,name)
    need = {"inputs.json","index.json","capture.json","provenance.json","monitor.json","writes.csv",
            "gt.csv","official.csv","regression.csv","truck.csv","timing.csv","events.csv"}
    files(root, "checksums.json", need)
    pr, mon = read(root/"provenance.json"), read(root/"monitor.json")
    check(read(root/"checksums.json")["report_script"] == sha(VIDEO/"report26.py")
          and read(root/"capture.json") == dict(inputs=sha(root/"inputs.json"), index=sha(root/"index.json"))
          and pr["mode"] == "audited" and pr["capture"] == mon["capture"] == sha(root/"capture.json")
          and pr["score"] == sha(VIDEO/"score26.py") and pr["verify"] == sha(VIDEO/"verify26.py")
          and mon["monitor"] == sha(VIDEO/"monitor26.py") and mon["app"] == sha(ROOT/"main.py"),
          "Sai phiên chấm hoặc monitor")
    for name in ("gt","official","regression","truck","timing","events"):
        check(pr["files"][name] == sha(root/(name+".csv")), name)
    tags = {f"{k}/{h}/{n}" for k,h in GRID for n in CLIPS}
    check(set(read(root/"index.json")) == {t+".json" for t in tags} and set(mon["runs"]) == tags,
          "Cần 156 lượt video và 156 lượt ghi")
    return v, mon["runs"]


def indexed(root, name, by_scene=False):
    result = {}
    for r in cpu25.table(root/(name+".csv")):
        key = (r["model"],int(r["hz"]))
        if by_scene:
            key += (r["scene"],)
        check(r["mode"] == "audited" and key not in result, "Trùng hoặc sai chế độ " + name)
        result[key] = r
    expected = {(k,h,n) for k,h in GRID for n in CLIPS} if by_scene else GRID
    check(set(result) == expected, "Sai ma trận " + name)
    return result


def official(rows):
    labels, counts, by_clip = {}, Counter(), defaultdict(Counter)
    for r in rows:
        video, obj, result = r["video_id"], r["object_id"], r["eval_result"]
        check(video in GT["video_sources"], video)
        if r["row_type"] == "ground_truth":
            label = LABELS[video,obj]
            check((video,obj) not in labels and r["gt_label"] == label
                  and result in (("TP","FN") if label=="VIOLATION" else ("TN","FP")), obj)
            labels[video,obj] = label
        else:
            check(r["row_type"] == "unmatched_alert" and result == "FP", obj)
        counts[result.lower()] += 1
        by_clip[video][result.lower()] += 1
    check(labels == LABELS, "Cần đủ đúng 45 nhãn v1.1")
    return counts, by_clip


def f1(c):
    return 2*c["tp"]/(2*c["tp"]+c["fp"]+c["fn"])


def video(root, audit_sha, hashes, manifest_sha):
    meta, mon = video_source(root,audit_sha,hashes,manifest_sha)
    gt, truck, reg = (indexed(root,n) for n in ("gt","truck","regression"))
    times, writes = (indexed(root,n,True) for n in ("timing","writes"))
    official_rows, events = defaultdict(list), defaultdict(list)
    for r in cpu25.table(root/"official.csv"):
        key = (r["model"],int(r["hz"]))
        check(r["mode"]=="audited" and key in GRID,"Sai nhóm GT")
        official_rows[key].append(r)
    for r in cpu25.table(root/"events.csv"):
        key = (r["model"],int(r["hz"]),r["scene"])
        check(r["mode"]=="audited" and key in times and r["role"]==meta["cases"][r["scene"]]["role"],
              "Sai nguồn sự kiện")
        events[key].append(r)
    results = {}
    for key in sorted(GRID):
        k,h = key
        g,t,b = gt[key],truck[key],reg[key]
        c, clips = official(official_rows[key])
        check(int(g["clips"]) == 6 and int(g["targets"]) == 43 and int(g["small_n"]) == 9 and
              all(c[a] == int(g[a]) for a in ("tp","fp","fn","tn")) and same(float(g["f1"]),f1(c)),
              "Sai F1 hoặc số nhãn GT")
        check((int(b["clips"]),int(b["targets"]),int(b["small_n"])) == (7,16,3),"Sai tập hồi quy")
        counts, saved, duplicates = Counter(), 0, 0
        hits, saved_hits = 0, 0
        for n in CLIPS:
            tag = f"{k}/{h}/{n}"
            idx = (k,h,n)
            x,w,m = times[idx],writes[idx],mon[tag]
            case = meta["cases"][n]
            frames = case["frames"]
            steps = frames*h//24
            check(x["role"] == w["role"] == case["role"] and int(w["frames"]) == int(x["frames"]) == frames
                  and int(x["steps"]) == steps and sum(int(x["n"+str(s)]) for s in SIZES[k]) == steps,
                  "Sai bước xử lý " + tag)
            calls = m["calls"]
            check(len(events[idx]) == int(x["alerts"]) == int(w["emitted"]) == len(calls)
                  and all(r["ok"] and r["saved"]+r["duplicate"]==1 for r in calls)
                  and [int(e["track"]) for e in events[idx]] == [r["id"] for r in calls]
                  and sum(r["saved"] for r in calls) == len(m["records"]) == int(w["saved"])
                  and sum(r["duplicate"] for r in calls) == int(w["dedup"])
                  and w["db_sha"] == m["db_sha"] and int(w["jpeg_verified"]) == 3*len(m["records"]),
                  "Ghi hồ sơ không khớp " + tag)
            if case["role"] == "gt":
                for event, call in zip(events[idx],calls):
                    if event["kind"] == "hit":
                        check(LABELS[n,event["assigned"]] == "VIOLATION", "Ghép sai nhãn dương")
                        hits += 1
                        saved_hits += call["saved"]
            counts[case["role"]] += len(calls)
            saved += len(m["records"])
            duplicates += int(w["dedup"])
        check(counts["gt"] == int(g["alerts"]) and counts["regression"] == int(b["alerts"]),
              "Sai tổng cảnh báo")
        check(hits == int(g["hits"]) and hits+int(g["event_fp"]) == counts["gt"]
              and hits+int(g["event_fn"]) == 43, "Sai số sự kiện GT")
        results[key] = dict(model=k,hz=h,saved_gt_hits=saved_hits,**{a:c[a] for a in ("tp","fp","fn","tn")},video_f1=f1(c),
            small_gt_tp=int(g["small_tp"]),event_fp=int(g["event_fp"]),event_fn=int(g["event_fn"]),
            truck_alerts=int(t["truck_alerts"]),truck_raw=int(t["raw_truck_boxes"]),
            regression_hits=int(b["hits"]),moving=int(b["moving"]),outside=int(b["outside"]),
            unmatched=int(b["unmatched"]),review=int(b["review"]),repeats=int(b["duplicates"]),
            switches=int(b["switches"]),id_before=t["id_pre"],id_after=t["id_back"],
            saved=saved,dedup=duplicates,without={n:f1(c-clips[n]) for n in sorted(clips)})
    return results
