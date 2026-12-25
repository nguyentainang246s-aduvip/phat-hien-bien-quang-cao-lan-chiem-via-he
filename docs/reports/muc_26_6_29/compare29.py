"""Compare local CPU replay with archived ONNX scores, without requiring the PT runtime."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
from audit29 import original as audit,verify_policy
from bench import read,sha,check


def verify(file, folder):
    verify_policy()
    meta=read(folder/"complete.json")
    src=read(file)
    keys={k for k in audit.RUNS if k.startswith("B_")}
    check(sha(file)==meta["audit"] and src["issues"]==[] and set(meta["models"])==keys,"Sai lần chạy")
    check(set(meta["files"])=={"gt.json"}|{f"{k}_{n}.json" for k in keys for n in (640,960)},"Sai tệp")
    for name,h in meta["files"].items():
        check(sha(folder/name)==h,name)
    gt=read(folder/"gt.json")
    check(hashlib.sha256(audit.canonical(gt).encode()).hexdigest()==audit.GT_SHA,"Sai GT")
    comparisons=[]
    for k in sorted(keys):
        a=src["runs"][k]
        check(a["status"]=="ok" and a["hashes"]["best.onnx"]==meta["models"][k]["onnx"],k)
        for s in (640,960):
            original=a["valid"][str(s)]["onnx"]
            preds=read(folder/f"{k}_{s}.json")
            audit.predictions(preds,gt)
            local=audit.metrics(copy.deepcopy(gt),preds,audit.P["metrics"])
            check(set(local)==set(original),k)
            delta={field:local[field]-original[field] for field in original}
            equal=all(math.isclose(diff,0,abs_tol=1e-9) for diff in delta.values())
            comparisons.append(dict(model=k,px=s,predictions=len(preds),metrics=local,
                                    difference_cpu_minus_colab=delta,matched=equal))
            print(k,s,"OK" if equal else {f:v for f,v in delta.items() if v})
    return dict(**meta,images=len(gt["images"]),boxes=len(gt["annotations"]),
                comparisons=comparisons,matched=sum(r["matched"] for r in comparisons))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("audit","replay","out"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    report=verify(args.audit,args.replay)
    with args.out.open("x",encoding="utf8") as stream:
        json.dump(report,stream,ensure_ascii=False,indent=2,allow_nan=False)
    if report["matched"]!=8:
        raise SystemExit(2)
