"""Offline paired experiment. Only the verifier confidence decision can differ."""
from capture38 import (HERE, ROOT, PRE, WORK, META, PLAN, config, setup, read, check, sha, save,
                       ev, prev, TemporalVerifier, ObjectTracker, GT, cv2, patch)
import csv
import inspect
import json
import sys
import textwrap
import time
from collections import Counter,defaultdict
from contextlib import nullcontext, redirect_stdout, ExitStack
from io import StringIO

from tracking import tracker as tracking
from roi.geometry import inference_crop
from evaluation.scoring import compute_box_iou
from ultralytics import YOLO
import measure
import score26 as protocol

VARIANTS={"base":PLAN["base"], **{f"conf{x:g}":x for x in PLAN["thresholds"]},
          **{m:PLAN["base"] for m in PLAN["secondary"]}}


class Clock:
    """For threshold-only replays. No images needed, video timestamps are preserved."""
    def __init__(self,c,base):
        self.width,self.height,self.expected,self.fps=(c[k] for k in ("width","height","frames","fps"))
        self.decoded=0
        self.info=base["result"]["video_timing"]
        self.pts={f["f"]:t for f,t in zip(base["trace"],base["result"]["inference_times"],strict=True)}

    def read(self):
        if self.decoded==self.expected:
            return False,None
        self.decoded+=1
        self.timestamp=self.pts.get(self.decoded,self.decoded/self.fps)
        return True,self.decoded

    def sampling_warning(self,*args):
        return None

    def metadata(self):
        return self.info


class Challenge:
    """One additional inference per requested frame, shared between all eligible IDs."""
    def __init__(self,mode,model,head,tables):
        self.mode,self.model,self.head,self.tables=mode,model,head,tables
        self.history={}
        self.cached=None
        self.matches={}

    def infer(self,checker,polygons):
        left,top,right,bottom=0,0,self.frame.shape[1],self.frame.shape[0]
        if self.mode=="roi640":
            bounds=inference_crop(polygons,right,bottom,self.tracker.roi_crop_padding_ratio)
            check(bounds is not None,"missing ROI")
            left,top,right,bottom=bounds
        target=PLAN["secondary"][self.mode]
        start=time.perf_counter_ns()
        cpu=time.process_time_ns()
        img=self.tracker.preprocess_lowlight(self.frame)[top:bottom,left:right]
        result,=self.model.predict(source=img,imgsz=target,conf=self.tracker.retention_conf,
                                   iou=self.tracker.iou,device="cpu",verbose=False)
        det=result.boxes.data.cpu().tolist()
        check(self.model.predictor.model.session.get_providers()==["CPUExecutionProvider"],"provider")
        self.matches={}
        choices=[]
        for j,(x,y,r,b,score,cls) in enumerate(det):
            if score<PLAN["min_conf"]:
                continue
            box=[x+left,y+top,r+left,b+top]
            if not checker.check_multi(tuple(map(int,box)),polygons)["is_violation"]:
                continue
            for t in self.items:
                if t["track_id"]<=0 or t["is_coasted"] or int(cls)!=t["class_id"]:
                    continue
                iou=compute_box_iou(t["box"],box)
                if iou>=PLAN["min_iou"]:
                    choices.append((iou,score,t["track_id"],j,box))
        used=set()
        for iou,score,tid,j,box in sorted(choices,reverse=True):
            if tid not in self.matches and j not in used:
                self.matches[tid]=(score,iou,box)
                used.add(j)
        self.cached=self.f
        self.tables["calls"].append(dict(**self.head,frame=self.f,size=target,
                   wall_ms=(time.perf_counter_ns()-start)/1e6,cpu_ms=(time.process_time_ns()-cpu)/1e6,
                   bounds=[left,top,right,bottom]))

    def accept(self,record,checker,polygons,avg):
        tid=record["track_id"]
        if record["alerted"] or (self.mode=="verify960" and self.tracker.last_infer_imgsz==960):
            return False
        # first_step changes whenever a candidate is reset, including relocations.
        state=self.history.setdefault((tid,record["first_step"]),dict(times=[],votes=[]))
        times,votes=state["times"],state["votes"]
        now=self.now
        if len(times)>=PLAN["max_attempts_per_candidate"] or (times and now-times[-1]+1e-9<PLAN["min_seconds_between_attempts"]):
            return False
        if self.cached!=self.f:
            self.infer(checker,polygons)
        times.append(now)
        score,iou,box=self.matches.get(tid,(None,None,None))
        if box is not None:
            votes.append(now)
        n=sum(now-s<=PLAN["max_vote_span_sec"]+1e-9 for s in votes)
        accept=box is not None and n>=PLAN["min_votes"]
        self.tables["votes"].append(dict(**self.head,frame=self.f,track=tid,start=record["first_step"],
                  seconds=record["observed_seconds"],avg=avg,score=score,iou=iou,box=box,votes=n,accepted=accept))
        return accept


