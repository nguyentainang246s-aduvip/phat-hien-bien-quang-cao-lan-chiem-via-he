"""Kiểm chứng ngoại tuyến phiên Pi 4 ngày 26/12/2026. Python 3.11+, không chạy mô hình."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SESSION = "Phien_20261226_013923_577476"
ARCHIVES = {
    "ngan_20261226_014034_187007.zip": "d74a20b0ceb86bd59ac90313da0afaadbeacea4ab128bc8b492dea0a2b5ae2a5",
    "ben_20261226_014551_917300.zip": "9349e9c8f933b1a76712d99379840bebb88d3968ce0cfb91f37b52502b023963",
    "OK_20261226_015655_416769.zip": "c03795bda56533f9b3f9cb310482320423efe5b41d417e7debff70762b889d9e",
}
PACKS = {
    "DATN_PI4.zip": "0b4b247473befaeed09f997486c1f2a2d604d7e8dd03bcf2b4873fb7754335ff",
    "DO_ANH_V15.zip": "166d3f26648e6d3ca80942351da7967ee056561ec5cbeff43238240f572b9652",
}
BOARD = "Raspberry Pi 4 Model B Rev 1.5"
CPU = ["CPUExecutionProvider"]


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_zip(path, expected):
    check(digest(path.read_bytes()) == expected, f"SHA-256: {path.name}")
    with ZipFile(path) as z:
        check(z.testzip() is None, f"CRC: {path.name}")
        items = {}
        for entry in z.infolist():
            if entry.is_dir():
                continue
            # Không ghi thành viên ZIP ra đĩa. Bỏ một cấp thư mục bao ngoài.
            key = entry.filename.partition("/")[2] or entry.filename
            check(key not in items, f"Trùng đường dẫn: {key}")
            items[key] = z.read(entry)
    return items


def sums(raw):
    return {line[66:]: line[:64] for line in raw.decode("utf-8-sig").splitlines() if line}


def pack(path, count):
    data = read_zip(path, PACKS[path.name])
    files = sums(data["SHA256SUMS"])
    check(len(files) == count and all(digest(data[n]) == h for n, h in files.items()), path.name)
    return data


def table(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def video(data, inputs, stage):
    short = stage == "A"
    expected = ({f"{i}_{name}" for i in (1,2,3) for name in ("pi4","standard","highres")}
                | {"video1_on","video1_off"} if short else {"paced_on","paced_off"})
    rows = table(data["tong_hop.csv"])
    check(len(rows) == len(expected) and {r["job"] for r in rows} == expected, stage)
    check(data["trang_thai.txt"].decode().strip() == f"DA_DO_XONG {len(rows)}/{len(rows)}", stage)
    for key in ("SHA256SUMS", "PHIEN_BAN.txt"):
        check(data[key] == inputs[key], key)
    packages = {s.strip() for s in inputs["deploy/pi4/requirements-pi4.txt"].decode().splitlines() if "==" in s}
    check(len(packages) == 12 and packages == set(data["packages.txt"].decode().splitlines()), "packages")
    for brief in rows:
        job = brief["job"]
        d = json.loads(data[job + "/pi4_hardware_benchmark.json"])
        roi = json.loads(data[job + "/roi.json"])
        p, = d["profiles"]
        alternate = job.startswith(("video1","paced"))
        source = "data/videos/video test.mp4" if alternate else "data/videos/videotesst2.mp4"
        region = "configs/roi_video_test_version_b.json" if alternate else "configs/roi_videotesst2.json"
        files = ["models/best.onnx", "configs/settings.yaml", "configs/bytetrack_custom.yaml", source, region]
        check((d["model_path"], d["video_path"], d["roi_path"]) == (files[0],source,region)
              and d["sha256"] == {f:digest(inputs[f]) for f in files}, job + " input")
        check(d["host"]["board_model"] == BOARD and d["host"]["machine"] == "aarch64"
              and d["label"] == "MEASURED_ON_PI4" and d["runtime"] == "ONNX Runtime 1.23.2"
              and p["providers"] == CPU, job + " host")
        check(p["mode"] == ("throughput" if short else "paced") and p["source_fps"] == 24
              and p["frames_processed"] == (240 if short else 7200)
              and (short or (p["duration_requested_sec"] == 300 and p["elapsed_sec"] >= 300
                             and p["rewinds"] == 29)), job + " video")
        check(p["frame_skip"] == (2 if job.endswith("standard") else 11)
              and p["imgsz"] == (960 if job.endswith("highres") else 640), job + " profile")
        check(not p["configuration"]["roi_crop_enabled"] and not roi["roi_recheck_failed"]
              and p["configuration"]["roi_recheck_enabled"] == roi["roi_recheck_requested"] == job.endswith("_on")
              and roi["roi_recheck_calls"] == int(brief["calls"]), job + " ROI")
        check(p["journal_mode"] == "wal" and not p["save_failures"] and
              p["verified_records"] == p["confirmed_alerts_saved"] == p["decoded_images"]/3, job + " IO")
        for key in brief.keys() & p.keys():
            check(brief[key] == str(p[key]), job + " " + key)
        n, frames, seconds = p["inference_count"], p["frames_processed"], p["elapsed_sec"]
        check(n == sum(p["sizes_used"].values()) == math.ceil(frames/(p["frame_skip"]+1))
              and p["inferred_frames_measured"] == n-1, job + " count")
        target = p["source_fps"]/(p["frame_skip"]+1)
        budget = 1000/target
        ratio = 1 if short else 0.99
        meets = (n/seconds >= target*ratio and frames/seconds >= p["source_fps"]*ratio
                 and p["infer_latency_p95_ms"] <= budget)
        check(target == p["target_infer_hz"] and budget == p["budget_ms_per_infer"]
              and abs(n/seconds-p["actual_infer_hz"])<0.001
              and abs(frames/seconds-p["effective_throughput_fps"])<0.001
              and meets == p["meets_file_rate"], job + " rate")
        samples = p["samples"]
        check(samples[-1]["frames"] == frames and samples[-1]["inferences"] == n, job + " samples")
        spans = [b["time_s"]-a["time_s"] for a,b in zip(samples,samples[1:])]
        cpu = sum(dt*it["cpu_percent"] for dt,it in zip(spans,samples[1:]))/sum(spans)
        check(min(spans) >= 0 and round(cpu,2) == p["cpu_percent_mean"] and
              max(x["rss_mib"] for x in samples) == p["rss_peak_mib"] and
              max(x["soc_temp_c"] for x in samples) == p["soc_temp_peak_c"] and
              all(x["throttled"] == "0x0" for x in samples), job + " sensors")
        yield dict(stage=stage, job=job, video=source.split("/")[-1], fps=p["effective_throughput_fps"],
                   elapsed_s=seconds, n640=p["sizes_used"].get("640",0), n960=p["sizes_used"].get("960",0),
                   budget_ms=budget, mean_ms=p["infer_latency_mean_ms"], p95_over_budget_ms=round(p["infer_latency_p95_ms"]-budget,3),
                   flags_sampled=len(samples), duplicate_alerts=p["duplicate_alerts"], **{k:v for k,v in brief.items() if k!="job"})


def percentile(values, pct):
    seq = sorted(values)
    i = (len(seq)-1)*pct/100
    return (seq[int(i)] + (i%1)*(seq[math.ceil(i)]-seq[int(i)]))/1e6


def images(data, inputs):
    run, finish = (json.loads(data[k+".json"]) for k in ("run","complete"))
    for key, h in finish["files"].items():
        check(h == digest(data[key]), key)
    check(data["inputs.json"] == inputs["manifest.json"] and
          digest(data["inputs.json"]) == run["manifest_sha256"], "C manifest")
    m = json.loads(data["inputs.json"])
    check(run["config"] == dict(threads=4,require_pi4=True,seconds=0,images=198,warmup=20,rounds=3)
          and finish["mode"] == run["mode"] == "AUDITED_VALID" and m["mode"] == "audited", "C run")
    names = sorted(m["images"])
    check(len(names) == 198 and all(digest(inputs["images/"+i]) == m["images"][i] for i in names), "198 images")
    ref = ROOT/"docs/reports/ssdlite_v15"
    sources = json.loads((ref/"sources.json").read_bytes())
    valid = {(r["model"],int(r["eval_px"])):r for r in table((ref/"valid.csv").read_bytes()) if r["format"]=="onnx"}
    summary = table(data["summary.csv"])
    check(len(valid) == len(summary) == finish["profiles"] == 10
          and set(valid) == {tuple(x) for x in run["profiles"]} ==
          {(r["model"],int(r["px"])) for r in summary}, "C profiles")
    for model, px in sorted(valid, key=lambda k:(k[1],k[0])):
        row, = [r for r in summary if r["model"] == model and int(r["px"]) == px]
        label = f"{model}_{px}"
        meta = json.loads(data[label+".json"])
        raw = data[label+".csv"]
        check(meta["host"]["board"] == BOARD and meta["host"]["device"] == "PI4_ARM64"
              and meta["providers"] == CPU and meta["config"] == run["config"]
              and meta["manifest_sha256"] == run["manifest_sha256"] and
              meta["model_sha256"] == m["models"][model]["sha256"] == sources[model]["onnx"]
              == digest(inputs[f"models/{model}.onnx"]) and digest(raw)==meta["samples_sha256"], label)
        items = table(raw)
        check(len(items)==594 and len(meta["rounds"])==3 and
              [(int(r["trial"]),r["image"]) for r in items] == [(t,i) for t in (1,2,3) for i in names], label+" order")
        ns = [int(r["total_ns"]) for r in items]
        check(all(t == sum(int(r[k+"_ns"]) for k in ("pre","ort","post")) and t>0 for t,r in zip(ns,items)), label+" times")
        rounds = meta["rounds"]
        wall = sum(t["wall_ns"] for t in rounds)
        sensors = meta["sensors"]
        check(len(sensors)==5 and all(s["throttled"]=="0x0" for s in sensors), label+" flags")
        values = dict(total_fps=1e9*len(ns)/sum(ns), wall_fps=1e9*len(ns)/wall, samples=len(ns),
                      total_mean_ms=sum(ns)/len(ns)/1e6, peak_c=max(s["temperature_c"] for s in sensors),
                      rss_peak_mib=max(int(r["rss_bytes"]) for r in items)/2**20,
                      cpu_system_pct=sum(r["wall_ns"]*r["system_pct"] for r in rounds)/wall)
        for q in (50,95,99):
            values[f"total_p{q}_ms"] = percentile(ns,q)
        for k, value in values.items():
            check(math.isclose(float(row[k]),value,rel_tol=1e-9), label+" "+k)
        val = valid[model,px]
        check(int(val["tp"])+int(val["fn"])==598 and val["passed"]=="True" and
              math.isclose(float(val["f1"]),2*int(val["tp"])/(2*int(val["tp"])+int(val["fp"])+int(val["fn"]))), label+" F1")
        yield dict(model=model, px=px, **values, flags_sampled=len(sensors),
                   valid_f1_pct=100*float(val["f1"]),valid_ap50_95_pct=100*float(val["ap"]),
                   valid_small_tp=val["small_tp"],onnx_sha256=meta["model_sha256"])

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path, help="Thư mục Do_Pi4_ABC_20261226 hoặc thư mục Phien bên trong")
    ap.add_argument("--out", type=Path, help="Thư mục mới. Mặc định chỉ kiểm tra")
    ap.add_argument("--packs", type=Path, help="Thư mục chứa cả hai ZIP đầu vào nếu không lưu trong docs")
    args = ap.parse_args()
    source = args.folder / SESSION if (args.folder/SESSION).is_dir() else args.folder
    check(sums((source/"SHA256SUMS.txt").read_bytes()) == ARCHIVES, "SHA256SUMS.txt")
    log = (source/"tien_trinh.log").read_text("utf8")
    check(all(f"SHA256 OK {name} {sha}" in log for name,sha in ARCHIVES.items()), "Transfer")
    a,b,c = (read_zip(source/k,v) for k,v in ARCHIVES.items())
    v = pack((args.packs or ROOT/"docs/huong_dan_pi4_v15")/"DATN_PI4.zip",67)
    i = pack((args.packs or ROOT/"docs/reports/ssdlite_v15")/"DO_ANH_V15.zip",209)
    check(v["models/best.onnx"] == i["models/B_11n.onnx"] == (ROOT/"models/best.onnx").read_bytes(), "YOLO11n")
    diffs = [name for name,value in v.items() if (ROOT/name).is_file() and (ROOT/name).read_bytes()!=value]
    print("OK: 3 archives, 2 packages, YOLO11n", digest(v["models/best.onnx"]))
    vs = list(video(a,v,"A")) + list(video(b,v,"B"))
    ims = list(images(c,i))
    print("OK:",len(vs),"video runs,",len(ims),"image profiles,",sum(row["samples"] for row in ims),"samples")
    print("Video P50/P95 read from JSON and checked against CSV, no raw per-call video latency series.")
    report = dict(input_sha256=PACKS,result_sha256=ARCHIVES,
                  video_version=v["PHIEN_BAN.txt"].decode().splitlines(), onnx_sha256=digest(v["models/best.onnx"]),
                  differences_from_current_files=diffs, video_pass=sum(x["meets_file_rate"]=="True" for x in vs),
                  sensor_samples={k:sum(row["flags_sampled"] for row in vs if row["stage"]==k) for k in "AB"},
                  nonzero_flags=0, images_samples=sum(row["samples"] for row in ims), medians_a={})
    report["sensor_samples"]["C"]=sum(r["flags_sampled"] for r in ims)
    for key in ["pi4","standard","highres"]:
        group = [r for r in vs if r["job"].endswith("_"+key)]
        report["medians_a"][key]={f:median(float(r[f]) for r in group) for f in
             ("fps","actual_infer_hz","infer_latency_p95_ms","cpu_percent_mean","rss_peak_mib","soc_temp_peak_c")}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if args.out:
        resources = []
        for job in ("paced_off", "paced_on"):
            profile, = json.loads(b[job+"/pi4_hardware_benchmark.json"])["profiles"]
            resources.extend(dict(job=job, **sample) for sample in profile["samples"])
        args.out.mkdir(parents=True, exist_ok=False)
        for name,rows in [("video_AB",vs), ("anh_C",ims), ("tai_nguyen_B",resources)]:
            with (args.out/(name+".csv")).open("x",encoding="utf-8-sig",newline="") as fp:
                writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        (args.out/"kiem_chung.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
