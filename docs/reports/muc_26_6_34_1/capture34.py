"""26.6.34.1 · Record unmodified ObjectTracker outputs, including pre-Kalman boxes."""
import copy
import gc
import gzip
import hashlib
import json
import sys
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "muc_26_6_33"))
from probe33 import ROOT, PRE, inputs, v, check, read, sha, save

WORK = ROOT / "artifacts/runs/sweep_26_6_34_1"
DATA = HERE / "tracker_inputs.json.gz"


def reference(z, index, tag):
    raw = z.read(tag + ".json")
    check(hashlib.sha256(raw).hexdigest() == index[tag + ".json"], tag)
    return json.loads(raw)


def capture(m, tag, base):
    key, rate, name = tag.split("/")
    hz = int(rate)
    case, model = m["cases"][name], m["models"][key]["path"]
    process = v.TemporalVerifier.process_frame
    samples = []

    def observe(self, objs, checker, polygons, current_timestamp):
        check(self.min_avg_confidence == .4 and self.source_fps == hz, tag)
        check(all(t["is_coasted"] or "measured_box" in t for t in objs), tag)
        samples.append([float(current_timestamp), copy.deepcopy(objs)])
        return process(self, objs, checker, polygons, current_timestamp=current_timestamp)

    with patch.object(v.TemporalVerifier, "process_frame", observe):
        x = v.capture(case, key, model, hz)
    v.validate(x, case, key, model, hz)
    check(x["trace"] == base["trace"] and len(samples) == len(base["trace"]), tag + " trace")
    for field in ("alerts", "first_confirmed_frame"):
        check(json.loads(json.dumps(x["diag"][field])) == base["diag"][field], tag + field)
    check(x["result"]["configuration"] == base["result"]["configuration"], tag + " config")
    return samples


def run():
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    m = inputs()
    WORK.mkdir(exist_ok=True, parents=True)
    index = read(PRE/"index.json")
    head = dict(inputs=sha(PRE/"checksums.json"), script=sha(Path(__file__)),
                probe=sha(HERE.parent/"muc_26_6_33/probe33.py"))
    records = {}
    with zipfile.ZipFile(PRE/"traces.zip") as z, (WORK/"capture.log").open("a", encoding="utf8") as log:
        for n, fname in enumerate(sorted(index), 1):
            tag = fname.removesuffix(".json")
            base = reference(z, index, tag)
            cache = WORK/"captures"/fname
            if not cache.exists() or read(cache)["head"] != head:
                with redirect_stdout(log):
                    samples = capture(m, tag, base)
                save(cache, dict(head=head, samples=samples))
                gc.collect()
            records[tag] = read(cache)["samples"]
            print(n, tag, len(records[tag]), "OK", flush=True)
    steps = sum(map(len, records.values()))
    check(inputs() == m and len(records) == 104 and steps == 5120, "incomplete")
    data = json.dumps(dict(head=head, records=records), ensure_ascii=False,
                      allow_nan=False, separators=(",", ":")).encode()
    DATA.write_bytes(gzip.compress(data, mtime=0))
    save(HERE/"capture.json", dict(**head, runs=len(records), steps=steps, sha256=sha(DATA)))
    print("Matched all 104 traces and captured", steps, "inputs")


if __name__ == "__main__":
    run()