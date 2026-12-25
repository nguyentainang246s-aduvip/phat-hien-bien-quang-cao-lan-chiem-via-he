"""Separate monitor run for S03. Independent DB and evidence directory on every run."""
from paired import WORK, inputs, cv2, check, sha, save, read, patch, redirect_stdout
import main as app
from evidence.recorder import EvidenceRecorder
from database.db import ViolationDatabase
from contextlib import closing
from pathlib import Path
import tempfile

def main():
    meta=inputs()
    case=meta["cases"]["S03"]
    cv2.setNumThreads(1)
    out=Path(tempfile.mkdtemp(prefix="monitor_",dir=WORK))
    report=[]
    for mode in ("full","crop"):
        for model,spec in meta["models"].items():
            folder=out/mode/model
            folder.mkdir(parents=True)
            dbpath=folder/"isolated.db"
            args=["--mode","monitor","--headless","--model",spec["path"],"--source",case["video"],
                  "--config",case["roi"],"--skip-frames","2","--no-sync","--onnx",
                  "--roi-crop" if mode=="crop" else "--no-roi-crop","--db",str(dbpath),
                  "--evidence-dir",str(folder/"photos")]
            calls=[]
            record=EvidenceRecorder.record
            def observe(rec,item,*a,**kw):
                saved,dup=rec.saved_count,rec.duplicate_count
                ok=record(rec,item,*a,**kw)
                calls.append(dict(id=int(item["track_id"]),box=list(map(int,item["box"])),ok=bool(ok),
                                  saved=rec.saved_count-saved,duplicate=rec.duplicate_count-dup))
                return ok
            with (folder/"monitor.log").open("w",encoding="utf8") as log,redirect_stdout(log),patch.object(EvidenceRecorder,"record",observe):
                app.main(args)
            check(dbpath.is_file() and all(x["ok"] for x in calls),calls)
            trace=read(WORK/f"skip2/{mode}/{model}/S03.json")
            check([c["id"] for c in calls]==[e["track_id"] for e in trace["diag"]["alerts"]],"trace")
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
            rec=dict(mode=mode,model=model,calls=calls,records=entries,db=dbpath.relative_to(WORK).as_posix())
            report.append(rec)
            save(out/"sessions.json",report)
            print(mode,model,len(calls),len(entries),flush=True)
    save(WORK/"sessions.json",report)

if __name__=="__main__":
    main()

