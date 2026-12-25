"""Supplementary, post-hoc monitor checks. Not part of the common selection rule."""
import json
from pathlib import Path
import tempfile
import gc
from monitor34 import run_one, HERE, PRE, WORK, ROOT, inputs, check, table, sha, save, read, v, monitor26
from analyze34 import index, RATES
from score26 import csv_write


def targets(m):
    for pct,key,name in [(35,"B_26n","videotest5"),(31,"B_11n","videotest6")]:
        yield pct,key,2,name
    for hz in RATES:
        for name in m["cases"]:
            yield 33,"B_v8n",hz,name


def run():
    m = inputs()
    index()
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    parent = WORK/"spot"
    all_events = table("events")
    proof = dict(app=sha(ROOT/"main.py"),monitor=sha(Path(monitor26.__file__)),wrapper=sha(HERE/"monitor34.py"),
                 script=sha(Path(__file__)),sweep=sha(HERE/"sweep.json"),runs={})
    lock = read(PRE/"monitor.json")
    check(all(lock[n] == proof[n] for n in ("app","monitor")), "monitor code changed")
    rows = []
    for pct,key,hz,name in targets(m):
        tag = f"{pct}/{key}/{hz}/{name}"
        root = parent/tag
        root.mkdir(parents=True,exist_ok=True)
        events = [r for r in all_events if float(r["threshold"])==pct/100 and r["model"]==key and
                  int(r["hz"])==hz and r["scene"]==name]
        expected = [dict(track_id=int(r["track"]),frame=int(r["frame"]),box=json.loads(r["bbox"])) for r in events]
        folder = Path(tempfile.mkdtemp(prefix="check_",dir=root))/"run"
        data = run_one(folder,m["cases"][name],key,m["models"][key],hz,expected,pct/100)
        data["folder"] = folder.relative_to(root).as_posix()
        proof["runs"][tag] = data
        rows.append(dict(pct=pct,model=key,hz=hz,scene=name,role=m["cases"][name]["role"],
                         emitted=len(events),saved=len(data["records"]),
                         saved_hits=sum(int(c["saved"]) for c,e in zip(data["calls"],events,strict=True)
                                        if e["kind"]=="hit"),
                         dedup=sum(c["duplicate"] for c in data["calls"]),
                         jpeg=3*len(data["records"]),db_sha=data["db_sha"]))
        gc.collect()
        print(len(rows),tag,len(data["records"]),"saved",flush=True)
    check(inputs()==m,"source changed")
    csv_write(HERE/"spot.csv",rows)
    save(HERE/"spot.json",proof)


if __name__ == "__main__":
    run()