"""Nhúng chuỗi 60 mẫu mỗi cấu hình vào báo cáo HTML không phụ thuộc mạng."""
import argparse
import json
from pathlib import Path
from analyze import samples
from prepare import HERE, check, read, sha


def report(out):
    env=out/"environment.json"
    if not env.exists():
        import importlib.metadata
        import os
        import platform
        import psutil
        from prepare import save
        cpu=platform.processor() or platform.machine()
        if os.name=="nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                cpu=winreg.QueryValueEx(key,"ProcessorNameString")[0].strip()
        save(env,dict(cpu=cpu,platform=platform.platform(),logical_cpus=psutil.cpu_count(),
                      ram_gib=round(psutil.virtual_memory().total/2**30,2),python=platform.python_version(),
                      packages={k:importlib.metadata.version(k) for k in ("ultralytics","onnxruntime","psutil","numpy")},
                      cv2_threads_requested=1,environment={k:os.getenv(k) for k in (
                          "OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS")}))
    data = {"host":json.loads(read(env)),"series":[]}
    probe=out/"skip11/crop_probe.json"
    if probe.exists():
        data["probe"]=json.loads(read(probe))
        check(data["probe"]["crop_box"] and data["probe"]["trace_sha"]==sha(out/"skip11/detail_7_crop.csv"),
              "Thiếu dữ liệu phép thử cắt ROI")
    data["diagnosis"]=[]
    for stem in ("diag_full","diag_crop"):
        meta=json.loads(read(out/"skip11"/(stem+".json")))
        trace=out/"skip11"/(stem+".csv")
        check(meta["trace_sha"]==sha(trace) and meta["frames"]==14400,"Sai dấu vết so sánh")
        import csv
        with trace.open(encoding="utf-8-sig",newline="") as f:
            points=[[int(r["frame"]),float(r["rolling_conf"]),r["state"]=="CONFIRMED",float(r["seconds"])]
                    for r in csv.DictReader(f) if r["coasted"]=="0" and r["rolling_conf"]]
        data["diagnosis"].append(dict(points=points,rows=meta["final_rows"],crop=meta["crop_probe"]))
    for skip in (2,11):
        folder=out/f"skip{skip}"
        run=json.loads(read(folder/"run.json"))
        summary=json.loads(read(folder/"summary.json"))
        restart=json.loads(read(folder/"restart.json"))
        rows=samples(folder/"samples.csv")
        check(len(rows)==60 and sha(folder/"samples.csv")==run["samples_sha256"],"Sai mẫu")
        check(summary["skip"]==skip and summary["steps"]==run["steps"],"Sai tổng hợp")
        data["series"].append(dict(summary=summary,rows=rows,
                                   restart_duplicates=sum(e["duplicate"] for e in restart["events"])))
    html=read(HERE/"report.html").replace("__JSON__",json.dumps(data,ensure_ascii=False,
                    separators=(",",":"),allow_nan=False).replace("<",r"\u003c"))
    page=out/"Thu_ben_15.html"
    page.write_text(html,encoding="utf8")
    print(page.name,sha(page))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    report(parser.parse_args().out.resolve())
