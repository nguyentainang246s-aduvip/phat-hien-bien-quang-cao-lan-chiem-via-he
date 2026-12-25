"""26.6.26 · Replay the verified traces. Keep GT, engineering references and writes separate."""
import argparse
import csv
import json
from collections import Counter,defaultdict
from pathlib import Path

from video26 import GT, HERE, RATES, ev, sha, check, save, read, bench
from verify26 import verify, load_run
import measure


def references(name):
    if name.startswith("S"):
        items=list(measure.targets(name[1:]))
        for t in items:
            t.pop("original",None)
        return items
    return [dict(key=g["object_id"],group=g["ground_truth_label"],name=g["description"],
                 box=g["approx_box_xyxy"]) for g in read(GT)["ground_truth_items"] if g["video_id"]==name]


def short_edge(item,c):
    if "box" in item:
        x,y,r,b=item["box"]
        return min(r-x,b-y)*640/max(c["width"],c["height"])


def timing(head,name,c,x):
    d,r=x["diag"],x["result"]
    counts=Counter(f["size"] for f in x["trace"])
    lat=r["latency_stats"]
    return dict(**head,scene=name,role=c["role"],frames=c["frames"],steps=len(x["trace"]),
                alerts=len(d["alerts"]),wall_sec=d["wall_sec"],cpu_sec=d["process_cpu_sec"],
                processing_fps=r["processing_fps"],inference_hz=r["inference_hz"],
                warmup_ms=lat["warmup_frame_ms"],p50_ms=lat["inferred_frame_p50_ms"],
                p95_ms=lat["inferred_frame_p95_ms"],n320=counts[320],n640=counts[640],n960=counts[960])


# Region gates and observation windows from 26.6.19. Only applicable to the pinned S03.
def truck_region(f, box):
    # Manually inspected S03 only. Never extrapolate these gates to new vehicles.
    x, y, right, bottom = box[:4]
    if 1 <= f <= 52 and 630 < x < 670 and 475 < y < 520 and 740 < right < 780 and 580 < bottom < 630:
        return 'truck'
    if f == 169 and 1150 < x < 1180 and 480 < y < 520 and right >= 1270 and bottom > 640:
        return 'truck'
    if 94 <= f <= 133 and 850 < x < 880 and 465 < y < 485 and 925 < right < 950 and 490 < bottom < 520:
        return 'fragment'
    return 'unassigned'


def truck(head, trace, items):
    boxes = {t['key']: t['box'] for t in items}
    rows, candidates = [], []
    for frame in trace:
        f = frame['f']
        layers = Counter()
        sign = []
        for layer in ('raw','byte','tracks'):
            for item in frame[layer]:
                tr = layer == 'tracks'
                b = item['b'] if tr else item[:4]
                key, iou = measure.allocate(b, boxes)
                if key is None:
                    kind = truck_region(f, b)
                    level = ('held' if item['coast'] else 'live') if tr else layer
                    layers[kind+'_'+level] += 1
                    candidates.append(dict(**head, frame=f, time=frame['t'], region=kind, layer=level,
                                           box=b, score=item['c'] if tr else item[4 if layer=='raw' else 5],
                                           track=item['id'] if tr else int(item[4]) if layer=='byte' else '',
                                           spatial=item['spatial'] if tr else '', state=item['state'] if tr else '',
                                           alert=item['alert'] if tr else '', max_iou=round(iou,4)))
                elif tr and key == '03.1' and item['id']>0:
                    sign.append((not item['coast'],iou,item))
        t=max(sign,key=lambda x:x[:2])[2] if sign else {}
        rows.append(dict(**head, frame=f, time=frame['t'], size=frame['size'],
                         status=('held' if t.get('coast') else 'live') if t else 'absent',
                         track=t.get('id'), state=t.get('state'), seconds=t.get('sec'), alert=t.get('alert',False),
                         **{kind+'_'+level:layers[kind+'_'+level] for kind in ('truck','fragment')
                            for level in ('raw','byte','live','held')}))
    live=[r for r in rows if r['status']=='live']
    before=next((r for r in reversed(live) if r['frame']<=85),{})
    back=next((r for r in live if r['frame']>121),{})
    pair=bool(before and back)
    gap=[r for r in rows if pair and before['frame']<r['frame']<back['frame']]
    confirmed=[r for r in live if back and r['frame']>=back['frame'] and r['state']=='CONFIRMED']
    summary=dict(**head,raw_truck_boxes=sum(r['truck_raw'] for r in rows),
                 raw_truck_frames=[r['frame'] for r in rows if r['truck_raw']],
                 byte_truck_steps=sum(bool(r['truck_byte']) for r in rows),
                 live_truck_steps=sum(bool(r['truck_live']) for r in rows),
                 held_truck_steps=sum(bool(r['truck_held']) for r in rows),
                 truck_alerts=sum(bool(r['alert']) for r in candidates if r['region']=='truck'),
                 fragment_live_steps=sum(bool(r['fragment_live']) for r in rows),
                 last_live=before.get('frame'),first_back=back.get('frame'),
                 id_pre=before.get('track'),id_back=back.get('track'),
                 between_live_s=back['time']-before['time'] if pair else None,
                 held=sum(r['status']=='held' for r in gap) if pair else None,
                 absent=sum(r['status']=='absent' for r in gap) if pair else None,
                 intervening_live=sum(r['status']=='live' for r in gap) if pair else None,
                 state_back=back.get('state'),confirmed_after_s=confirmed[0]['time'] if confirmed else None,
                 alert_s=[r['time'] for r in rows if r['alert']])
    return summary,rows,candidates


