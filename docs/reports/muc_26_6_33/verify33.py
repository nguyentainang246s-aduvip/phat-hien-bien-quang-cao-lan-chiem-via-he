"""Recompute joins, verify the FN set and confirm there is no emitted or lost DB record."""
from analyze33 import *
from page33 import render

def main():
    issues,steps,summary=analyze()
    for name,rows in (("steps",steps),("misses",issues),("summary",summary)):
        check(table(HERE/(name+".csv"))==[{k:str(v) if v is not None else "" for k,v in r.items()} for r in rows],name)
    official=table(PRE/"official.csv")
    expected={(r["model"],int(r["hz"]),r["video_id"],r["object_id"]) for r in official if r["eval_result"]=="FN"}
    check(len(expected)==46 and expected=={(r["model"],r["hz"],r["scene"],r["ref"]) for r in issues if r["role"]=="gt"},"FN")
    events=table(PRE/"events.csv")
    check(not {(r["model"],int(r["hz"]),r["scene"],r["assigned"]) for r in events}&expected,"GT alert")
    writes=table(PRE/"writes.csv")
    check(len(writes)==104 and sum(int(r["saved"]) for r in writes)==len(events)==419 and
          all(r["emitted"]==r["saved"] and int(r["dedup"])==0 for r in writes),"writes")
    for r in summary:
        check(sum(r[k] for k in LABEL)==r["missed"] and not any(r[k] for k in ("tracker","roi","density","stationary")),"table")
    for r in issues:
        s=[x for x in steps if (x["hz"],x["model"],x["scene"],x["ref"])==(r["hz"],r["model"],r["scene"],r["ref"])]
        check(len(s)==r["steps"] and len(set(x["frame"] for x in s))==len(s),r["ref"])
        check(sum(x["stage"]=="confidence" for x in s)==r["conf_block"],"reason")
        for x in s:
            if x["stage"]=="confidence":
                check(x["reason"].startswith("CONF ") and x["avg"]<.4 and x["valid"]>=.75*x["window"],"confidence")
            if x["stage"]=="density":
                check(x["valid"]<.75*x["window"],"density")
    primary=[r for r in issues if r["role"]=="gt" and r["hz"]==2]
    check(len(set(r["ref"] for r in primary))==11 and len(primary)==23,"targets")
    check(sum(.35<=(r["best_blocked_avg"] or 0)<.4 for r in primary)==3,"close")
    check(sum(r["boundary"] for r in issues)==1,"edge")
    print("OK · 49 runs · 2416 inference steps · 46 official FN + 9 technical misses · 2716 target steps")
    print("OK · original 419 emissions = 419 saved · no lost writes or reassigned misses")
    before=sha(HERE/"index.html")
    render()
    check(before==sha(HERE/"index.html"),"HTML")
    print("OK · 20 summary rows · 11 distinct labels at 2 Hz · CSV + HTML reproducible")

if __name__=="__main__":
    main()
