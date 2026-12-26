"""Offline checks for object-level evaluation. Keep the production scorer frozen."""
from math import hypot, isfinite
from statistics import median
import re

import numpy as np
from scipy.optimize import linear_sum_assignment


def check(ok, context):
    if not ok:
        raise ValueError(context)


def validate(items, width, height, duration):
    seen, boxes = set(), set()
    check(items, "Use explicit empty-video review for zero labels")
    for item in items:
        oid = item['object_id']
        x,y,u,v = item['approx_box_xyxy']
        start,end = item['appearance_time_range_sec']
        check(oid and oid not in seen and (x,y,u,v,start,end) not in boxes, oid)
        check(0 <= x < u <= width and 0 <= y < v <= height, oid)
        check(0 <= start < end <= duration and item['ground_truth_label'] in ('VIOLATION','NORMAL'), oid)
        seen.add(oid)
        boxes.add((x,y,u,v,start,end))


def iou(g,b):
    x,y,u,v = g
    a,c,r,d = b
    overlap = max(0,min(u,r)-max(x,a))*max(0,min(v,d)-max(y,c))
    return overlap / ((u-x)*(v-y)+(r-a)*(d-c)-overlap)


def replay(items, tracks, times, gate=None):
    """Rebuild all eligible edges from observations, then re-solve the rectangular assignment."""
    check(gate is None or 0 < gate <= 1, 'gate')
    check(all(isfinite(t) and t>=0 for t in times) and all(a<b for a,b in zip(times,times[1:])), 'timestamps')
    for t in tracks.values():
        steps=t['observed_steps']
        check(steps and steps==sorted(set(steps)) and 0<=steps[0]<=steps[-1]<len(times),'steps')
    tids = list(tracks)
    cost = np.full((len(items),len(tids)),1e6)
    edges = {}
    for i,g in enumerate(items):
        start,end = g['appearance_time_range_sec']
        window = {k for k,t in enumerate(times) if start <= t <= end}
        x,y,u,v = box = g['approx_box_xyxy']
        for j,tid in enumerate(tids):
            t = tracks[tid]
            seen = t['observed_steps']
            visible = [b for k,b in zip(seen,t['boxes'],strict=True) if k in window]
            if not visible:
                continue
            overlap = median(iou(box,b) for b in visible)
            cx,cy = (median((b[k]+b[k+2])/2 for b in visible) for k in (0,1))
            dist = hypot(cx-(x+u)/2,cy-(y+v)/2)
            inside = x <= cx <= u and y <= cy <= v
            valid = (overlap >= .05 or (inside and dist <= 150)) if gate is None else overlap >= gate
            temporal = len(visible)/len(window.union(seen))
            score = .4*overlap + .3*max(0,1-dist/1000) + .3*temporal + .3*inside
            if valid and score >= .2:
                cost[i,j] = -score
                edges[i,j] = (overlap,score)
    def solve(matrix):
        return [(i,j) for i,j in zip(*linear_sum_assignment(matrix)) if matrix[i,j]<0]
    chosen = solve(cost)
    ties = 0
    for key in chosen:
        trial = cost.copy()
        trial[key] = 1e6
        alt = solve(trial)
        if len(alt)==len(chosen) and abs(sum(cost[k] for k in alt)-sum(cost[k] for k in chosen))<1e-9:
            ties += 1
    matches = {items[i]['object_id']:tids[j] for i,j in chosen}
    confirmed = {k for k,t in tracks.items() if t['final_status']=='CONFIRMED'}
    extras = sorted(confirmed-set(matches.values()))
    outcomes = {}
    for g in items:
        oid = g['object_id']
        positive = g['ground_truth_label']=='VIOLATION'
        alert = matches.get(oid) in confirmed
        outcomes[oid] = ('TP' if alert else 'FN') if positive else ('FP' if alert else 'TN')
    counts = tuple(list(outcomes.values()).count(k)+(len(extras) if k=='FP' else 0)
                   for k in ('TP','FP','FN','TN'))
    check(counts[0]+counts[1]==len(confirmed), 'confirmed count')
    return dict(counts=counts,matches=matches,ties=ties,extras=extras,outcomes=outcomes,
                unmatched_tn=sum(k not in matches and v=='TN' for k,v in outcomes.items()),
                eligible={g['object_id']:[tids[j] for j in range(len(tids)) if (i,j) in edges]
                          for i,g in enumerate(items)},
                overlaps={items[i]['object_id']:edges[i,j][0] for i,j in chosen})


def background(meta, run):
    """Reviewed empty clips use actual alarm events and observed source time."""
    check(meta.get('reviewed_empty') is True and meta.get('ground_truth_items')==[], 'review')
    check(meta.get('video_id') and meta['video_id']==run.get('video_id'), 'source')
    for key in ('sha256','roi_sha256'):
        check(isinstance(meta.get(key),str) and re.fullmatch('[0-9a-f]{64}',meta[key])
              and meta[key]==run.get(key),key)
    n = meta.get('total_frames')
    check(type(n) is int and n>0 and n==run.get('frames_processed'), 'partial video')
    check(type(run.get('inference_count')) is int and 0<run['inference_count']<=n, 'inferences')
    for obj in (meta,run):
        t = obj.get('duration_sec')
        check(type(t) in (float,int) and isfinite(t) and t>0,'duration')
    check(abs(t-meta['duration_sec'])<=.001,'time mismatch')
    events = run.get('alerts')
    check(isinstance(events,list),'missing event log')
    for event in events:
        check(isinstance(event,dict) and type(event.get('frame')) is int and 1<=event['frame']<=n
              and type(event.get('track_id')) is int,'bad event')
    return dict(video_id=meta['video_id'],seconds=t,false_alerts=len(events),
                fp_per_hour=3600*len(events)/t,any_false_alert=bool(events))


def alert_check(tracks, events):
    confirmed={tid for tid,t in tracks.items() if t['final_status']=='CONFIRMED'}
    check(confirmed=={e['track_id'] for e in events},'Track/event discrepancy')
    return len(events)-len(confirmed)


def from_run(meta, result, diagnostics, video_sha):
    timing=result.get('video_timing',{})
    check(timing.get('frame_count_verified') is True and timing.get('fps_estimated') is False,'timing')
    check(diagnostics.get('roi_recheck_failed') is False,'failed recheck')
    n=result['total_frames']
    stride=1+result['configuration']['frame_skip']
    check(n==result['frames_processed'] and stride>0 and
          result['inference_count']==len(range(0,n,stride)),'incomplete sampling')
    return background(meta,dict(video_id=meta['video_id'],sha256=video_sha,roi_sha256=result['roi_sha256'],
                    duration_sec=result['duration_sec'],frames_processed=n,inference_count=result['inference_count'],
                    alerts=diagnostics.get('alerts')))
