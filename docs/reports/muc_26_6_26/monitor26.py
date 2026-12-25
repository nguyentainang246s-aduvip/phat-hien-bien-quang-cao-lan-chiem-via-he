"""Double-check emitted alerts with isolated headless monitor, SQLite and JPEGs."""
import argparse
from contextlib import redirect_stdout,closing,ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from video26 import tracking, SquareDetector, check, save, sha, torch, cv2, RATES
from verify26 import verify, load_run
import main as app
from evidence.recorder import EvidenceRecorder
from database.db import ViolationDatabase


def run(folder,case,key,spec,hz,trace):
    folder.mkdir(parents=True,exist_ok=False)
    dbpath=folder/"isolated.db"
    args=["--mode","monitor","--headless","--model",spec["path"],"--source",case["video"],
          "--config",case["roi"],"--skip-frames",str(RATES[hz]),"--no-sync","--onnx",
          "--no-roi-crop","--db",str(dbpath),"--evidence-dir",str(folder/"photos")]
    calls=[]
    record=EvidenceRecorder.record
    def observe(rec,item,*a,**kw):
        saved,dup=rec.saved_count,rec.duplicate_count
        ok=record(rec,item,*a,**kw)
        calls.append(dict(id=int(item["track_id"]),box=list(map(int,item["box"])),ok=bool(ok),
                          saved=rec.saved_count-saved,duplicate=rec.duplicate_count-dup))
        return ok
    load=app.load_settings
    def settings():
        cfg=load()
        cfg["detector"]["imgsz"]=320
        cfg["enhancements"]["zero_retraining"].update(enable_multiscale_confirm=False,confirm_imgsz=320)
        return cfg
    with ExitStack() as stack:
        if key.startswith("A_"):
            stack.enter_context(patch.object(app,"load_settings",settings))
            stack.enter_context(patch.object(tracking,"YOLO",lambda path:SquareDetector(path,key)))
        stack.enter_context(patch.object(EvidenceRecorder,"record",observe))
        log=stack.enter_context((folder/"monitor.log").open("w",encoding="utf8"))
        stack.enter_context(redirect_stdout(log))
        start=perf_counter()
        app.main(args)
        elapsed=perf_counter()-start
    check(dbpath.is_file() and all(x["ok"] and x["saved"]+x["duplicate"]==1 for x in calls),calls)
    expected=[(e["track_id"],e["box"]) for e in trace["diag"]["alerts"]]
    check([(c["id"],c["box"]) for c in calls]==expected,("monitor vs trace",calls,expected))
    db=ViolationDatabase(str(dbpath))
    with closing(db.get_connection()) as conn:
        check(conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok",dbpath)
        rows=[dict(r) for r in conn.execute("select * from violations order by id")]
    check(len(rows)==sum(c["saved"] for c in calls),calls)
    entries=[]
    for r in rows:
        check(db.verify_evidence_integrity(r["id"])["valid"] and r["status"]=="pending",r["id"])
        check(r["camera_id"]==Path(case["video"]).stem,r["camera_id"])
        for col,h in (("full_image_path","evidence_sha256"),("crop_image_path","crop_sha256"),("raw_image_path","raw_sha256")):
            p=Path(r[col])
            check(p.resolve().is_relative_to(folder.resolve()) and sha(p)==r[h] and cv2.imread(str(p)) is not None,p)
        entries.append(dict(track=r["track_id"],box=[r["bbox_"+k] for k in ("x1","y1","x2","y2")],
                            record=r["id"],hash=r["evidence_sha256"]))
    check([(r["track"],r["box"]) for r in entries]==[(c["id"],c["box"]) for c in calls if c["saved"]],"DB")
    return dict(calls=calls,records=entries,wall_sec=elapsed,db_sha=sha(dbpath))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    meta=verify(a.capture,True)
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    a.out.mkdir(parents=True,exist_ok=False)
    result=dict(capture=sha(a.capture/"capture.json"),app=sha(Path(app.__file__)),
                monitor=sha(Path(__file__)),runs={})
    for key,spec in meta["models"].items():
        for hz in meta["rates"]:
            for name,case in meta["cases"].items():
                trace=load_run(a.capture,meta,key,hz,name)
                tag=f"{key}/{hz}/{name}"
                row=run(a.out/tag,case,key,spec,hz,trace)
                result["runs"][tag]=row
                print(tag,len(row["records"]),"records",flush=True)
                save(a.out/"progress.json",result)
    verify(a.capture,True)
    save(a.out/"monitor.json",result)


if __name__=="__main__":
    main()
