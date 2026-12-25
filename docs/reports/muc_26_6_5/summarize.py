"""Re-score the saved observations. GT v1.1 and the seven stress scenes stay separate."""
import csv
from statistics import median
from capture import (HERE, WORK, ROOT, read, save, sha, check, inputs, Counter,
                     ev, LABEL_FILE, json, sys)
import measure

def table(name,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (HERE/name).open("w",encoding="utf-8-sig",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=keys,lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})

def scores(by_clip):
    return ev.compute_metrics_from_ground_truth(by_clip,LABEL_FILE)

def counts(m):
    return dict(tp=m["true_positives"],fp=m["false_positives"],fn=m["false_negatives"],
                tn=m["true_negatives"],precision=m["precision"],recall=m["recall"],f1=m["f1_score"],
                extra=m["unmatched_confirmed_count"])

def checked_data(meta,index,mode,model,name):
    tag=f"{mode}/{model}/{name}"
    path=WORK/(tag+".json")
    check(sha(path)==index["files"][tag],tag)
    data=read(path)
    check(data["tag"]==tag and data["input_key"]==index["input_key"],tag)
    case=meta["cases"][name]
    result=data["result"]
    result["tracks"]={int(k):v for k,v in result["tracks"].items()}
    trace=data["trace"]
    check([f["f"] for f in trace]==list(range(1,case["frames"]+1,12)),tag)
    check(result["configuration"]["model"]==meta["models"][model]["path"],tag)
    check(all(max(x["shape"][2:])==x["size"] and x["shape"][0:2]==[1,3] for x in trace),tag)
    check([dict(frame=f["f"],track_id=t["id"],box=t["b"]) for f in trace
           for t in f["tracks"] if t["alert"]]==data["diag"]["alerts"],tag)
    check(all(not t["coast"] for f in trace for t in f["tracks"] if t["alert"]),tag)
    return data

def gt_metrics(meta,mode,model,data):
    clips={k:v["result"] for k,v in data.items()}
    gt={g["object_id"]:g for g in read(LABEL_FILE)["ground_truth_items"]}
    m=scores(clips)
    rows=m.pop("item_evaluations")
    per=[]
    prefix=dict(mode=mode,model=model)
    for name,clip in clips.items():
        cm=scores({name:clip})
        d=data[name]["diag"]
        per.append(dict(**prefix,video=name,**counts(cm),size640=d["tracker_imgsz_counts"].get("640",0),
                        size960=d["tracker_imgsz_counts"].get("960",0),cropped=d["roi_crop_count"],alerts=len(d["alerts"])))
    items=[]
    for r in rows:
        vid=r["video_id"]
        tid=r["matched_track_id"]
        c=meta["cases"][vid]
        d=data[vid]["diag"]
        hit=d["first_confirmed_frame"].get(str(tid))
        seconds=(hit-1)/c["fps"] if hit else None
        alarm=next(((a["frame"]-1)/c["fps"] for a in d["alerts"] if a["track_id"]==tid),None)
        small=side=None
        if r["object_id"] in gt:
            g=gt[r["object_id"]]
            check(g["appearance_time_range_sec"]==[0,10],g["object_id"])
            x,y,u,v=g["approx_box_xyxy"]
            side=min(u-x,v-y)*640/max(c["width"],c["height"])
            small=side<16
        check((hit is not None)==(r["eval_result"] in ("TP","FP")),r)
        items.append(dict(**prefix,video=vid,ref=r["object_id"],label=r["gt_label"],result=r["eval_result"],
                          track=tid,small=small,short_at640=side,confirmed_s=seconds,alert_s=alarm,
                          description=r["description"],status=r["system_status"],seen=r["total_detections"],
                          iou=r["spatial_iou"],confidence=r["avg_conf"],note=r["scoring_note"]))
    positive=[r for r in items if r["label"]=="VIOLATION"]
    small=[r for r in positive if r["small"]]
    times=[r["confirmed_s"] for r in positive if r["result"]=="TP"]
    sizes=Counter(str(t["size"]) for x in data.values() for t in x["trace"])
    check(len(positive)==43 and len(small)==9 and len(clips)==6 and len(gt)==45 and sum(sizes.values())==120,"GT")
    check(all(sum(x[k] for x in per)==counts(m)[k] for k in ("tp","fp","fn","tn")),"totals")
    row=dict(**prefix,**counts(m),small_tp=sum(r["result"]=="TP" for r in small),small_n=len(small),
             small_matched=sum(r["track"] is not None for r in small),median_s=median(times) if times else None,
             min_s=min(times,default=None),max_s=max(times,default=None),
             size640=sizes["640"],size960=sizes["960"],cropped=sum(x["cropped"] for x in per),
             alerts=sum(x["alerts"] for x in per),unmatched_tn=m["unmatched_tn_count"])
    return row,per,items

