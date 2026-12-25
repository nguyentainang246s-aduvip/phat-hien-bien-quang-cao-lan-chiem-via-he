"""Run the selected common threshold through main.py, using isolated SQLite and JPEG paths."""
import gc
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from capture34 import HERE, PRE, WORK, ROOT, v, inputs, sha, read, check, save
from analyze34 import analyze, table, MODELS, RATES
import monitor26
from score26 import csv_write


def run_one(folder, case, key, spec, hz, expected, threshold):
    entry = monitor26.app.main
    process = v.TemporalVerifier.process_frame
    frames, alerts = [], []

    def invoke(argv):
        return entry([*argv, "--min-avg-conf", str(threshold)])

    def observe(self, *args, **kwargs):
        check(self.min_avg_confidence == threshold and kwargs["defer_alerts"], "monitor config")
        results = process(self, *args, **kwargs)
        frame = 1 + len(frames)*(v.RATES[hz]+1)
        frames.append(frame)
        for obj in results:
            if obj["is_new_alert"]:
                alerts.append(dict(track_id=int(obj["track_id"]), frame=frame, box=list(map(int,obj["box"]))))
        return results

    with patch.object(monitor26.app, "main", invoke), patch.object(v.TemporalVerifier, "process_frame", observe):
        data = monitor26.run(folder, case, key, spec, hz, {"diag":{"alerts":expected}})
    check(frames == list(range(1, case["frames"]+1, v.RATES[hz]+1)) and alerts == expected, str(folder))
    return dict(data, steps=len(frames), alerts=alerts)


def run():
    m = inputs()
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    pct = analyze()[3]
    events = [r for r in table("events") if float(r["threshold"]) == pct/100]
    signatures = dict(app=sha(ROOT/"main.py"),monitor=sha(Path(monitor26.__file__)))
    lock = read(PRE/"monitor.json")
    check(all(lock[n] == digest for n,digest in signatures.items()), "monitor code changed")
    parent = WORK/"monitor"
    parent.mkdir(parents=True, exist_ok=True)
    proof = dict(pct=pct, **signatures, script=sha(Path(__file__)), sweep=sha(HERE/"sweep.json"), runs={})
    rows = []
    for hz in RATES:
        for key in MODELS:
            for name, case in m["cases"].items():
                tag = f"{key}/{hz}/{name}"
                emitted = [r for r in events if r["model"]==key and int(r["hz"])==hz and r["scene"]==name]
                expected = [dict(track_id=int(r["track"]), frame=int(r["frame"]), box=json.loads(r["bbox"]))
                            for r in emitted]
                root = parent/tag
                root.mkdir(parents=True,exist_ok=True)
                head = {k:val for k,val in proof.items() if k!="runs"}
                cache = root/"done.json"
                previous = read(cache) if cache.is_file() else {}
                if previous.get("head") == head:
                    data = previous["data"]
                    check(sha(root/data["folder"]/"isolated.db") == data["db_sha"], tag)
                else:
                    # Each attempt has an empty database and a separate evidence tree.
                    folder = Path(tempfile.mkdtemp(prefix="check_", dir=root))/"run"
                    data = run_one(folder, case, key, m["models"][key], hz, expected, pct/100)
                    data["folder"] = folder.relative_to(root).as_posix()
                    save(cache, dict(head=head,data=data))
                    gc.collect()
                check(data["alerts"] == expected, tag)
                proof["runs"][tag] = data
                rows.append(dict(pct=pct, model=key, hz=hz, scene=name, role=case["role"], steps=data["steps"],
                                 emitted=len(emitted), saved=len(data["records"]),
                                 saved_hits=sum(int(c["saved"]) for c,e in zip(data["calls"],emitted,strict=True)
                                                if e["kind"]=="hit"),
                                 dedup=sum(c["duplicate"] for c in data["calls"]),
                                 jpeg=3*len(data["records"]), db_sha=data["db_sha"]))
                print(len(rows), tag, len(data["records"]), "saved", flush=True)
    check(inputs() == m and len(rows)==104 and sum(r["emitted"] for r in rows)==len(events),"coverage")
    csv_write(HERE/"writes.csv",rows)
    save(HERE/"monitor.json",proof)
    print("OK",len(rows),"runs",sum(r["saved"] for r in rows),"records")


if __name__ == "__main__":
    run()