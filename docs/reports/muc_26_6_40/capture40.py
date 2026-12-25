"""Trace real CPU detection, association and selective confirmation. No production writes."""
import argparse
import ast
import csv
import inspect
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT/"artifacts/runs/sweep_26_6_40"
PRE = HERE.parent/"muc_26_6_39"
REF = HERE.parent/"muc_26_6_38"
os.environ.setdefault("YOLO_CONFIG_DIR", str(WORK/"yolo"))
sys.path.insert(0, str(HERE.parent/"muc_26_6_37"))
from capture37 import (read, save, check, sha, GT, torch, cv2, load_settings, with_overrides,
                       resolve_model_path, TemporalVerifier, capture, ev, ort)
from tracking.tracker import ObjectTracker
from tracking.session_bytetrack import SessionByteTracker
import ultralytics
from ultralytics.trackers.byte_tracker import BYTETracker
from roi.geometry import inference_crop
import measure
import score26

META = read(HERE.parent/"muc_26_6_37/inputs.json")
SCENES = META["cases"]
PLAN = read(HERE/"protocol.json")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def setup():
    check(Path.cwd()==ROOT and __debug__, "Run at project root without -O")
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    WORK.mkdir(exist_ok=True, parents=True)
    for f, digest in read(PRE/"inputs.json").items():
        check(sha(Path(f))==digest, f)
    for name,c in SCENES.items():
        check(sha(Path(c["video"]))==c["sha"] and sha(Path(c["roi"]))==c["roi_sha"], name)
    check(sha(Path(resolve_model_path(load_settings())))==META["sources"]["models/best.onnx"], "weights")
    check(len(SCENES)==13 and measure.LIMIT==0.30, "inputs")
    sources = [HERE/"capture40.py", HERE/"protocol.json", PRE/"inputs.json", REF/"scores.csv",
               Path(ev.__file__),Path(measure.__file__),Path(inspect.getfile(capture)),
               Path(score26.__file__),Path(inspect.getfile(SessionByteTracker)),
               Path("src/evaluation/scoring.py"), Path("src/roi/geometry.py"),Path("src/violation/checker.py"),
               Path("src/tracking/motion_filter.py"), Path("configs/bytetrack_custom.yaml")]
    return dict(sources={p.resolve().relative_to(ROOT).as_posix():sha(p) for p in sources},
                ultralytics=ultralytics.__version__, ort=ort.__version__, python=sys.version.split()[0],
                byte_source=sha(Path(inspect.getfile(BYTETracker))))


def instrument(case, mode, hz):
    cfg = with_overrides(load_settings(), roi_recheck=True, roi_crop=False,
                         skip_frames=24//hz-1, imgsz=960 if mode=="fixed960" else 640)
    extra, costs, attempts = {}, {}, []
    update = SessionByteTracker.update
    distances = SessionByteTracker.get_dists
    match = ObjectTracker.match_roi
    confirm = TemporalVerifier._roi_confirm
    step = 24//hz

    def byte(self, *args, **kwargs):
        # One ablation only. Never write to the shared tracker YAML.
        self.args.fuse_score = mode!="no_fusion"
        out = update(self, *args, **kwargs)
        state = costs.setdefault(1+(self.frame_id-1)*step, {})
        state["tentative"] = [list(map(float, t.xyxy)) for t in self.tracked_stracks if not t.is_activated]
        return out

    def observe_cost(self, pool, dets):
        values = distances(self, pool, dets)
        stage = "new" if pool and not pool[0].is_activated else "pool"
        if pool:
            state = costs.setdefault(1+(self.frame_id-1)*step, {})
            state[stage] = [dict(box=list(map(float,d.xyxy)),cost=float(values[:,j].min()))
                            for j,d in enumerate(dets)]
        return values

    def roi(self, frame, items, checker, polygons):
        f = 1+(self.frame_idx-1)*step
        previous = self.roi_recheck_calls
        matched = match(self,frame,items,checker,polygons)
        check(not self.roi_recheck_failed and self.roi_recheck_calls==previous+1 and f not in extra, f)
        bounds = inference_crop(polygons,frame.shape[1],frame.shape[0],self.roi_crop_padding_ratio)
        x,y,_,_ = bounds
        pred, = self._recheck_model.predictor.results
        dets = [[a+x,b+y,r+x,s+y,score,cls] for a,b,r,s,score,cls in pred.boxes.data.cpu().tolist()]
        extra[f] = dict(bounds=bounds,dets=dets,matched=sorted(matched))
        return matched

    def vote(self, rec, now, matches):
        before = rec.get("roi_attempts",0)
        ok = confirm(self,rec,now,matches)
        if rec.get("roi_attempts",0)>before:
            scores = [s for t,s in rec["viol_confs"]]
            attempts.append(dict(frame=1+(self.current_frame_index-1)*step,tid=rec["track_id"],
                                 n=before+1,mean=sum(scores)/len(scores),accepted=ok))
        return ok

    with patch.object(SessionByteTracker,"update",byte), patch.object(SessionByteTracker,"get_dists",observe_cost), \
         patch.object(ObjectTracker,"match_roi",roi), patch.object(TemporalVerifier,"_roi_confirm",vote):
        x = capture(case,cfg,hz)
    check(len(extra)==x["diag"]["roi_recheck_calls"] and len(costs)==len(x["trace"]), "capture count")
    for f in x["trace"]:
        f["byte_debug"] = costs[f["f"]]
        f["extra"] = extra.get(f["f"])
        f["votes"] = [v for v in attempts if v["frame"]==f["f"]]
        check(bool(f["votes"])==bool(f["extra"]), f["f"])
        if mode=="fixed960":
            check(f["size"]==960, "fallback")
    return x


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("modes",nargs="+",choices=PLAN["modes"])
    args=parser.parse_args()
    fingerprint=setup()
    for mode in args.modes:
        files={}
        for hz in PLAN["rates"]:
            for name,case in SCENES.items():
                tag=f"{mode}/{hz}/{name}.json"
                with (WORK/(mode+".log")).open("a",encoding="utf8") as log, redirect_stdout(log):
                    data=instrument(case,mode,hz)
                diag=data["diag"]
                if mode=="installed":
                    def relevant(r):
                        return r["mode"]=="roi640" and r["scene"]==name and int(r["hz"])==hz
                    alerts=[dict(frame=int(r["frame"]),track_id=int(r["track"]),box=ast.literal_eval(r["box"]))
                            for r in rows(REF/"alerts.csv") if relevant(r)]
                    calls=[int(r["frame"]) for r in rows(REF/"calls.csv") if relevant(r)]
                    check(diag["alerts"]==alerts and calls==[f["f"] for f in data["trace"] if f["extra"]],tag)
                save(WORK/tag,data)
                files[tag]=sha(WORK/tag)
                print(tag,len(diag["alerts"]),diag["roi_recheck_calls"],flush=True)
        save(HERE/(mode+".json"),dict(**fingerprint,files=files))


if __name__=="__main__":
    main()