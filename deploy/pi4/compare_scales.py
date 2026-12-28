"""Paired YOLO11n timing experiment. The parent and ZIP verifier need only Python 3.11+."""
import argparse
from contextlib import contextmanager
import csv
from datetime import datetime
from hashlib import sha256
from importlib.metadata import version
import io
import json
import math
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ORDER = "ABBAABBA"
SECONDS = 300
VIDEO = "data/videos/video test.mp4"
ROI = "configs/roi_video_test_version_b.json"
MODEL = "models/best.onnx"
PINS = {
    MODEL: "3314083d49cd96a08f1a98ca0d76d707540422118a04d4bbb064ffe03582cfef",
    VIDEO: "d37cb2f5605cebde85bb7b03213628753ed9305ba2626a5447e584608593e94e",
    ROI: "8c5840b81cd34eaa231a1ed9b7dfc2ad16b4668d8a4acb2c87b4d180bfb99c2c",
    "configs/settings.yaml": "0edd3b493e9f0c0f6ad46375c2d65cbe38ea41eb240309aa00618d1ad5fe9b51",
    "configs/bytetrack_custom.yaml": "1c25c9903e64d62b5c77f49de3d62c2eca6c86b3ab4d6d07ebc9334524cc299a",
}
PROTOCOL = "pi4_scales_v2"


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def is_pi():
    return (platform.system() == "Linux" and platform.machine().lower() in ("aarch64","arm64")
            and sys.maxsize > 2**32 and Path("/proc/device-tree/model").is_file()
            and Path("/proc/device-tree/model").read_bytes().startswith(b"Raspberry Pi 4 Model B"))


def require_pi():
    require(is_pi(), "Cần Raspberry Pi 4 Model B chạy Linux ARM64, Python 64 bit.")


def settings(mode):
    from deploy.pi4 import benchmark_pi4 as bench
    from utils.config_loader import with_overrides
    require(mode in ("A", "B"), "Chọn A hoặc B")
    cfg = with_overrides(bench.load_settings(), roi_recheck=True, roi_crop=False)
    zr = cfg["enhancements"]["zero_retraining"]
    require(cfg["detector"]["imgsz"] == 640 and zr["confirm_imgsz"] == 960
            and cfg["performance"]["pi4_frame_skip"] == 11, "Sai cấu hình Pi 4")
    zr["enable_multiscale_confirm"] = mode == "B"
    return cfg


def check_sizes(mode, sizes, actual):
    expected = {"A": {640}, "B": {640,960}}
    require(set(sizes) == expected[mode] and actual == (mode == "B"),
            "Không quan sát đúng cỡ của chế độ " + mode + ". Kiểm tra dự phòng ONNX.")


def p95(seq):
    if not seq:
        return None
    values = sorted(seq)
    pos = .95 * (len(values)-1)
    i = int(pos)
    return values[i] + (pos-i) * (values[math.ceil(pos)]-values[i])


def trace_stats(rows):
    steady = rows[1:]
    require(steady, "Thiếu lượt đo sau khởi động")
    result = {}
    for px in (None,640,960):
        suffix = f"_{px}" if px else ""
        times = [r["latency_ms"] for r in steady if not px or r["px"] == px]
        result["n"+suffix] = len(times)
        result["p95"+suffix+"_ms"] = p95(times)
        result["over_500"+suffix] = sum(t > 500 for t in times)
    result["over_pct"] = 100 * result["over_500"] / result["n"]
    result["over_with_roi"] = sum(r["latency_ms"] > 500 and r["roi_calls"] > 0 for r in steady)
    result["over_with_save"] = sum(r["latency_ms"] > 500 and r["saved"] > 0 for r in steady)
    return result


def paired_deltas(rows):
    require("".join(r["mode"] for r in rows) == ORDER, "Thiếu cặp hoặc sai thứ tự")
    deltas = []
    for index in range(0,len(rows),2):
        a,b = sorted(rows[index:index+2],key=lambda r:r["mode"])
        deltas.append(b["p95_ms"]-a["p95_ms"])
    return deltas


