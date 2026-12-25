"""Replay one isolated threshold via the project's evaluation and scoring paths."""
from collections import defaultdict
from contextlib import redirect_stdout, nullcontext
from io import StringIO
import gzip
import json
from pathlib import Path
from unittest.mock import patch
import zipfile

from capture34 import HERE, ROOT, PRE, DATA, inputs, reference, v, check, read, sha
import score26 as scoring

PLAN = read(HERE/"plan.json")
GRID = PLAN["percent"]
MODELS = PLAN["models"]
RATES = [PLAN["primary_hz"], PLAN["sensitivity_hz"]]


def load():
    check(Path.cwd() == ROOT and __debug__, "Chạy tại gốc dự án")
    check(sha(PRE/"checksums.json") == PLAN["checksums_sha256"], "baseline")
    check(read(PRE/"provenance.json")["score"] == sha(Path(scoring.__file__)), "score26 changed")
    m = inputs()
    check(list(m["models"]) == MODELS and m["rates"] == RATES and GRID == list(range(40,29,-1))
          and PLAN["baseline_percent"] == 40, "plan")
    proof = read(HERE/"capture.json")
    check(proof["sha256"] == sha(DATA) and proof["inputs"] == sha(PRE/"checksums.json")
          and proof["script"] == sha(HERE/"capture34.py")
          and proof["probe"] == sha(HERE.parent/"muc_26_6_33/probe33.py"), "capture changed")
    data = json.loads(gzip.decompress(DATA.read_bytes()))
    check(data["head"] == {k:proof[k] for k in ("inputs","script","probe")}, "manifest")
    samples = data["records"]
    keys = {f"{key}/{hz}/{name}" for key in MODELS for hz in RATES for name in m["cases"]}
    check(keys == set(samples) and len(keys) == proof["runs"] == 104 and
          sum(map(len, samples.values())) == proof["steps"] == 5120, "coverage")
    bases = {}
    index = read(PRE/"index.json")
    with zipfile.ZipFile(PRE/"traces.zip") as z:
        for tag in keys:
            bases[tag] = reference(z, index, tag)
    return m, samples, bases


class FrameClock:
    """No decoder during replay. Use recorded verifier timestamps on every inference step."""
    def __init__(self, case, frames, samples, result):
        self.expected, self.fps = case["frames"], case["fps"]
        self.width, self.height = case["width"], case["height"]
        self.decoded = 0
        self._result = result
        self._pts = {f["f"]:s[0] for f,s in zip(frames, samples, strict=True)}
        check(list(self._pts.values()) == result["inference_times"], "timestamps")

    def sampling_warning(self, *args):
        return None

    def metadata(self):
        return self._result["video_timing"]

    def read(self):
        if self.decoded == self.expected:
            return False, None
        self.decoded += 1
        self.timestamp = self._pts.get(self.decoded, self.decoded/self.fps)
        return True, self.decoded


def replay(m, key, hz, name, percent, samples, base):
    case, path = m["cases"][name], m["models"][key]["path"]
    ev = v.ev
    cfg = ev.load_settings()
    check(cfg["temporal"]["min_avg_confidence"] == .40, "production gate changed")
    cfg["performance"]["frame_skip"] = v.RATES[hz]
    cfg["enhancements"]["roi_crop"]["enabled"] = False
    cfg["requested_model"] = path
    cfg = ev.with_overrides(cfg, min_avg_conf=percent/100)
    clock = FrameClock(case, base["trace"], samples, base["result"])
    trace, diag, averages = [], {}, {}
    process = v.TemporalVerifier.process_frame

    def track(self, frame):
        f = base["trace"][len(trace)]
        check(f["f"] == frame, "frame skip")
        self.last_infer_imgsz = f["size"]
        self.last_lowlight_applied = f["clahe"]
        self.last_roi_crop = f["crop"]
        return samples[len(trace)][1]

    def verify(self, objects, checker, polygons, current_timestamp):
        step = len(trace)
        f = base["trace"][step]
        check(self.min_avg_confidence == percent/100 and self.source_fps == hz
              and current_timestamp == samples[step][0], "replay clock")
        verified = process(self, objects, checker, polygons, current_timestamp=current_timestamp)
        tracks = [v.track_data(t) for t in verified]
        for t, old in zip(tracks, f["tracks"], strict=True):
            check(all(t[k] == old[k] for k in ("id","c","coast","b","ratio","spatial","inside")), "input drift")
            if t["alert"]:
                values = [c for _,c in self.track_records[t["id"]]["viol_confs"]]
                avg = sum(values)/len(values)
                check(avg >= percent/100 and not t["coast"] and t["id"] > 0, "invalid alert")
                averages[name,f["f"],t["id"]] = (avg, len(values), current_timestamp)
        trace.append(dict(f, tracks=tracks))
        return verified

    with patch.object(ev, "open_video", lambda _: nullcontext(clock)), \
         patch.object(v.tracking, "YOLO", lambda _: object()), \
         patch.object(v.tracking.ObjectTracker, "track", track), \
         patch.object(v.TemporalVerifier, "process_frame", verify), redirect_stdout(StringIO()):
        result = ev.evaluate_single_video(case["video"], case["roi"], model_path=path,
                                          cfg=cfg, crop_dir=None, diagnostics=diag)
    check(result["configuration"] == dict(base["result"]["configuration"], min_avg_confidence=percent/100),
          "more than one setting changed")
    check(len(trace) == len(samples) and len(averages) == len(diag["alerts"]), "step count")
    if percent == 40:
        check(trace == base["trace"], (key,hz,name,"status"))
        for field in ("alerts","first_confirmed_frame","observed_boxes","coasted_boxes","tracker_imgsz_counts"):
            check(json.loads(json.dumps(diag[field])) == base["diag"][field], (name,field))
        for field in ("tracks","inference_times","confirmed_count","suspected_count","normal_count"):
            check(json.loads(json.dumps(result[field])) == base["result"][field], (name,field))
    # Timing statistics from replay never leave this script.
    return dict(result=result, diag=diag, trace=trace), averages


def evaluate(m, key, hz, percent, samples, bases):
    runs, averages, tables = {}, {}, defaultdict(list)
    for name in m["cases"]:
        tag = f"{key}/{hz}/{name}"
        runs[name], details = replay(m, key, hz, name, percent, samples[tag], bases[tag])
        averages.update(details)
    with patch.object(scoring, "load_run", lambda out,meta,k,r,n: runs[n]):
        scoring.evaluate(None, m, key, hz, tables)
    for r in tables["events"]:
        avg, count, pts = averages[r["scene"],r["frame"],r["track"]]
        r.update(mean_at_alert=avg, samples_at_alert=count, verifier_time=pts)
    return {k:[dict(threshold=percent/100, **x) for x in tables[k]]
            for k in ("gt","regression","official","items","events","truck")}