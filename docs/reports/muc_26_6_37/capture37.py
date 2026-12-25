"""Reproduce the installed v15 detector on the same 13 files, two samplings and two views."""
import sys
import json
import platform
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT / "artifacts/runs/sweep_26_6_37"
PREV = HERE.parent / "muc_26_6_36"
sys.path.insert(0, str(PREV))
from monitor36 import SRC, read, check, sha, load_settings, resolve_model_path, model_label, cv2, torch
from video26 import ev, GT, RATES, save, TemporalVerifier, Observations, track_data, ort
from utils.config_loader import with_overrides

def capture(case, cfg, hz):
    trace, diag = [], {}
    build, process = ev.build_tracker_from_settings, TemporalVerifier.process_frame
    tracker = watch = None
    candidates = []

    def attach(*args, **kwargs):
        nonlocal tracker, watch
        tracker = build(*args, **kwargs)
        watch = Observations(tracker.model)
        watch.shape = (case["height"], case["width"])
        candidate = tracker._candidate

        def gate(raw_id, box, score, *args):
            out = candidate(raw_id, box, score, *args)
            candidates.append(dict(id=raw_id, b=box, c=score, accepted=out is not None))
            return out
        tracker._candidate = gate
        return tracker

    def frame(verifier, *args, **kwargs):
        items = process(verifier, *args, **kwargs)
        check(watch.raw is not None and watch.byte is not None, "Missing callback")
        idx = len(trace)*(RATES[hz]+1)
        tracks = [dict(track_data(t), reason=t.get("suspect_reason","")) for t in items]
        trace.append(dict(f=idx+1,t=idx/case["fps"],size=tracker.last_infer_imgsz,
                          crop=tracker.last_roi_crop, raw=watch.raw, byte=watch.byte,
                          gate=candidates.copy(), tracks=tracks))
        candidates.clear()
        watch.raw = watch.byte = None
        return items

    with patch.object(ev,"build_tracker_from_settings",attach), patch.object(TemporalVerifier,"process_frame",frame):
        result = ev.evaluate_single_video(case["video"],case["roi"],cfg=cfg,crop_dir=None,diagnostics=diag)
    check(len(trace)==len(range(0,case["frames"],RATES[hz]+1)), "Frames")
    return dict(result=result,diag=diag,trace=trace)

def main():
    check(ROOT==Path.cwd() and __debug__, "Run from root without -O")
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    WORK.mkdir(parents=True,exist_ok=True)
    cfg = load_settings()
    path = resolve_model_path(cfg)
    ref = read(PREV/"monitor.json")
    check(model_label(cfg,path,require_match=True)==ref["label"], "model")
    check(sha(Path(path))==ref["onnx"] and sha(Path("configs/settings.yaml"))==ref["settings"],"weights/settings")
    check(sha(GT)=="5f63d014a9e773bb29325ff4a2d9a3cff3e1118df728d1029e761f90f0abf50a","GT")
    cases = read(SRC/"inputs.json")["cases"]
    check(len(cases)==13,"cases")
    for name,c in cases.items():
        pinned = ref["runs"]["2/"+name]
        check(sha(Path(c["video"]))==pinned["video"] and sha(Path(c["roi"]))==pinned["roi"],name)
    sources = ["configs/settings.yaml","configs/bytetrack_custom.yaml",path,str(GT),
               "src/tracking/tracker.py","src/tracking/roi_crop.py","src/tracking/verifier.py",
               "src/evaluation/evaluate_videos.py","src/evaluation/scoring.py","src/violation/checker.py",
               "src/utils/config_loader.py","docs/reports/muc_26_6_37/capture37.py"]
    meta = dict(model=ref["label"],python=platform.python_version(),ort=ort.__version__,cases=cases,
                sources={s:sha(Path(s)) for s in sources},traces={})
    for hz in (2,8):
        for pos,(name,c) in enumerate(cases.items()):
            for mode in (("full","crop") if pos%2==0 else ("crop","full")):
                tag=f"{hz}/{name}_{mode}"
                settings=with_overrides(cfg,skip_frames=RATES[hz],roi_crop=mode=="crop")
                with (WORK/"run.log").open("a",encoding="utf8") as log, redirect_stdout(log):
                    x=capture(c,settings,hz)
                if mode=="full":
                    observed=[dict(track_id=t["id"],box=t["b"],frame=f["f"]) for f in x["trace"] for t in f["tracks"] if t["alert"]]
                    check(observed==ref["runs"][f"{hz}/{name}"]["alerts"],tag)
                target=WORK/(tag+".json")
                save(target,x)
                meta["traces"][tag]=sha(target)
                print(tag,len(x["trace"]),sum(f["crop"] is not None for f in x["trace"]),len(x["diag"]["alerts"]),flush=True)
    save(HERE/"inputs.json",meta)

if __name__=="__main__":
    main()
