"""Exercise the installed default through main.py and isolate all new SQLite and JPEG outputs."""
import csv
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = HERE.parent / "muc_26_6_30" / "group_b"
sys.path.insert(0, str(HERE.parent / "muc_26_6_26"))
import monitor26
from video26 import cv2, torch, sha, read, check
from utils.config_loader import load_settings, resolve_model_path, model_label
from tracking.verifier import TemporalVerifier


def read_table(name):
    with (SRC / (name+".csv")).open(encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r["model"]=="B_11n"]


def main():
    check(ROOT==Path.cwd() and __debug__, "Run from project root without -O")
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cfg = load_settings()
    path = resolve_model_path(cfg)
    src = read(SRC/"inputs.json")
    check(path=="models/best.onnx" and sha(Path(path))==src["models"]["B_11n"]["sha"], path)
    label = model_label(cfg,path,require_match=True)
    check(label=="YOLO11n · v15_1_final", label)
    for file, h in read(SRC/"checksums.json")["files"].items():
        check(sha(SRC/file)==h, file)
    cases=src["cases"]
    check(len(cases)==13, "video count")
    events=read_table("events")
    base=ROOT/"artifacts/runs/sweep_26_6_36"
    base.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(dir=base,prefix="monitor_"))
    cli=monitor26.app.main
    process=TemporalVerifier.process_frame
    out=[]
    proof={"label":label,"onnx":sha(Path(path)), "settings":sha(ROOT/"configs/settings.yaml"),
           "reference":sha(SRC/"checksums.json"),"folder":work.relative_to(ROOT).as_posix(),"runs":{}}
    for hz in (2,8):
        for name,case in cases.items():
            check(sha(Path(case["video"]))==case["sha"] and sha(Path(case["roi"]))==case["roi_sha"],name)
            tag=f"{hz}/{name}"
            target=work/tag
            reference=[e for e in events if e["scene"]==name and int(e["hz"])==hz]
            expected=[dict(track_id=int(e["track"]),box=json.loads(e["bbox"]),frame=int(e["frame"])) for e in reference]
            observed=[]
            steps=[]
            def invoke(argv):
                # Use application defaults for detector selection, crop and desktop sampling.
                argv=list(argv)
                for arg in ("--model","--onnx","--no-roi-crop"):
                    i=argv.index(arg)
                    del argv[i:i+(2 if arg=="--model" else 1)]
                if hz==8:
                    i=argv.index("--skip-frames")
                    del argv[i:i+2]
                return cli(argv)
            def watch(self,*args,**kw):
                result=process(self,*args,**kw)
                frame=1+len(steps)*(24//hz)
                steps.append(frame)
                for item in result:
                    if item["is_new_alert"]:
                        observed.append(dict(track_id=int(item["track_id"]),box=list(map(int,item["box"])),frame=frame))
                return result
            with patch.object(monitor26.app,"main",invoke),patch.object(TemporalVerifier,"process_frame",watch):
                run=monitor26.run(target,case,"B_11n",{"path":path},hz,{"diag":{"alerts":expected}})
            check(steps==list(range(1,case["frames"]+1,24//hz)),tag)
            check(observed==expected and len(run["records"])==len(expected),tag)
            log=(target/"monitor.log").read_text("utf8")
            check(label in log and path in log,tag+" label")
            proof["runs"][tag]=dict(alerts=observed,db_sha=run["db_sha"],video=case["sha"],roi=case["roi_sha"])
            row=dict(hz=hz,scene=name,video=Path(case["video"]).name,role=case["role"],steps=len(steps),
                     alerts=len(observed),saved=len(run["records"]),verified_jpegs=3*len(run["records"]),
                     assignments=[x["assigned"] for x in reference])
            out.append(row)
            print(tag,len(steps),row["saved"],flush=True)
    check(len(out)==26 and sum(r["saved"] for r in out)==106,"totals")
    with (HERE/"monitor.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    (HERE/"monitor.json").write_bytes(json.dumps(proof,ensure_ascii=False,indent=2).encode())
    print("OK",sum(r["steps"] for r in out),"steps, 106 records, 318 JPEGs")

if __name__=="__main__":
    main()