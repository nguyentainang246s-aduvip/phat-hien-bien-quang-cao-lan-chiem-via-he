"""Run both CLI modes against the alert and recheck traces of 26.6.38."""
import ast
import csv
import json
from pathlib import Path
import sys
from unittest.mock import patch
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REF = HERE.parent / "muc_26_6_38"
sys.path.insert(0, str(HERE.parent / "muc_26_6_26"))
import monitor26
from video26 import cv2, torch, sha, read, check, GT, TemporalVerifier
from tracking.tracker import ObjectTracker
from utils.config_loader import load_settings, resolve_model_path


def table(name):
    with (REF/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def run(root, hz, name, mode, case, model, alerts, calls):
    def relevant(row):
        return row["hz"] == str(hz) and row["scene"] == name and row["mode"] == mode

    expected = [dict(track_id=int(r["track"]), frame=int(r["frame"]),
                     box=ast.literal_eval(r["box"]), assisted=r["assisted"]=="True")
                for r in alerts if relevant(r)]
    expected_calls = [int(r["frame"]) for r in calls if relevant(r)]
    cli = monitor26.app.main
    process = TemporalVerifier.process_frame
    predict = ObjectTracker.match_roi
    seen, events = [], []
    count = 0

    def observe(self, *args, **kwargs):
        nonlocal count
        count += 1
        out = process(self, *args, **kwargs)
        events.extend(dict(track_id=t["track_id"], frame=1+(count-1)*(24//hz),
                           box=list(t["box"]), assisted=t["roi_confirmed"])
                      for t in out if t["is_new_alert"])
        return out

    def record_call(self, *args, **kwargs):
        before = self.roi_recheck_calls
        out = predict(self, *args, **kwargs)
        check(not self.roi_recheck_failed, name)
        if self.roi_recheck_calls > before:
            seen.append(1+(count-1)*(24//hz))
        return out

    def invoke(args):
        return cli([*args, "--roi-recheck"] if mode == "roi640" else args)

    folder = root/mode/str(hz)/name
    with patch.object(monitor26.app, "main", invoke), patch.object(
            TemporalVerifier,"process_frame",observe), patch.object(ObjectTracker,"match_roi",record_call):
        res = monitor26.run(folder,case,"B_11n",dict(path=model),hz,dict(diag=dict(alerts=expected)))
    check(count == case["frames"]*hz//24 and events == expected, (name, events, expected))
    check(seen == expected_calls, (name, seen, expected_calls))
    check(len(res["records"]) == len(events), name)
    return dict(mode=mode,hz=hz,scene=name,role=case["role"],frames=count,extra=len(seen),
                assisted=sum(r["assisted"] for r in events),records=len(events),jpeg=3*len(events),
                db_sha256=res["db_sha"],path=folder.relative_to(ROOT).as_posix())


def main():
    check(Path.cwd()==ROOT and __debug__, "Run at project root without -O")
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    meta=read(HERE.parent/"muc_26_6_37/inputs.json")
    cfg=load_settings()
    model=resolve_model_path(cfg)
    check(not cfg["enhancements"]["roi_recheck"]["enabled"], "expected opt-in")
    pinned={Path(k):v for k,v in meta["sources"].items()}
    for f in (Path(model),GT,Path("configs/bytetrack_custom.yaml")):
        check(sha(f)==pinned[f],f)
    for case in meta["cases"].values():
        check(sha(Path(case["video"]))==case["sha"] and sha(Path(case["roi"]))==case["roi_sha"],case)
    check(len(meta["cases"])==13, "missing video")
    alerts, calls = table("alerts.csv"),table("calls.csv")
    root=ROOT/"artifacts/runs/sweep_26_6_39"/uuid4().hex
    rows=[]
    sources=[Path(s) for s in ("main.py","src/tracking/tracker.py","src/tracking/verifier.py",
             "src/utils/config_loader.py","configs/settings.yaml","models/best.onnx")]
    sources.extend([GT,Path(__file__),REF/"alerts.csv",REF/"calls.csv",HERE.parent/"muc_26_6_37/inputs.json"])
    def hashes():
        return {f.resolve().relative_to(ROOT).as_posix():sha(f) for f in sources}
    before=hashes()
    for mode in ("roi640","base"):
        for hz in (2,8):
            for name, case in meta["cases"].items():
                row=run(root,hz,name,mode,case,model,alerts,calls)
                rows.append(row)
                print(mode,hz,name,row["extra"],row["records"],flush=True)
    check(before==hashes(),"Source changed during run")
    (HERE/"inputs.json").write_text(json.dumps(before,indent=2)+"\n",encoding="utf8")
    with (HERE/"monitor.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("PASS",len(rows),"runs",sum(r["records"] for r in rows),"records")


if __name__ == "__main__":
    main()