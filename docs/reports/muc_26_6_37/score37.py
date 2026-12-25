"""Score v15 alerts with the project scorer. Spatial diagnostics are separate from official GT matching."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from capture37 import GT, HERE, WORK, PREV, SRC, read, sha, check, ev
import score26 as protocol
import measure

def table(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def write(name, rows):
    with (HERE/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def focus(head, trace, items, labels, keys, tables):
    boxes={i["key"]:i["box"] for i in items}
    for key in sorted(keys & boxes.keys()):
        ref=boxes[key]
        truth=labels[key]
        tid=truth["matched_track_id"]
        diary=[]
        for f in trace:
            def own(box):
                return measure.allocate(box,boxes)[0]==key
            raw=[r for r in f["raw"] if own(r[:4])]
            byte=[r for r in f["byte"] if own(r[:4])]
            gate=[r for r in f["gate"] if own(r["b"]) and r["accepted"]]
            live=[t for t in f["tracks"] if t["id"]>0 and own(t["b"]) and not t["coast"]]
            # Follow the official ID independently of the spatial reference when available.
            linked=[t for t in f["tracks"] if t["id"]==tid and not t["coast"]]
            t=linked[0] if linked else {}
            diary.append(dict(**head,object_id=key,frame=f["f"],px=f["size"],
                              raw_count=len(raw),peak=max((r[4] for r in raw),default=0),
                              byte_count=len(byte),passed_gate=len(gate),live_count=len(live),
                              spatial_ids=" ".join(str(r["id"]) for r in live),
                              matched=tid,observed=bool(t),inside=t.get("inside"),spatial=t.get("spatial"),
                              moving=t.get("moving"),conf=t.get("c"),seconds=t.get("sec",0),
                              state=t.get("state"),reason=t.get("reason",""),alert=t.get("alert",False)))
        tables["frames"].extend(diary)
        tables["diagnostics"].append(dict(**head,object_id=key,outcome=truth["eval_result"],track=tid,
            samples=len(trace),raw=sum(r["raw_count"]>0 for r in diary),
            peak=round(max(r["peak"] for r in diary),4),above020=sum(r["peak"]>=0.20 for r in diary),
            byte=sum(r["byte_count"]>0 for r in diary),gate=sum(r["passed_gate"]>0 for r in diary),
            live=sum(r["live_count"]>0 for r in diary),observed=sum(r["observed"] for r in diary),
            spatial=sum(r["spatial"]==True for r in diary),moving=sum(r["moving"]==True for r in diary),
            max_seconds=max(r["seconds"] for r in diary),avg_conf=truth["avg_conf"],
            conf_block=sum(r["reason"].startswith("CONF ") for r in diary),
            ratio_block=sum(r["reason"]=="THIEU QUAN SAT" for r in diary),
            first_alert=next((r["frame"] for r in diary if r["alert"]),None)))

def main():
    meta=read(HERE/"inputs.json")
    for file,digest in meta["sources"].items():
        check(sha(Path(file))==digest,file)
    cases=meta["cases"]
    ref=table(PREV/"scores.csv")
    tables=defaultdict(list)
    for hz in (2,8):
        runs={}
        for mode in ("full","crop"):
            batch={}
            for name,c in cases.items():
                tag=f"{hz}/{name}_{mode}"
                path=WORK/(tag+".json")
                check(sha(path)==meta["traces"][tag],tag)
                x=read(path)
                trace=x["trace"]
                check(len(trace)==len(range(0,c["frames"],24//hz)),tag)
                check(x["diag"]["roi_crop_count"]==sum(f["crop"] is not None for f in trace),tag)
                cfg=x["result"]["configuration"]
                check(cfg["model"]=="models/best.onnx" and cfg["imgsz"]==640 and cfg["frame_skip"]==24//hz-1
                      and cfg["confirm_seconds"]==3 and cfg["device"]=="cpu" and cfg["activation_conf"]==0.22
                      and cfg["retention_conf"]==0.08 and cfg["roi_crop_enabled"]==(mode=="crop")
                      and x["result"]["roi_sha256"]==c["roi_sha"],tag)
                if mode=="full":
                    check(not x["diag"]["roi_crop_count"],tag)
                else:
                    check([f["f"] for f in trace]==[f["f"] for f in runs["full"][name]["trace"]],tag)
                tracks=x["result"]["tracks"]
                x["result"]["tracks"]={int(k):v for k,v in tracks.items()}
                batch[name]=x
            runs[mode]=batch
        by_mode={}
        for mode,batch in runs.items():
            gt={name:x["result"] for name,x in batch.items() if cases[name]["role"]=="gt"}
            metrics=ev.compute_metrics_from_ground_truth(gt,str(GT))
            rows=metrics["item_evaluations"]
            by_mode[mode]={r["object_id"]:r for r in rows if r["row_type"]=="ground_truth"}
            check(len(gt)==6 and len(by_mode[mode])==45,"GT size")
            if mode=="full":
                check(Counter((r["video_id"],r["object_id"],r["eval_result"]) for r in rows)==
                      Counter((r["video_id"],r["object_id"],r["eval_result"]) for r in ref if int(r["hz"])==hz),"baseline")
            head=dict(hz=hz,view=mode)
            cols=["video_id","object_id","gt_label","eval_result","matched_track_id","system_status",
                  "spatial_iou","observations_in_window","avg_conf","scoring_note"]
            tables["scores"].extend(dict(**head,**{k:r.get(k) for k in cols}) for r in rows)
            keys=["true_positives","false_positives","false_negatives","true_negatives","precision","recall","f1_score"]
            summary=dict(**head,**{k:metrics[k] for k in keys})
            reg_events=[]
            for name,x in batch.items():
                trace=x["trace"]
                c=cases[name]
                items=protocol.references(name)
                events,_=measure.measure(name,mode,trace,items)
                check(len(events)==len(x["diag"]["alerts"]),name)
                if c["role"]=="regression":
                    protocol.classify(items,events)
                    for e in events:
                        reg_events.append(e)
                        tables["regression_events"].append(dict(hz=hz,**e))
                    if name=="S03":
                        truck=protocol.truck(head,trace,items)[0]
                        tables["truck"].append(truck)
                tables["clips"].append(dict(**head,scene=name,role=c["role"],samples=len(trace),
                    crop_samples=x["diag"]["roi_crop_count"],bounds=trace[0]["crop"],
                    px960=sum(r["size"]==960 for r in trace),alerts=len(events)))
            counted=Counter(e["kind"] for e in reg_events)
            summary.update(reg_hits=counted["hit"],reg_other=len(reg_events)-counted["hit"],
                           reg_duplicates=counted["duplicate"],truck_alerts=truck["truck_alerts"])
            tables["summary"].append(summary)
            print(summary)
        keys={k for m in by_mode.values() for k,r in m.items() if r["eval_result"] in ("FN","FP")}
        for k,r in by_mode["full"].items():
            other=by_mode["crop"][k]
            if r["eval_result"]!=other["eval_result"]:
                tables["changes"].append(dict(hz=hz,scene=r["video_id"],object_id=k,
                    full=r["eval_result"],crop=other["eval_result"],name=r["description"]))
        for mode,batch in runs.items():
            for name,x in batch.items():
                if cases[name]["role"]=="gt":
                    focus(dict(hz=hz,view=mode,scene=name),x["trace"],protocol.references(name),by_mode[mode],keys,tables)
    for name,rows in tables.items():
        write(name,rows)

if __name__=="__main__":
    main()
