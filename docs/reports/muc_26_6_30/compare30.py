"""26.6.30. Check the four B runs independently of the six-run selection."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "muc_26_6_27"))
from decision27 import ROOT, verify_policy, check, read, sha
import evidence27 as ev
from verify_report import table

GROUP = HERE / "group_b"
OLD = ev.VIDEO / "trial_local"
AUDIT = HERE.parent / "muc_26_6_29/group_b/audit.json"
MODELS = {"B_v8n":"YOLOv8n", "B_11n":"YOLO11n", "B_12n":"YOLO12n", "B_26n":"YOLO26n"}
RATES = (2, 8)
ONE = ("gt", "regression", "truck")
DETAIL = ("official", "events", "timing", "writes", "items", "timeline", "candidates")


def verify():
    verify_policy()
    meta = read(GROUP/"inputs.json")
    audit = read(AUDIT)
    check(meta["mode"] == "audited" and meta["audit_sha"] == sha(AUDIT)
          and audit["dataset"] == "v15_1_final" and set(meta["models"]) == set(MODELS)
          and set(meta["rates"]) == set(RATES) == set(ev.RATES)
          and set(meta["cases"]) == ev.CLIPS, "Sai nguồn đo nhóm B")
    for key, m in meta["models"].items():
        a = audit["runs"][key]
        check(a["status"] == "ok" and a["hashes"]["best.onnx"] == m["sha"], key)
    old = read(OLD/"inputs.json")
    check(old["mode"] == "trial" and old["models"]["B_26n"]["sha"] == sha(ROOT/"models/best.onnx")
          and all(old[k] == meta[k] for k in ("cases","versions","platform","cv2","config")), "Mốc so sánh đã đổi")
    for p, digest in meta["config"].items():
        check(sha(ROOT/p.replace("\\","/")) == digest, p)
    for n, c in meta["cases"].items():
        src = ev.GT["video_sources"].get(n)
        expected = ("gt", src["sha256"], src["roi_sha256"], src["total_frames"]) if src else (
            "regression", ev.REG[n]["sha"], ev.REG[n]["roi_sha"], ev.REG[n]["frames"])
        check((c["role"], c["sha"], c["roi_sha"], c["frames"]) == expected and c["fps"] == 24, n)
    need = {"inputs.json","index.json","capture.json","monitor.json","provenance.json","traces.zip"}
    ev.files(OLD,"checksums.json",{"gt.csv","regression.csv","inputs.json"})
    ev.files(GROUP,"checksums.json",need | {f"{n}.csv" for n in ONE+DETAIL})
    pr, mon = read(GROUP/"provenance.json"), read(GROUP/"monitor.json")
    check(read(GROUP/"capture.json") == dict(inputs=sha(GROUP/"inputs.json"), index=sha(GROUP/"index.json"))
          and pr["capture"] == mon["capture"] == sha(GROUP/"capture.json")
          and mon["monitor"] == sha(ev.VIDEO/"monitor26.py") and mon["app"] == sha(ROOT/"main.py")
          and pr["score"] == sha(ev.VIDEO/"score26.py") and pr["verify"] == sha(ev.VIDEO/"verify26.py")
          and read(GROUP/"checksums.json")["report_script"] == sha(ev.VIDEO/"report26.py"), "Sai phiên đo")
    tags = {f"{k}/{h}/{n}" for k in MODELS for h in RATES for n in ev.CLIPS}
    index = read(GROUP/"index.json")
    check(set(mon["runs"]) == tags and set(index) == {t+".json" for t in tags}, "Thiếu phiên")
    with zipfile.ZipFile(GROUP/"traces.zip") as z:
        check(set(index) <= set(z.namelist()), "Thiếu trace")
        for path, digest in index.items():
            check(hashlib.sha256(z.read(path)).hexdigest() == digest, path)
    return meta, mon["runs"]


def collect():
    meta, runs = verify()
    tables = {n:table(GROUP/f"{n}.csv") for n in ONE+DETAIL}
    for n, rows in tables.items():
        check(all(r["mode"] == "audited" and r["model"] in MODELS and int(r["hz"]) in RATES for r in rows), n)
    totals, clips, saved_events = [], [], []
    for h in RATES:
        for k in MODELS:
            part = {n:[r for r in rows if r["model"] == k and int(r["hz"]) == h] for n,rows in tables.items()}
            (g,), (b,), (t,) = (part[n] for n in ONE)
            c, by_clip = ev.official(part["official"])
            check(all(c[n] == int(g[n]) for n in ("tp","fp","fn","tn"))
                  and abs(ev.f1(c)-float(g["f1"])) < 1e-12 and int(g["small_n"]) == 9
                  and int(b["targets"]) == 16 and int(b["small_n"]) == 3, "Sai chỉ số")
            check(len(part["timeline"]) == h*10 and len(part["items"]) == 74
                  and len(part["writes"]) == len(part["timing"]) == 13, "Thiếu dữ liệu chi tiết")
            batch = []
            for scene, case in meta["cases"].items():
                tag = f"{k}/{h}/{scene}"
                run = runs[tag]
                def subset(name):
                    return [r for r in part[name] if r["scene"] == scene]
                (w,), (x,), events = subset("writes"), subset("timing"), subset("events")
                calls = run["calls"]
                check(w["role"] == x["role"] == case["role"] and int(w["frames"]) == int(x["frames"]) == case["frames"]
                      and int(x["steps"]) == case["frames"]*h//24 == int(x["n640"])+int(x["n960"])
                      and len(events) == int(w["emitted"]) == len(calls) == int(x["alerts"])
                      and sum(r["saved"] for r in calls) == int(w["saved"]) == len(run["records"])
                      and sum(r["duplicate"] for r in calls) == int(w["dedup"])
                      and int(w["jpeg_verified"]) == 3*len(run["records"]) and run["db_sha"] == w["db_sha"], tag)
                for e, call in zip(events,calls):
                    check(call["ok"] and call["saved"]+call["duplicate"] == 1
                          and call["id"] == int(e["track"]) and call["box"] == json.loads(e["bbox"]), tag)
                    saved_events.append(dict(**e,saved=call["saved"],dedup=call["duplicate"]))
                gt = case["role"] == "gt"
                targets = [i for i in subset("items") if i["group"] == ("VIOLATION" if gt else "inside")]
                missed = [i["ref"] for i in targets if (i["verdict"] == "FN" if gt else not int(i["emitted"]))]
                stats = {j:by_clip[scene][j] if gt else "" for j in ("tp","fp","fn","tn")}
                batch.append(dict(model=k,hz=h,scene=scene,role=case["role"],**stats,targets=len(targets),
                                  missed=" ".join(missed),emitted=len(events),saved=int(w["saved"]),
                                  dedup=int(w["dedup"]),jpeg=int(w["jpeg_verified"]),
                                  saved_hits=sum(call["saved"] for e,call in zip(events,calls) if e["kind"] == "hit"),
                                  steps=int(x["steps"]),n640=int(x["n640"]),n960=int(x["n960"])))
            clips.extend(batch)
            def total(key, role=None):
                return sum(i[key] for i in batch if role is None or i["role"] == role)
            for role,row in (("gt",g),("regression",b)):
                check(total("emitted",role) == int(row["alerts"]) and total("targets",role) == int(row["targets"])
                      and sorted(j for i in batch if i["role"] == role for j in i["missed"].split())
                      == sorted(json.loads(row["missed"])), role)
            totals.append(dict(model=k,hz=h,**{j:c[j] for j in ("tp","fp","fn","tn")},
                precision=c["tp"]/(c["tp"]+c["fp"]),recall=c["tp"]/43,f1=ev.f1(c),small_tp=int(g["small_tp"]),
                gt_emitted=total("emitted","gt"),gt_saved=total("saved","gt"),gt_saved_hits=total("saved_hits","gt"),
                reg_hits=int(b["hits"]),reg_small=int(b["small_hits"]),reg_emitted=total("emitted","regression"),
                reg_saved=total("saved","regression"),truck_raw=int(t["raw_truck_boxes"]),truck_alerts=int(t["truck_alerts"]),
                **{n:total(n) for n in ("steps","n640","n960","emitted","saved","dedup","jpeg")}))
    return totals, clips, saved_events, tables


def write_csv(name, rows):
    with (HERE/name).open("w",encoding="utf-8-sig",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    totals, clips, saved_events, tables = collect()
    write_csv("summary.csv", totals)
    write_csv("per_clip.csv", clips)
    write_csv("alerts.csv", saved_events)
    print(len(clips),"lượt đối chiếu ·", len(saved_events),"cảnh báo ·",sum(r["saved"] for r in totals),
          "hồ sơ ·",sum(r["jpeg"] for r in totals),"JPEG")
