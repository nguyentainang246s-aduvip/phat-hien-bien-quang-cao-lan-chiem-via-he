"""Build the 2/8 Hz comparison and identify changed verdicts and associations."""
import csv,json
from pathlib import Path
from collections import defaultdict

HERE=Path(__file__).resolve().parent
V=json.loads((HERE/"plan.json").read_text("utf8"))["variants"]


def table(name):
    with (HERE/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def write(name,rows):
    with (HERE/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def analyze():
    gt,reg,truck,items=[table(k) for k in ("gt","regression","truck","items")]
    rows=[]
    changes=[]
    for r in gt:
        key=lambda x:(x["variant"],x["model"],x["hz"])
        before=("base",r["model"],r["hz"])
        def get(data,k):
            row,=[x for x in data if key(x)==k]
            return row
        g=get(reg,key(r))
        t=get(truck,key(r))
        b=get(gt,before)
        baseline={x["ref"]:x for x in items if key(x)==before}
        shared=defaultdict(set)
        for x in items:
            if key(x)!=key(r):
                continue
            if x["group"]=="VIOLATION":
                for tid in json.loads(x["ids"]):
                    shared[x["scene"],tid].add(x["ref"])
            old=baseline[x["ref"]]
            fields=("raw","byte","live","switches","max_sec","verdict","emitted","alerts")
            if any(old[f]!=x[f] for f in fields):
                changes.append(dict(variant=r["variant"],model=r["model"],hz=r["hz"],scene=x["scene"],ref=x["ref"],
                                    name=x["name"],**{"base_"+f:old[f] for f in fields},**{f:x[f] for f in fields}))
        rows.append(dict(variant=r["variant"],model=r["model"],hz=r["hz"],
            **{k:r[k] for k in ("tp","fp","fn","f1","live","steps","switches","small_tp","duplicates","event_fp")},
            **{"delta_"+k:int(r[k])-int(b[k]) for k in ("tp","fp","live","switches")},
            shared_ids=sum(len(s)>1 for s in shared.values()),reg_hits=g["hits"],reg_extra=int(g["alerts"])-int(g["hits"]),
            truck=t["truck_alerts"],same_id=int(bool(t["id_pre"]) and t["id_pre"]==t["id_back"])))
    return rows,changes


def render(rows):
    data=dict(rows=rows,diag=table("diagnostics"),items=[r for r in table("items")
        if r["model"]=="B_11n" and r["ref"] in ("V3_OBJ_15","V3_OBJ_16")])
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    return (HERE/"template.html").read_text("utf8").replace("/*DATA*/",raw)


if __name__=="__main__":
    rows,changes=analyze()
    write("summary",rows)
    write("changes",changes)
    (HERE/"index.html").write_text(render(rows),"utf8")
    print(len(rows),"rows",len(changes),"target changes")