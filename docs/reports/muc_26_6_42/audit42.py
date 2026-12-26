"""Check actual v1.1 annotations, real assignments and counterfactual gates on saved observations."""
import csv
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CACHE=ROOT/'artifacts/runs/audit_26_6_42'
GT=ROOT/'configs/ground_truth/v1.1/labels.json'
R=HERE.parent
PRE=R/'muc_26_6_37'
REF=R/'muc_26_6_39'
LAST=R/'muc_26_6_40'
RUN=ROOT/'artifacts/runs'
os.environ.setdefault('YOLO_CONFIG_DIR',str(CACHE/'ultralytics'))
os.environ.setdefault('YOLO_OFFLINE','true')
os.environ.setdefault('YOLO_AUTOINSTALL','false')
sys.path.insert(0,str(ROOT/'src'))
from protocol42 import alert_check,check,iou,replay,validate


def read(p):
    return json.loads(p.read_text('utf-8-sig'))


def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def save(name,data):
    with (HERE/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def geometry(gt):
    from violation.checker import ViolationChecker
    groups=defaultdict(list)
    checks=[]
    for r in gt['ground_truth_items']:
        groups[r['video_id']].append(r)
    check(set(groups)==set(gt['video_sources']),'source inventory')
    check(len({r['object_id'] for r in gt['ground_truth_items']})==45,'45 unique labels')
    check(not set(gt['metadata']['excluded_object_ids']).intersection(
        r['object_id'] for r in gt['ground_truth_items']),'exclusions')
    for s,items in groups.items():
        c=gt['video_sources'][s]
        check(sha(ROOT/c['path'])==c['sha256'] and sha(ROOT/c['roi_path'])==c['roi_sha256'],s)
        config=read(ROOT/c['roi_path'])
        poly=config['polygons']
        w,h=c['width'],c['height']
        check(config['resolution']=={'width':w,'height':h},s)
        validate(items,w,h,c['duration_sec'])
        for r in items:
            box=r['approx_box_xyxy']
            x,y,u,v=box
            result=ViolationChecker(.30,True,15).check_multi(box,poly)
            tight=ViolationChecker(.30,True,0).check_multi(box,poly)
            nearby=max((iou(box,t['approx_box_xyxy']),t['object_id']) for t in items if t!=r)
            checks.append(dict(video_id=s,object_id=r['object_id'],label=r['ground_truth_label'],
                         width=u-x,height=v-y,edge=int(x==0 or y==0 or u>=w or v>=h),
                         roi_pct=result['overlap_pct'],foot_count=sum(result['points_inside'].values()),
                         roi15=int(result['is_violation']),roi0=int(tight['is_violation']),
                         consistent=int(result['is_violation']==(r['ground_truth_label']=='VIOLATION')),
                         neighbor=nearby[1] if nearby[0] else '',max_other_iou=round(nearby[0],6)))
    save('geometry.csv',checks)
    return groups


def load(mode,hz,s,meta):
    if mode=='base':
        name=f'{hz}/{s}_full'
        p=RUN/'sweep_26_6_37'/(name+'.json')
        digest=read(PRE/'inputs.json')['traces'][name]
    else:
        variant={'roi640':'installed','fixed960':'fixed960'}[mode]
        name=f'{variant}/{hz}/{s}.json'
        p=RUN/'sweep_26_6_40'/name
        digest=read(LAST/(variant+'.json'))['files'][name]
    check(sha(p)==digest,name)
    x=read(p)
    result=x['result']
    conf=result['configuration']
    diag=x['diag']
    check(result['roi_sha256']==meta['roi_sha256'] and Path(result['video_path'])==Path(meta['path'])
          and result['frames_processed']==meta['total_frames']==result['total_frames']
          and len(result['inference_times'])==result['inference_count']==10*hz
          and conf['frame_skip']==24//hz-1 and not conf['roi_crop_enabled']
          and bool(conf.get('roi_recheck_enabled'))==(mode!='base')
          and conf['imgsz']==(960 if mode=='fixed960' else 640)
          and not diag.get('roi_recheck_failed',False),name)
    result['tracks']={int(k):t for k,t in result['tracks'].items()}
    return result,diag['alerts']


def counts(r):
    return tuple(r[k] for k in ('true_positives','false_positives','false_negatives','true_negatives'))


def main():
    from evaluation.scoring import compute_metrics_from_ground_truth
    for pins in (read(REF/'inputs.json'),read(LAST/'installed.json')['sources']):
        for name,digest in pins.items():
            check(sha(ROOT/name)==digest,name)
    gt=read(GT)
    groups=geometry(gt)
    summary,links,events,changes=[],[],[],[]
    old=rows(R/'muc_26_6_38/scores.csv')
    for mode in ('base','roi640','fixed960'):
        for hz in (2,8):
            data={s:load(mode,hz,s,gt['video_sources'][s]) for s in groups}
            original=compute_metrics_from_ground_truth({s:r for s,(r,_) in data.items()},str(GT))
            by_id={r['object_id']:r for r in original['item_evaluations']}
            if mode!='fixed960':
                expected={r['object_id']:r['eval_result'] for r in old
                          if r['mode']==mode and r['hz']==str(hz)}
                ref=next(r for r in rows(REF/'scores.csv') if r['mode']==mode and r['hz']==str(hz))
                check(counts(original)==tuple(map(int,counts(ref))),ref)
            else:
                expected={r['object_id']:r['eval_result'] for r in rows(LAST/'scores.csv')
                          if r['mode']==mode and r['hz']==str(hz)}
            check(expected=={k:r['eval_result'] for k,r in by_id.items()},(mode,hz,'reference'))
            for gate in (None,.05,.1,.25,.3,.4,.5,.55,.6,.65,.7,.75):
                header=dict(mode=mode,hz=hz,gate='v3' if gate is None else gate)
                total=[0]*4
                repeat=ties=multi=unmatched_tn=0
                for s,(r,alerts) in data.items():
                    tracks=r['tracks']
                    repeat+=alert_check(tracks,alerts)
                    result=replay(groups[s],tracks,r['inference_times'],gate)
                    total=[a+b for a,b in zip(total,result['counts'])]
                    ties+=result['ties']
                    unmatched_tn+=result['unmatched_tn']
                    inv={t:k for k,t in result['matches'].items()}
                    multi+=sum(len(v)>1 for v in result['eligible'].values())
                    for g in groups[s]:
                        oid=g['object_id']
                        tid=result['matches'].get(oid)
                        decision=result['outcomes'][oid]
                        prev=by_id[oid]
                        same=prev['matched_track_id']==tid and prev['eval_result']==decision
                        if gate is None:
                            check(same,(header,oid))
                            value=result['overlaps'].get(oid,0.)
                            check(abs(value-prev['spatial_iou'])<=.000501,oid)
                            eligible=result['eligible'][oid]
                            competitors=[a for a,ids in result['eligible'].items() if a!=oid and tid in ids]
                            links.append(dict(**header,scene=s,object_id=oid,track=tid,outcome=decision,
                                status=prev['system_status'],median_iou=round(value,6),
                                eligible='|'.join(map(str,eligible)),competing_gt='|'.join(competitors)))
                        elif not same:
                            changes.append(dict(**header,scene=s,object_id=oid,old_track=prev['matched_track_id'],
                                      new_track=tid,before=prev['eval_result'],after=decision))
                    if gate is None:
                        boxes={g['object_id']:g['approx_box_xyxy'] for g in groups[s]}
                        for event in alerts:
                            tid=event['track_id']
                            oid=inv.get(tid)
                            ordered=sorted(((iou(b,event['box']),k) for k,b in boxes.items()),reverse=True)
                            overlap=iou(boxes[oid],event['box']) if oid else 0.
                            events.append(dict(**header,scene=s,track=tid,frame=event['frame'],
                                          object_id=oid,event_iou=round(overlap,6),
                                          nearest=ordered[0][1] if ordered[0][0]>0 else '',
                                          nearest_iou=round(ordered[0][0],6),second_iou=round(ordered[1][0],6)))
                if gate is None:
                    check(tuple(total)==counts(original),header)
                tp,fp,fn,tn=total
                summary.append(dict(**header,tp=tp,fp=fp,fn=fn,tn=tn,unmatched_tn=unmatched_tn,
                               precision=round(tp/(tp+fp),6),recall=round(tp/(tp+fn),6),
                               f1=round(2*tp/(2*tp+fp+fn),6),multiple_candidates=multi,
                               tied_assignments=ties,repeat_events=repeat))
    for name,table in [('sweep',summary),('matches',links),('events',events),('changes',changes)]:
        save(name+'.csv',table)
    print('OK',len(links),'labels',len(events),'alarm events',len(summary),'profiles',len(changes),'changed assignments')


if __name__=='__main__':
    main()
