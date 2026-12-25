"""Read-only cross-check of published CSVs and logs. Needs NumPy, no weights or session."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def read(f):
    return json.loads(f.read_text("utf8"))


def table(f):
    with f.open(encoding="utf-8-sig",newline="") as s:
        return list(csv.DictReader(s))


def check(x,why):
    if not x:
        raise ValueError(why)


def verify(root):
    stamp=read(root/"complete.json")
    for f,digest in stamp["files"].items():
        check(Path(f).name==f and hashlib.sha256((root/f).read_bytes()).hexdigest()==digest,f)
    run=read(root/"run.json")
    inputs=read(root/"inputs.json")
    check(stamp["files"]["inputs.json"]==run["manifest_sha256"],"Input SHA")
    full=table(root/"summary.csv")
    check(stamp["profiles"]==len(full)==len(run["profiles"]),"Profiles")
    samples=0
    for row,pair in zip(full,run["profiles"]):
        model,size=pair
        key=f"{model}_{size}"
        check([row["model"],int(row["px"])]==pair and stamp["mode"]==row["mode"]==run["mode"],key)
        log=read(root/(key+".json"))
        raw=table(root/(key+".csv"))
        check(log["model_sha256"]==inputs["models"][model]["sha256"] and
              log["providers"]==["CPUExecutionProvider"],"Wrong model or provider")
        check(log["samples_sha256"]==stamp["files"][key+".csv"],"Raw SHA")
        names=sorted(inputs["images"])[:run["config"]["images"]]
        check([v["image"] for v in raw]==names*int(row["rounds"]) and len(raw)==int(row["samples"]),key)
        check(all(sum(int(v[k+"_ns"]) for k in ("pre","ort","post"))==int(v["total_ns"]) for v in raw),key)
        samples+=len(raw)
        for stage in ("ort","total"):
            ms=np.array([int(v[stage+"_ns"]) for v in raw],dtype=np.float64)/1e6
            expected=dict(mean_ms=ms.mean(),fps=1000/ms.mean(),p50_ms=np.percentile(ms,50),
                          p95_ms=np.percentile(ms,95),p99_ms=np.percentile(ms,99))
            for attr,value in expected.items():
                check(math.isclose(float(row[stage+"_"+attr]),value,rel_tol=1e-10),key+" "+attr)
        check(math.isclose(float(row["rss_peak_mib"]),max(int(x["rss_bytes"]) for x in raw)/2**20),key)
        elapsed=sum(v["wall_ns"] for v in log["rounds"])
        check(math.isclose(float(row["cpu_process_pct"]),100*sum(v["cpu_ns"] for v in log["rounds"])/elapsed),key)
        check(math.isclose(float(row["wall_fps"]),1e9*len(raw)/elapsed),key)
    print("OK",stamp["mode"],len(full),"profiles",samples,"samples",root.name)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("reports",type=Path,nargs="+")
    for f in cli.parse_args().reports:
        verify(f)