def manifest():
    data = (ROOT/"SHA256SUMS").read_bytes()
    expected = {s[66:]:s[:64] for s in data.decode("utf8").splitlines()}
    require(all(expected.get(k)==v for k,v in PINS.items()), "Sai gói thí nghiệm")
    for name, digest in expected.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest() == digest, "Tệp đã đổi: "+name)
    return data


def packages():
    return dict(line.split("==") for line in (ROOT/"deploy/pi4/requirements-pi4.txt").read_text("utf8").splitlines()
                if "==" in line and not line.startswith("#"))


def worker(path, mode, trial):
    if not trial:
        require_pi()
    from deploy.pi4 import benchmark_pi4 as bench
    from utils.config_loader import model_label
    cfg = settings(mode)
    name = bench.cpu_model(cfg)
    require(name == MODEL, "Đường dẫn ONNX sai")
    label = model_label(cfg, name, require_match=True)
    board = bench.read_board_model()
    require(trial or bench.is_raspberry_pi_host(board), "Sai thiết bị")
    start = datetime.now().astimezone().isoformat()
    trace = []
    p = bench.benchmark_profile(VIDEO, ROI, name, cfg, mode, 640, 11, max_frames=240,
                                duration=None if trial else SECONDS, pi4=not trial, trace=trace)
    result = dict(start=start, model=label, board=board, cpu=platform.machine(),
                  python=platform.python_version(), mode=mode, trial=trial, profile=p, trace=trace)
    path.write_text(encode(result),encoding="utf8")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)+"\n"


def inspect_run(r, mode, trial):
    p, trace = r["profile"], r["trace"]
    cfg = p["configuration"]
    require(r["trial"] is trial and r["mode"] == mode == p["profile_name"], "Sai chế độ")
    require(p["providers"] == ["CPUExecutionProvider"] and cfg["model"] == MODEL
            and cfg["roi_recheck_enabled"] and not cfg["roi_crop_enabled"]
            and p["frame_skip"] == cfg["frame_skip"] == 11 and p["source_fps"] == 24
            and cfg["imgsz"] == 640 and cfg["confirm_imgsz"] == 960 and p["source_frames"] == 240,
            "Sai mô hình, nhịp xử lý hoặc ROI")
    if trial:
        require(p["mode"] == "throughput" and p["frames_processed"] == 240, "Sai chạy thử")
    else:
        require(r["board"].startswith("Raspberry Pi 4 Model B") and r["cpu"] in ("aarch64","arm64")
                and p["mode"] == "paced" and p["duration_requested_sec"] == SECONDS
                and p["elapsed_sec"] >= SECONDS and p["throttled_nonzero"] is False
                and p["samples"] and all(s["soc_temp_c"] is not None and int(s["throttled"],16) == 0 for s in p["samples"]),
                "Kiểm tra thời lượng, thiết bị, nhiệt độ và cờ nguồn")
    sizes = [x["px"] for x in trace]
    check_sizes(mode, sizes, cfg["enable_multiscale_confirm"])
    frames = p["frames_processed"]
    require([x["frame"] for x in trace] == list(range(1,frames+1,12))
            and len(trace) == p["inference_count"] == p["inferred_frames_measured"]+1
            and len(trace) > 10 and p["sizes_used"] == {str(k):sizes.count(k) for k in set(sizes)},
            "Sai chuỗi khung hoặc kích thước")
    for row in trace:
        require(0 <= row["saved"] <= len(row["alerts"]) <= row["visible_count"]
                and row["coasted_count"] >= 0, "Sai số quan sát thật hoặc số cảnh báo")
        pieces = [row[k] for k in ("tracking_ms","overlay_verify_ms","record_stage_ms")]
        require(min(pieces) >= 0 and math.isclose(sum(pieces),row["latency_ms"],abs_tol=1e-6)
                and row["latency_ms"] > 0, "Sai thời gian thành phần")
    # The pinned clip must exercise the complete evidence path in both modes.
    require(p["journal_mode"] == "wal" and p["save_failures"] == 0 and p["verified_records"] > 0
            and 0 <= p["reference_images"] <= p["verified_records"]
            and sum(x["saved"] for x in trace) == p["verified_records"] == p["confirmed_alerts_saved"]
            and p["decoded_images"] == 3*p["verified_records"]
            and sum(len(x["alerts"]) for x in trace) == p["verified_records"]+p["duplicate_alerts"],
            "Sai số hồ sơ hoặc lỗi lưu ảnh")
    stats = trace_stats(trace)
    n, elapsed = len(trace),p["elapsed_sec"]
    hz, fps = n/elapsed,frames/elapsed
    limit = 1 if trial else .99
    meets = hz >= 2*limit and fps >= 24*limit and stats["p95_ms"] <= 500
    require(abs(stats["p95_ms"]-p["infer_latency_p95_ms"]) < .00051
            and abs(median(x["latency_ms"] for x in trace[1:])-p["infer_latency_p50_ms"]) < .00051
            and abs(hz-p["actual_infer_hz"]) < .001 and abs(fps-p["effective_throughput_fps"]) < .005
            and p["budget_ms_per_infer"] == 500 and p["meets_file_rate"] == meets,
            "Sai phân vị hoặc tiêu chí nhịp tệp")
    return dict(mode=mode, fps=p["effective_throughput_fps"],hz=p["actual_infer_hz"],
                first_ms=p["first_infer_ms"], p50_ms=p["infer_latency_p50_ms"], **stats,
                meets_file_rate=None if trial else meets, roi_calls=sum(x["roi_calls"] for x in trace),
                saved=p["verified_records"],reference_images=p["reference_images"],
                cpu_pct=p["cpu_percent_mean"],peak_mib=p["rss_peak_mib"],
                start_c=p["soc_temp_start_c"],peak_c=p["soc_temp_peak_c"])


