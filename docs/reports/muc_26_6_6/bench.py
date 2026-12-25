"""Local Windows CPU measurements, separate processes per detector and image size."""
from pathlib import Path
import csv, hashlib, json, os, platform, subprocess, sys, time
from datetime import datetime
from importlib.metadata import version

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=D/"raw"
PREV=D.parent/"muc_26_6_5"
PY=sys.executable
def read(p):
    return Path(p).read_text(encoding="utf-8-sig")
def load(p):
    return json.loads(read(p))
def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def require(b,why):
    if not b:
        raise ValueError(str(why))
def save(p,o):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(".part")
    tmp.write_text(json.dumps(o,ensure_ascii=False,allow_nan=False,indent=1),"utf8")
    tmp.replace(p)
def now():
    return datetime.now().astimezone().isoformat()
def setup():
    require(Path.cwd()==ROOT,"Launch at project root")
    sys.path[:0]=[str(ROOT/"src"),str(ROOT),str(D.parent/"muc_26_4")]
    deps=ROOT/"artifacts/runs/verify_26_4_local"
    if deps.is_dir():
        sys.path.append(str(deps))
    os.environ.update(YOLO_OFFLINE="true",YOLO_AUTOINSTALL="false",
                      YOLO_CONFIG_DIR=str(ROOT/"artifacts/runs/bench_26_6_6/settings"))
    import cv2,torch
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
def metadata():
    import yaml,psutil
    lock=load(D.parent/"muc_26_3/lock.json")["sha256"]
    p=yaml.safe_load(read(D.parent/"muc_26_3/protocol.yaml"))
    prev=load(PREV/"results.json")["meta"]
    files={**prev["inputs"],**lock}
    mf="docs/reports/kiem_toan_v13_7/manifest.csv"
    files[mf]=p["dataset"]["manifest_sha256"]
    for path in ("docs/reports/muc_26_4/scoring26.py","docs/reports/muc_26_6_5/results.json",
                 "docs/reports/muc_26_6_3/ket_qua_B_20261222/onnx_cpu.csv","docs/reports/muc_26_6_6/bench.py"):
        files[path]=sha(path)
    for path,h in files.items():
        require(sha(path)==h,path)
    models=prev["models"]
    require(list(models)==["B_v8n","B_11n","B_12n","B_26n"],"runs")
    for model in models.values():
        require(sha(model["path"])==model["sha"],model)
        model["bytes"]=Path(model["path"]).stat().st_size
    selected={r["filename"]:r["image_sha256"] for r in csv.DictReader(read(mf).splitlines())
              if r["action"]=="keep" and r["split"]=="valid"}
    valid=Path("data/datasets/v14_final/valid/images")
    paths=sorted(x for x in valid.iterdir() if x.is_file() and x.suffix.lower() in (".jpg",".jpeg",".png",".webp"))
    images={x.as_posix():sha(x) for x in paths}
    require(len(images)==137 and {Path(k).name:v for k,v in images.items()}==selected,"valid hash")
    source=prev["cases"]["videotesst2"]
    for k,h in (("video","sha"),("roi","roi_sha")):
        require(sha(source[k])==source[h] and source[k]==p["edge"]["source" if k=="video" else "roi"],k)
    processor=platform.processor()
    if os.name=="nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            processor=winreg.QueryValueEx(key,"ProcessorNameString")[0].strip()
    return dict(status="LOCAL_CPU_ONLY",cpu=processor,cores=psutil.cpu_count(False),logical=psutil.cpu_count(),
                ram_bytes=psutil.virtual_memory().total,platform=platform.platform(),python=platform.python_version(),
                packages={k:version(k) for k in ("ultralytics","numpy","psutil","torch","torchvision","onnxruntime")},
                models=models,images=images,files=files,metrics=p["metrics"],video=source)
def detector(run,size):
    setup()
    import cv2,onnxruntime as ort,psutil,torch,scoring26 as sc
    m=load(OUT/"inputs.json")
    model=m["models"][run]
    require(sha(model["path"])==model["sha"],run)
    proc=psutil.Process()
    rss=lambda:proc.memory_info().rss
    report=dict(run=run,size=size,sha=model["sha"],started=now(),pid=os.getpid(),
                inputs_sha=sha(OUT/"inputs.json"),rss_before=rss(),rounds=[])
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    opts.inter_op_num_threads=1
    s=ort.InferenceSession(model["path"],opts,providers=["CPUExecutionProvider"])
    inp=s.get_inputs()[0]
    require(s.get_providers()==["CPUExecutionProvider"] and inp.type=="tensor(float)" and
            all(not isinstance(v,int) for v in inp.shape[2:]),run)
    report.update(providers=s.get_providers(),threads=s.get_session_options().intra_op_num_threads)
    images=list(m["images"])
    metrics=m["metrics"]
    def one(im,i):
        info=dict(id=i,width=im.shape[1],height=im.shape[0])
        t0=time.perf_counter_ns()
        x,meta=sc.letterbox(im,size,metrics["letterbox_pad"])
        t1=time.perf_counter_ns()
        y=s.run(None,{inp.name:x})[0]
        t2=time.perf_counter_ns()
        preds=sc.decode(y,run=="B_26n",meta,info,metrics)
        t3=time.perf_counter_ns()
        require(x.shape==(1,3,size,size),x.shape)
        return [t1-t0,t2-t1,t3-t2,t3-t0,len(preds),rss()]
    with torch.inference_mode():
        for i in range(20):
            one(cv2.imread(images[i]),i)
        report.update(warmup=20,rss_warm=rss())
        for r in range(3):
            samples=[]
            start=time.perf_counter_ns()
            cpu=time.process_time_ns()
            for i,p in enumerate(images):
                im=cv2.imread(p)
                require(im is not None,p)
                samples.append(one(im,i))
            used=time.process_time_ns()-cpu
            elapsed=time.perf_counter_ns()-start
            report["rounds"].append(dict(round=r+1,wall_ns=elapsed,cpu_ns=used,samples=samples))
            print(run,size,r+1,len(samples),round(elapsed/1e9,2),"s",flush=True)
    report.update(ended=now(),fields=["pre_ns","onnx_ns","post_ns","total_ns","predictions","rss_bytes"])
    save(OUT/f"{run}_{size}.json",report)
def launch():
    m=metadata()
    path=OUT/"inputs.json"
    if path.exists():
        require(load(path)==m,"Input changes, use a separate output directory")
    else:
        save(path,m)
    print(m["cpu"],len(m["images"]),flush=True)
    for size in (640,960):
        names=list(m["models"])
        for key in (names if size==640 else names[::-1]):
            dst=OUT/f"{key}_{size}.json"
            if dst.exists():
                require(load(dst)["inputs_sha"]==sha(path),dst)
                continue
            subprocess.run([PY,"-B","-X","utf8",str(Path(__file__).resolve()),key,str(size)],check=True)
    require(m==metadata(),"inputs changed")
    print("Detector done",flush=True)
if __name__=="__main__":
    if len(sys.argv)==1:
        launch()
    else:
        detector(sys.argv[1],int(sys.argv[2]))