def regression(mode,model,scenes):
    prefix=dict(mode=mode,model=model)
    signs,alerts=[],[]
    for name,data in scenes.items():
        items=list(measure.targets(name[1:]))
        for t in items:
            t.pop("original",None)
        events,_=measure.measure(name[1:],mode,data["trace"],items)
        alerts.extend(dict(model=model,**e) for e in events)
        for t in items:
            row=t[mode]
            signs.append(dict(**prefix,ref=t["key"],name=t["name"],group=t["group"],
                         **{k:row[k] for k in ("steps","raw","byte","live","coast","ids","switches","alerts")}))
    cats={s["ref"]:s["group"] for s in signs}
    check(Counter(cats.values())==dict(inside=16,outside=7,moving=1,review=5),"scene anchors")
    hits=Counter(e["ref"] for e in alerts)
    expected={k for k,v in cats.items() if v=="inside"}
    summary=dict(**prefix,inside_hit=len(expected.intersection(hits)),missed=sorted(expected.difference(hits)),
                 alerts=len(alerts),outside_moving=sum(cats.get(e["ref"]) in ("outside","moving") for e in alerts),
                 repeats=sum(n-1 for k,n in hits.items() if k in expected),
                 review=sum(cats.get(e["ref"])=="review" for e in alerts),
                 unmatched=hits["UNMATCHED"],switches=sum(s["switches"] for s in signs if s["group"]=="inside"),
                 size960=sum(f["size"]==960 for d in scenes.values() for f in d["trace"]),
                 cropped=sum(d["diag"]["roi_crop_count"] for d in scenes.values()))
    check(sum(summary[k] for k in ("inside_hit","outside_moving","repeats","review","unmatched"))==len(alerts),"event count")
    return summary,signs,alerts

def main():
    meta=inputs()
    check(meta==read(WORK/"inputs.json"),"Input drift")
    index=read(WORK/"index.json")
    summary,per_clip,details,stress,signs,alerts=[],[],[],[],[],[]
    for mode in ("full","crop"):
        for k in meta["models"]:
            ds={name:checked_data(meta,index,mode,k,name) for name in meta["cases"]}
            gt={n:x for n,x in ds.items() if meta["cases"][n]["role"]=="gt"}
            row,per,items=gt_metrics(meta,mode,k,gt)
            summary.append(row)
            per_clip.extend(per)
            details.extend(items)
            a,b,c=regression(mode,k,{n:x for n,x in ds.items() if n not in gt})
            stress.append(a)
            signs.extend(b)
            alerts.extend(c)
            print(row)
            print(a)
    for name,rows in (("video_B",summary),("per_clip",per_clip),("objects",details),("regression",stress),
                      ("scene_signs",signs),("scene_alerts",alerts)):
        table(name+".csv",rows)
    save(HERE/"results.json",dict(video=summary,regression=stress,meta=meta,trace_index=index))
if __name__=="__main__":
    main()