def assisted(original,challenge):
    # Compile an in-memory copy of the hash-checked production method, changing one branch.
    # The normal timing, motion, ROI, confidence history and cooldown code is retained.
    source=textwrap.dedent(inspect.getsource(original))
    old="elif avg_conf < self.min_avg_confidence:"
    check(source.count(old)==1,"verifier branch changed")
    source=source.replace(old,"elif avg_conf < self.min_avg_confidence and not extra(record, checker, polygons, avg_conf):")
    scope=dict(original.__globals__,extra=challenge.accept)
    exec(compile(source,"<experiment-38>","exec"),scope)
    return scope["process_frame"]


def evaluate(head,case,base,samples,model,tables):
    mode,hz=head["mode"],head["hz"]
    gate=VARIANTS[mode]
    cfg=config(hz,gate)
    trace,diag=[],{}
    probe=Challenge(mode,model,head,tables)
    process=TemporalVerifier.process_frame
    second=mode in PLAN["secondary"]
    if second:
        process=assisted(process,probe)

    def track(self,frame):
        idx=len(trace)
        f=base["trace"][idx]
        self.last_infer_imgsz=f["size"]
        self.last_lowlight_applied=f["clahe"]
        self.last_roi_crop=None
        probe.tracker,probe.frame,probe.f=self,frame,f["f"]
        return samples[idx][1]

    def verify(self,objects,checker,polygons,current_timestamp):
        idx=len(trace)
        f=base["trace"][idx]
        check(current_timestamp==samples[idx][0] and self.source_fps==hz and self.min_avg_confidence==gate,"clock/gate")
        probe.items,probe.now=objects,current_timestamp
        started=time.perf_counter_ns()
        items=process(self,objects,checker,polygons,current_timestamp=current_timestamp)
        duration=(time.perf_counter_ns()-started)/1e6
        tables["timings"].append(dict(**head,frame=f["f"],verify_ms=duration))
        tracks=[dict(prev.track_data(t),reason=t.get("suspect_reason","")) for t in items]
        for t,ref in zip(tracks,f["tracks"],strict=True):
            check(all(t[k]==ref[k] for k in ["b","id","coast","c","spatial","inside","ratio"]),"primary drift")
            if t["alert"]:
                rec=self.track_records[t["id"]]
                check(t["id"]>0 and not t["coast"] and not t["moving"] and t["spatial"]
                      and self._confirm_threshold_reached(rec) and rec["observed_seconds"]>=3-1e-9,"invalid credit")
                values=[c for _,c in rec["viol_confs"]]
                avg=sum(values)/len(values)
                if avg<gate:
                    check(second and any(v["accepted"] and v["frame"]==f["f"] and v["track"]==t["id"]
                          and all(v[k]==value for k,value in head.items()) for v in tables["votes"]),"missing votes")
                tables["alerts"].append(dict(**head,frame=f["f"],track=t["id"],seconds=t["sec"],avg=avg,
                                             assisted=avg<gate,box=t["b"]))
        trace.append(dict(f,tracks=tracks))
        return items

    with ExitStack() as stack:
        if not second:
            stack.enter_context(patch.object(ev,"open_video",lambda _:nullcontext(Clock(case,base))))
        stack.enter_context(patch.object(tracking,"YOLO",lambda _:object()))
        stack.enter_context(patch.object(ObjectTracker,"track",track))
        stack.enter_context(patch.object(TemporalVerifier,"process_frame",verify))
        stack.enter_context(redirect_stdout(StringIO()))
        result=ev.evaluate_single_video(case["video"],case["roi"],cfg=cfg,crop_dir=None,diagnostics=diag)
    check(len(trace)==len(samples) and result["configuration"]==dict(base["result"]["configuration"],min_avg_confidence=gate),"settings")
    if mode=="base":
        check(trace==base["trace"] and diag["alerts"]==base["diag"]["alerts"],head)
        check(json.loads(json.dumps(result["tracks"]))==base["result"]["tracks"],"baseline")
    return result,trace,diag