def csv_bytes(rows):
    f = io.StringIO(newline="")
    writer = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode("utf-8-sig")


def aggregate(runs, trial):
    plan = "AB" if trial else ORDER
    require(len(runs) == len(plan), "Thiếu lượt chạy")
    results, raw = [], []
    for index,(run,mode) in enumerate(zip(runs,plan),1):
        config = run["profile"]["configuration"]
        ref = runs[0]["profile"]["configuration"]
        require(config == {**ref, "enable_multiscale_confirm":mode=="B"} and
                all(run[k]==runs[0][k] for k in ("board","cpu","python","model")), "Khác cấu hình giữa các lượt")
        result = inspect_run(run,mode,trial)
        results.append(dict(run=index, pair=(index+1)//2, **result))
        for j,row in enumerate(run["trace"]):
            raw.append(dict(run=index,mode=mode,warmup=int(j==0),**{k:v for k,v in row.items() if k!="alerts"},
                            alerts=encode(row["alerts"]).strip().replace("\n","")))
    lines = ["CHẠY THỬ • Không dùng làm kết quả Pi 4" if trial else "PI 4 • 8/8 lượt đã kiểm tra",
             PROTOCOL + " • Lọc hộp che khuất và chọn ảnh tham chiếu như Monitor.",
             "A = 640 cố định. B = 640 tự chuyển lên 960. Xác minh ROI bật cả hai.",
             "P95 và số lượt vượt 500 ms bỏ lần đầu của từng tiến trình."]
    if not trial:
        deltas = paired_deltas(results)
        for key in "AB":
            group = [r for r in results if r["mode"]==key]
            lines.append(f"{key} | Trung vị P95 {median(r['p95_ms'] for r in group):.3f} ms"
                         f" | Đạt nhịp tệp {sum(r['meets_file_rate'] for r in group)}/4"
                         f" | Tổng lượt vượt 500 ms {sum(r['over_500'] for r in group)}/{sum(r['n'] for r in group)}")
        lines.append("Chênh P95 từng cặp (B − A, ms) = "+", ".join(f"{n:.3f}" for n in deltas))
        lines.append(f"Trung vị chênh P95 (ms) = {median(deltas):.3f}")
        starts = [r["start_c"] for r in results]
        lines.append(f"Nhiệt độ đầu lượt từ {min(starts):.1f} đến {max(starts):.1f} °C.")
        if max(starts)-min(starts)>3:
            lines.append("Lưu ý chênh nhiệt độ đầu lượt trên 3 °C.")
    lines.append("Tệp lặp cục bộ. Số hồ sơ không thể dùng thay cho TP hay Recall.")
    return {"tong_hop.csv":csv_bytes(results), "luot_ai.csv":csv_bytes(raw),
            "KET_QUA.txt":("\n".join(lines)+"\n").encode("utf8")}


def run_name(i, mode):
    return f"{i:02d}_{mode}.json"


def verify(path):
    # Đọc trực tiếp thành viên trong ZIP. Không giải nén hoặc thực thi tệp kết quả.
    with ZipFile(path) as z:
        require(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None, "Lỗi ZIP")
        hashes = json.loads(z.read("hashes.json"))
        require(set(z.namelist()) == set(hashes)|{"hashes.json"}, "Danh sách kết quả sai")
        for name,h in hashes.items():
            require(sha256(z.read(name)).hexdigest()==h, "SHA-256 sai: "+name)
        info = json.loads(z.read("phien.json"))
        trial = info["trial"]
        plan = "AB" if trial else ORDER
        require(info["protocol"] == PROTOCOL and info["order"] == plan
                and z.read("SHA256SUMS") == manifest(), "Sai gói đầu vào")
        require(z.read("trang_thai.txt").decode().strip() == ("THU 2/2" if trial else "DA_DO_XONG 8/8"),
                "Gói chưa hoàn thành")
        if not trial:
            require(info["packages"] == packages(), "Sai thư viện Pi 4")
        runs = [json.loads(z.read(run_name(i,m))) for i,m in enumerate(plan,1)]
        for name,data in aggregate(runs,trial).items():
            require(z.read(name)==data,"Sai tổng hợp "+name)
        print(z.read("KET_QUA.txt").decode("utf8"),flush=True)


def cool(target):
    if str(ROOT/'src') not in sys.path:
        sys.path.insert(0, str(ROOT/'src'))
    from deploy.pi4.pi_runtime import read_soc_temp_c, read_throttled_hex
    end = time.monotonic()+180
    while True:
        temp, flag = read_soc_temp_c(), read_throttled_hex()
        require(temp is not None and flag and int(flag,16)==0, f"Kiểm tra nhiệt độ và nguồn: {temp}, {flag}")
        if target is None or temp <= target:
            return temp
        if time.monotonic() >= end:
            print("Đã chờ 180 s. Cần đối chiếu chênh nhiệt độ đầu lượt.", flush=True)
            return temp
        print(f"Chờ bo nguội: {temp:.1f} °C, mục tiêu ≤ {target:.1f} °C",flush=True)
        time.sleep(15)


def archive(folder, dest):
    files = sorted(p for p in folder.iterdir() if p.is_file())
    hashes = {p.name:sha256(p.read_bytes()).hexdigest() for p in files}
    with ZipFile(dest,"x",ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
        z.writestr("hashes.json", encode(hashes))


@contextmanager
def single_runner(trial):
    if trial:
        yield
        return
    import fcntl
    with (ROOT/"ket_qua"/".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Đã có một phép đo trong thư mục này.") from None
        yield


def run(trial):
    if not trial:
        require_pi()
    pins = manifest()
    plan = "AB" if trial else ORDER
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    root = ROOT/"ket_qua"
    root.mkdir(exist_ok=True)
    folder = root/stamp
    with single_runner(trial):
        folder.mkdir()
        (folder/"SHA256SUMS").write_bytes(pins)
        runs = []
        ready = False
        try:
            found = {} if trial else {k:version(k) for k in packages()}
            info = dict(protocol=PROTOCOL,trial=trial,order=plan,packages=found,python=platform.python_version(),
                        os=platform.platform(),start=datetime.now().astimezone().isoformat())
            (folder/"phien.json").write_text(encode(info),encoding="utf8")
            if not trial:
                require(found==packages(), "Sai phiên bản thư viện. Dùng lại đúng môi trường đợt ABC.")
            target = None
            for i,mode in enumerate(plan,1):
                print(f"[{i}/{len(plan)}] {mode} • "+("thử một vòng" if trial else f"{SECONDS} giây"),flush=True)
                if not trial:
                    before = cool(target)
                    if target is None:
                        target = before + 3
                dest = folder/run_name(i,mode)
                log = dest.with_suffix(".log")
                with log.open("x",encoding="utf8") as out:
                    subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"_worker",mode,str(dest),
                                    *(["--trial"] if trial else [])], check=True,stdout=out,stderr=subprocess.STDOUT)
                r = json.loads(dest.read_bytes())
                s = inspect_run(r,mode,trial)
                runs.append(r)
                print(f"P95 {s['p95_ms']:.2f} ms, vượt 500 ms {s['over_500']}/{s['n']}, "
                      f"960 px {s['n_960']}, ROI {s['roi_calls']}, hồ sơ {s['saved']}", flush=True)
            require(pins==manifest(),"Đầu vào đổi khi đang đo")
            for name,data in aggregate(runs,trial).items():
                (folder/name).write_bytes(data)
            ready = True
        except (Exception,KeyboardInterrupt) as exc:
            (folder/"loi.txt").write_text(f"{type(exc).__name__}: {exc}",encoding="utf8")
            raise
        finally:
            status = ("THU" if trial else "DA_DO_XONG") if ready else "CHUA_XONG"
            (folder/"trang_thai.txt").write_text(f"{status} {len(runs)}/{len(plan)}\n",encoding="utf8")
            partial = root/("DO_DANG_FINAL_"+stamp+".zip")
            archive(folder,partial)
            print("Thư mục dữ liệu:",folder,flush=True)
            if not ready:
                print("CHUA_XONG • Gửi gói lỗi sau khi kiểm tra log:",partial,flush=True)
        verify(partial)
        final = root/(("THU_FINAL_" if trial else "KQ_PI4_AB_FINAL_")+stamp+".zip")
        partial.rename(final)
        print(status, f"{len(runs)}/{len(plan)}", final, flush=True)
        print("SHA256",sha256(final.read_bytes()).hexdigest(),flush=True)


def main():
    os.chdir(ROOT)
    # PYTHONIOENCODING below configures child processes only. Keep redirected logs
    # and standalone verification readable on Windows as well as on the Pi.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    os.environ.update(YOLO_OFFLINE="true",YOLO_AUTOINSTALL="false",MPLBACKEND="Agg",
                      PYTHONUNBUFFERED="1",PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf8")
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action",required=True)
    sub.add_parser("do",help="8 lượt trên Pi 4")
    sub.add_parser("thu",help="2 lượt thử, không dùng làm số liệu")
    sub.add_parser("verify",help="Kiểm tra tệp ZIP từ cùng gói đo").add_argument("path",type=Path)
    worker_cli = sub.add_parser("_worker")
    worker_cli.add_argument("mode", choices=["A","B"])
    worker_cli.add_argument("path",type=Path)
    worker_cli.add_argument("--trial",action="store_true")
    args=cli.parse_args()
    if args.action=="verify":
        verify(args.path)
    elif args.action=="_worker":
        worker(args.path,args.mode,args.trial)
    else:
        run(args.action=="thu")


if __name__=="__main__":
    main()
