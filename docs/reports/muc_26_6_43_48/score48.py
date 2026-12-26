"""Re-score saved traces, retaining the original labels, empty footage and all misses."""
from holdout import *
from evaluation.scoring import compute_metrics_from_ground_truth
from protocol42 import validate

def score(gt_file, out):
    verify(read(B/'lock43.json'))
    verify(read(B/'lock46.json'))
    traces=W/'new'
    verify(read(traces/'hashes.json'))
    gt=read(gt_file)
    original=read(B/'draft.json')
    check(gt['video_sources']==original['video_sources'],'source or ROI change')
    items=gt['ground_truth_items']
    check(all(g['video_id'] in gt['video_sources'] and g['appearance_time_range_sec']==[0,10]
              for g in items),'only static whole-clip tracks')
    check(len({g['object_id'] for g in items})==len(items),'duplicate id')
    if gt_file.resolve()!=(B/'draft.json').resolve():
        check(gt['metadata']['human_reviewed'] is True and
              set(gt['metadata']['approved'])==set(gt['video_sources']) and
              gt['metadata']['reviewer'].strip(),'review all scenes first')
        empty=set(gt['metadata']['empty'])
    else:
        empty={'H01'}
    check(empty==set(gt['video_sources'])-{g['video_id'] for g in items},'missing labels or empty status')
    scores,detail,alerts=[],[],[]
    def append(key,gate,v,events,sec):
        scores.append(dict(scene=key,gate=gate,tp=v[0],fp=v[1],fn=v[2],tn=v[3],
            **dict(zip(('precision','recall','f1'),metrics(*v))),events=events,seconds=sec))
    for key,c in gt['video_sources'].items():
        data=read(traces/(key+'.json'))
        r=data['result']
        r['tracks']={int(k):v for k,v in r['tracks'].items()}
        check(r['video_path']==c['path'] and r['roi_sha256']==c['roi_sha256'],key)
        ev=data['diag']['alerts']
        alerts.extend(dict(scene=key,**e) for e in ev)
        sub=[g for g in items if g['video_id']==key]
        if sub:
            validate(sub,1280,720,10)
            native=compute_metrics_from_ground_truth({key:r},str(gt_file))
            for row in native['item_evaluations']:
                detail.append({k:row.get(k) for k in ('video_id','object_id','matched_track_id','gt_label',
                    'system_status','eval_result','spatial_iou','description')})
        for gate in (None,.5):
            v=tally(sub,r['tracks'],ev,r['inference_times'],key in empty,gate)
            if sub and gate is None:
                check(v==[native[k] for k in ('true_positives','false_positives','false_negatives','true_negatives')],key)
            append(key,gate or 'v3',v,len(ev),r['duration_sec'])
    for gate in ('v3',.5):
        group=[r for r in scores if r['gate']==gate]
        append('TOTAL',gate,[sum(r[k] for r in group) for k in ('tp','fp','fn','tn')],
               sum(r['events'] for r in group),sum(r['seconds'] for r in group))
    out.mkdir(parents=True,exist_ok=False)
    save(out/'scores.csv',scores)
    if detail:
        save(out/'details.csv',detail)
    write(out/'alarms.json',alerts)
    write(out/'source.json',dict(gt_sha256=sha(gt_file),traces=sha(traces/'hashes.json'),
                                lock=sha(B/'lock46.json'),empty=sorted(empty)))
    print(scores[-2:])

if __name__=='__main__':
    if len(sys.argv)==1:
        score(B/'draft.json',B/'preliminary')
    else:
        check(len(sys.argv)==3,'reviewed.json output-folder')
        score(Path(sys.argv[1]),Path(sys.argv[2]))
