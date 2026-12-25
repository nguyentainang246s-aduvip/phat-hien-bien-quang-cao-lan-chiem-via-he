"""Pair cold starts by model, ROI mode and repeat number. Timing is descriptive only."""
import csv
from statistics import median
from datetime import datetime
from revision import check_version
from measure import D, TRACKER, META, load, require, sha

def analyze():
    check_version()
    current=load(D/"revision.json")
    rows=[]
    spans=[]
    for model,source in META["models"].items():
        for mode,rep in [("full",1),("full",2),("full",3),("crop",1)]:
            filename=f"{model}_{mode}_{rep}.json"
            runs=[load(D/"raw"/stage/filename) for stage in ("before","after")]
            row=dict(model=model,mode=mode,rep=rep)
            for stage,x in zip(("before","after"),runs):
                require((x["run"],x["mode"],x["trial"],x["stage"])==(model,mode,rep,stage),filename)
                require(x["model_sha"]==source["sha"]==sha(source["path"]),filename)
                hashes=current["inputs"].copy()
                if stage=="before":
                    hashes[TRACKER]=current["original"]
                require(x["files"]==hashes,filename)
                spans.append(tuple(datetime.fromisoformat(x[k]) for k in ("started","ended")))
                s=x["sessions"]
                require(all(k["threads"]==4 and k["providers"]==["CPUExecutionProvider"] for k in s),filename)
                require([(k["phase"],k["calls"]) for k in s]==
                        ([("build",0),("track",20)] if stage=="before" else [("track",20)]),filename)
                if stage=="before":
                    require(any(t.endswith(" names") for t in s[0]["stack"]),filename)
                t=x["times"]
                require(t["startup_ms"]==t["build_ms"]+t["first_track_ms"],filename)
                require(x["trace"][0]["ms"]==t["first_track_ms"],filename)
                r=x["report"]
                require(len(x["trace"])==r["inference_count"]==20 and r["frames_processed"]==240,filename)
                require(r["configuration"]["roi_crop_enabled"]==(mode=="crop") and r["save_failures"]==0 and
                        r["verified_records"]*3==r["decoded_images"] and r["journal_mode"].lower()=="wal",filename)
                stats=dict(sessions=len(s),build_ms=t["build_ms"],first_ms=t["first_track_ms"],
                    startup_ms=t["startup_ms"],unused_init_ms=sum(a["init_ms"] for a in s if a["calls"]==0),
                    active_init_ms=s[-1]["init_ms"],rss_build_delta_mib=t["rss_built"]-t["rss_before"],
                    rss_track_max_mib=max(a["rss"] for a in x["trace"]),
                    steady_ms=median(a["ms"] for a in x["trace"][1:]))
                row.update({stage+"_"+k:v for k,v in stats.items()})
            a,b=runs
            require(all(a["report"][k]==b["report"][k] for k in
                ("configuration","sizes_used","verified_records","duplicate_alerts","decoded_images",
                 "confirmed_alerts_saved","save_failures")),filename)
            for i,(prev,new) in enumerate(zip(a["trace"],b["trace"])):
                require(all(prev[k]==new[k] for k in ("size","objects","verified")),(filename,i))
            row.update(saved_ms=row["before_startup_ms"]-row["after_startup_ms"],
                       alerts=sum(t[-1] for f in b["trace"] for t in f["verified"]),
                       records=b["report"]["verified_records"],dedup=b["report"]["duplicate_alerts"])
            require(row["alerts"]==row["records"]+row["dedup"],filename)
            rows.append(row)
    spans.sort()
    require(all(a[1]<=b[0] for a,b in zip(spans,spans[1:])),"overlap")
    return rows

def write():
    rows=analyze()
    with (D/"comparison.csv").open("w",encoding="utf-8-sig",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for key in META["models"]:
        subset=[r for r in rows if r["model"]==key and r["mode"]=="full"]
        def med(k):
            return round(median(r[k] for r in subset),2)
        print(key,*[med(a+"_"+b) for b in ("build_ms","first_ms","startup_ms","rss_build_delta_mib",
                    "rss_track_max_mib","steady_ms") for a in ("before","after")],med("before_unused_init_ms"))
    print("all 16 pairs",sum(r["records"] for r in rows),sum(r["dedup"] for r in rows),
          "median unused init",median(r["before_unused_init_ms"] for r in rows))
if __name__=="__main__":
    write()
