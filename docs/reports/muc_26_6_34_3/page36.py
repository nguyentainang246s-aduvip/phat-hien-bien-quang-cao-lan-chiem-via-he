"""Build offline comparisons from the measured results."""
from pathlib import Path
import csv,json
HERE=Path(__file__).resolve().parent
V=json.loads((HERE/"plan.json").read_text("utf8"))["variants"]


def table(name):
    with (HERE/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["variant"],r["model"],r["hz"]


def analyze():
    truck={key(x):x for x in table("truck")}
    reg={key(x):x for x in table("regression")}
    verdicts={}
    for x in table("official"):
        verdicts.setdefault(key(x),{})[x["object_id"]]=x["eval_result"]
    rows,changes=[],[]
    for x in table("gt"):
        k=key(x)
        base=("base",*k[1:])
        t=truck[k]
        r=reg[k]
        row={f:x[f] for f in ("variant","model","hz","tp","fp","fn","f1","alerts","event_fp","hits","small_tp")}
        for oid in sorted(verdicts[k].keys()|verdicts[base].keys()):
            a,b=[verdicts[i].get(oid,"-") for i in (base,k)]
            if a!=b:
                changes.append(dict(variant=k[0],model=k[1],hz=k[2],object_id=oid,baseline=a,result=b))
        row.update(reg_hits=r["hits"],reg_extra=str(int(r["alerts"])-int(r["hits"])),
                   **{f:t[f] for f in ("id_pre","id_back","between_live_s","held","absent","confirmed_after_s","alert_s","truck_alerts")},
                   base_confirm=truck[base]["confirmed_after_s"],base_alert=truck[base]["alert_s"])
        rows.append(row)
    return rows,changes


def render(rows,changes):
    timeline=[{k:x[k] for k in ("variant","model","hz","time","frame","track","state","status","seconds","alert")} for x in table("timeline")]
    data=json.dumps([rows,changes,timeline,table("controls")],ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (HERE/"template.html").read_text("utf8").replace("/*DATA*/",data)


if __name__=="__main__":
    rows,changes=analyze()
    for name,data in (("summary",rows),("changes",changes)):
        with (HERE/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    (HERE/"index.html").write_bytes(render(rows,changes).encode())
    print(len(rows),"settings by model and rate,",len(changes),"verdict changes")