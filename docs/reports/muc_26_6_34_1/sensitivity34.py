"""Show the contribution of each labelled clip without treating frames as replicates."""
from collections import Counter
from fractions import Fraction
from analyze34 import index, MODELS, RATES, analyze, write


def metrics(group, omitted):
    counts = Counter(r["eval_result"] for r in group["official"] if r["video_id"] != omitted)
    tp, fp, fn = (counts[k] for k in ("TP", "FP", "FN"))
    return tp, fp, fn, Fraction(2*tp,2*tp+fp+fn)


def sensitivity():
    groups = index()
    pct = analyze()[3]
    names = sorted(set(r["video_id"] for r in groups[40,MODELS[0],2]["official"]))
    if len(names) != 6:
        raise ValueError("Six GT clips required")
    rows = []
    for h in RATES:
        for omit in ["ALL_INCLUDED",*names]:
            scores = {k:metrics(groups[pct,k,h],omit) for k in MODELS}
            for key, (tp,fp,fn,f1) in scores.items():
                bt,bf,bn,b1 = metrics(groups[40,key,h],omit)
                rows.append(dict(pct=pct,hz=h,omitted=omit,model=key,baseline_f1=float(b1),
                                 tp=tp,fp=fp,fn=fn,f1=float(f1),gain=tp-bt,delta_pp=float(100*(f1-b1)),
                                 top=int(f1==max(x[3] for x in scores.values()))))
    return rows


if __name__ == "__main__":
    write("sensitivity",sensitivity())