def classify(items,events,official=None):
    """One positive per reference. For GT use official track assignment across the clip."""
    labels={t["key"]:t["group"] for t in items}
    matched={} if official is None else {r["matched_track_id"]:r["object_id"] for r in official
        if r["row_type"]=="ground_truth" and r["matched_track_id"] is not None}
    hits=Counter()
    spatial=Counter()
    for e in events:
        ref=e["ref"] if official is None else matched.get(e["track"],"UNMATCHED")
        group=labels.get(ref,"unmatched")
        hits[ref]+=1
        if group in ("VIOLATION","inside"):
            kind="hit" if hits[ref]==1 else "duplicate"
        else:
            kind=group
        spatial[e["ref"]]+=1
        e.update(assigned=ref,kind=kind,repeat_at_positive=(labels.get(e["ref"]) in ("VIOLATION","inside")
                                                         and spatial[e["ref"]]>1))
    return hits


def tot(head,rows,events,official):
    pos=[t for t in rows if t["group"] in ("VIOLATION","inside")]
    small=[t for t in pos if t["small"]]
    counts=Counter(e["kind"] for e in events)
    misses=[t["ref"] for t in pos if not t["emitted"]]
    check(len(pos)==len(misses)+counts["hit"],"Ghép sự kiện không nhất quán")
    result=dict(**head,clips=len({t["scene"] for t in rows}),targets=len(pos),
                alerts=len(events),hits=counts["hit"],missed=misses,
                duplicates=counts["duplicate"],spatial_repeats=sum(e["repeat_at_positive"] for e in events),
                unmatched=counts["unmatched"],
                small_n=len(small),small_hits=sum(bool(t["emitted"]) for t in small),
                switches=sum(t["switches"] for t in pos),live=sum(t["live"] for t in pos),
                steps=sum(t["steps"] for t in pos))
    if official is None:
        result.update(outside=counts["outside"],moving=counts["moving"],review=counts["review"])
    else:
        result.update(tp=official["true_positives"],fp=official["false_positives"],
                      fn=official["false_negatives"],tn=official["true_negatives"],
                      precision=official["precision"],recall=official["recall"],f1=official["f1_score"],
                      small_tp=sum(t["verdict"]=="TP" for t in small),normal_alerts=counts["NORMAL"],
                      event_fp=len(events)-counts["hit"],event_fn=len(misses),
                      event_precision=counts["hit"]/len(events) if events else None,
                      event_recall=counts["hit"]/len(pos) if pos else None,
                      event_f1=2*counts["hit"]/(len(events)+len(pos)) if events or pos else None)
    return result