def score(head,batch,tables):
    metrics=ev.compute_metrics_from_ground_truth({k:x[0] for k,x in batch.items() if META["cases"][k]["role"]=="gt"},str(GT))
    rows=metrics["item_evaluations"]
    cols="video_id object_id gt_label eval_result system_status matched_track_id avg_conf spatial_iou scoring_note".split()
    tables["scores"].extend(dict(**head,**{k:r.get(k) for k in cols}) for r in rows)
    hits=Counter()
    emitted=0
    reg=[]
    for name,(result,trace,diag) in batch.items():
        emitted+=len(diag["alerts"])
        if META["cases"][name]["role"]!="regression":
            continue
        items=protocol.references(name)
        events,_=measure.measure(name,head["mode"],trace,items)
        check(len(events)==len(diag["alerts"]),name)
        protocol.classify(items,events)
        for event in events:
            hits[event["kind"]]+=1
            reg.append(event["assigned"])
            tables["regression"].append(dict(hz=head["hz"],**event))
        if name=="S03":
            truck=protocol.truck(head,trace,items)[0]
            tables["truck"].append(truck)
    summary=dict(**head,**{k:metrics[k] for k in ("true_positives","false_positives","false_negatives",
                 "true_negatives","precision","recall","f1_score")},emitted=emitted,reg_hits=hits["hit"],
                 reg_extra=len(reg)-hits["hit"],duplicates=hits["duplicate"],truck_alerts=truck["truck_alerts"])
    tables["summary"].append(summary)
    print(head,summary["true_positives"],summary["false_positives"],summary["false_negatives"],hits,flush=True)


def write(key,rows):
    with (HERE/(key+".csv")).open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    setup()
    manifest=read(HERE/"primary.json")
    check(sha(HERE/"protocol.json")==manifest["protocol"] and sha(PRE/"inputs.json")==manifest["source"],"manifest")
    tables=defaultdict(list)
    model=YOLO(prev.resolve_model_path(ev.load_settings()),task="detect")
    # Warm a separate predictor. It has no tracker callbacks and never mutates primary track IDs.
    import numpy as np
    for size in PLAN["secondary"].values():
        model.predict(np.zeros((720,1280,3),dtype=np.uint8),imgsz=size,device="cpu",verbose=False)
    for hz in PLAN["rates"]:
        batches={m:{} for m in VARIANTS}
        for index,(name,c) in enumerate(META["cases"].items()):
            tag=f"{hz}/{name}"
            p=WORK/(tag+".json")
            ref=prev.WORK/(tag+"_full.json")
            check(sha(p)==manifest["inputs"][tag] and sha(ref)==META["traces"][tag+"_full"],tag)
            base=read(ref)
            data=read(p)
            for f,call in zip(base["trace"],data["calls"],strict=True):
                f["clahe"]=call["clahe"]
                tables["primary_cost"].append(dict(hz=hz,scene=name,frame=f["f"],**call))
            modes=list(VARIANTS)
            if index%2:
                modes.reverse()
            for mode in modes:
                head=dict(hz=hz,mode=mode,scene=name)
                batches[mode][name]=evaluate(head,c,base,data["samples"],model,tables)
            print("ok",tag,flush=True)
        for mode,batch in batches.items():
            score(dict(hz=hz,mode=mode),batch,tables)
    for name,rows in tables.items():
        if rows:
            write(name,rows)


if __name__=="__main__":
    main()
