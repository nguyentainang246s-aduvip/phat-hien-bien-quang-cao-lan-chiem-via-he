"""Record exact inputs to the v15 verifier and benchmark the primary path, in isolation."""
from pathlib import Path
import json
import os
import sys
import time
from contextlib import redirect_stdout
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRE = HERE.parent/"muc_26_6_37"
WORK = ROOT/"artifacts/runs/sweep_26_6_38"
os.environ.setdefault("YOLO_CONFIG_DIR", str(WORK/"yolo"))
sys.path.insert(0, str(PRE))
import capture37 as prev
from capture37 import check, read, sha, save, torch, cv2, GT, ev, TemporalVerifier, RATES
from tracking.tracker import ObjectTracker
PLAN = read(HERE/"protocol.json")
META = read(PRE/"inputs.json")


def setup():
    check(ROOT==Path.cwd() and __debug__, "Run from project root without -O")
    WORK.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    check(PLAN["model"]==META["model"],"model")
    for path,digest in META["sources"].items():
        check(sha(Path(path))==digest,path)
    for name, case in META["cases"].items():
        for k, s in (("video","sha"),("roi","roi_sha")):
            check(sha(Path(case[k]))==case[s],name)
    check(len(META["cases"])==13,"cases")


def config(hz,gate):
    return ev.with_overrides(ev.load_settings(),skip_frames=RATES[hz],roi_crop=False,min_avg_conf=gate)


def run(name,c,hz):
    tag=f"{hz}/{name}"
    base=prev.WORK/(tag+"_full.json")
    check(sha(base)==META["traces"][tag+"_full"],tag)
    reference=read(base)
    calls=[]
    samples=[]
    track=ObjectTracker.track
    process=TemporalVerifier.process_frame

    def watch(self,frame):
        t=time.perf_counter_ns()
        cpu=time.process_time_ns()
        result=track(self,frame)
        calls.append(dict(wall_ms=(time.perf_counter_ns()-t)/1e6,cpu_ms=(time.process_time_ns()-cpu)/1e6,
                          size=self.last_infer_imgsz,clahe=self.last_lowlight_applied))
        return result

    def observe(self,items,checker,polygons,current_timestamp):
        samples.append([current_timestamp,items])
        return process(self,items,checker,polygons,current_timestamp=current_timestamp)

    with patch.object(ObjectTracker,"track",watch),patch.object(TemporalVerifier,"process_frame",observe):
        with (WORK/"primary.log").open("a",encoding="utf8") as log, redirect_stdout(log):
            res=ev.evaluate_single_video(c["video"],c["roi"],cfg=config(hz,PLAN["base"]),crop_dir=None,diagnostics=(diag:={}))
    check(len(calls)==len(samples)==len(reference["trace"]),tag)
    for k in ("configuration","tracks","inference_times"):
        check(json.loads(json.dumps(res[k]))==reference["result"][k],(tag,k))
    check(diag["alerts"]==reference["diag"]["alerts"],tag)
    check([r["size"] for r in calls]==[f["size"] for f in reference["trace"]],tag)
    target=WORK/(tag+".json")
    save(target,dict(samples=samples,calls=calls))
    print(tag,len(calls),len(diag["alerts"]),flush=True)
    return sha(target)


if __name__=="__main__":
    setup()
    inputs={f"{hz}/{name}":run(name,c,hz) for hz in PLAN["rates"] for name,c in META["cases"].items()}
    save(HERE/"primary.json",dict(inputs=inputs,protocol=sha(HERE/"protocol.json"),source=sha(PRE/"inputs.json"),
                                  capture=sha(Path(__file__)),model=META["model"],python=sys.version.split()[0]))