def evaluate(out,meta,key,hz,tables):
    head=dict(mode=meta["mode"],model=key,hz=hz)
    runs={n:load_run(out,meta,key,hz,n) for n in meta["cases"]}
    gt={n:x["result"] for n,x in runs.items() if meta["cases"][n]["role"]=="gt"}
    metrics=ev.compute_metrics_from_ground_truth(gt,str(GT)) if gt else None
    if metrics:
        tables["official"].extend(dict(**head,**r) for r in metrics["item_evaluations"])
    for role in ("gt","regression"):
        rows,events=[],[]
        for name,x in runs.items():
            c=meta["cases"][name]
            if c["role"]!=role:
                continue
            tables["timing"].append(timing(head,name,c,x))
            items=references(name)
            observed,other=measure.measure(name,"full",x["trace"],items)
            check(len(observed)==len(x["diag"]["alerts"]),name)
            official=[r for r in metrics["item_evaluations"] if r["video_id"]==name] if role=="gt" else None
            hits=classify(items,observed,official)
            for e in observed:
                e.pop("mode")
                events.append(dict(**head,role=role,**e))
            for r in other:
                r.pop("mode")
                tables["review"].append(dict(**head,role=role,**r))
            labels={r["object_id"]:r for r in official or [] if r["row_type"]=="ground_truth"}
            for t in items:
                k=t["key"]
                v=labels.get(k,{})
                short=short_edge(t,c)
                rows.append(dict(**head,role=role,scene=name,ref=k,name=t["name"],group=t["group"],
                                 short640=short,small=short is not None and short<16,
                                 verdict=v.get("eval_result"),matched=v.get("matched_track_id"),
                                 emitted=hits[k],**t["full"]))
            if name=="S01":
                # Trace every real detection associated to 01.7. Report running confidence
                # only for a single uninterrupted spatial track, never across a gap.
                boxes={t["key"]:t["box"] for t in items if "box" in t}
                seq=[]
                for f in x["trace"]:
                    matches=[t for t in f["tracks"] if not t["coast"] and t["id"]>0 and
                             measure.allocate(t["b"],boxes)[0]=="01.7"]
                    t=matches[0] if len(matches)==1 else {}
                    if not t.get("spatial") or t.get("moving") or (seq and t.get("id")!=seq[-1]["id"]):
                        seq.clear()
                    if t.get("spatial") and not t.get("moving"):
                        seq.append(t)
                    tables["small_s01"].append(dict(**head,frame=f["f"],time=f["t"],track=t.get("id"),
                        confidence=t.get("c"),segment_mean=sum(v["c"] for v in seq)/len(seq) if seq else None,
                        seconds=t.get("sec"),status=t.get("state"),alert=t.get("alert")))
            if name=="S03":
                summary,timeline,candidates=truck(head,x["trace"],items)
                tables["truck"].append(summary)
                tables["timeline"].extend(timeline)
                tables["candidates"].extend(candidates)
        if rows:
            tables[role].append(tot(head,rows,events,metrics if role=="gt" else None))
            tables["items"].extend(rows)
            tables["events"].extend(events)


def csv_write(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fields)
        w.writeheader()
        for row in rows:
            w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v
                        for k,v in row.items()})


def score(out):
    meta=verify(out)
    tables=defaultdict(list)
    for key in meta["models"]:
        for hz in meta["rates"]:
            evaluate(out,meta,key,hz,tables)
    dest=out/"scores"
    dest.mkdir(exist_ok=True)
    for name,rows in tables.items():
        csv_write(dest/(name+".csv"),rows)
    save(dest/"provenance.json",dict(mode=meta["mode"],capture=sha(out/"capture.json"),
         score=sha(HERE/"score26.py"),verify=sha(HERE/"verify26.py"),
         files={name:sha(dest/(name+".csv")) for name in tables}))
    print(dest)
    return tables


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("capture",type=Path)
    score(cli.parse_args().capture)
