"""Tính lại bảng 4–11 và 14 từ lịch sử quan sát, không chạy mạng hay sửa nhãn."""
from pathlib import Path
import argparse
import csv
import json
import statistics as stats
import zipfile
from collections import Counter
from shapely.geometry import Polygon, box

if not __debug__:
    raise SystemExit('Chạy không có -O')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('traces', type=Path, help='Thư mục có traces.zip và run.json')
parser.add_argument('output', type=Path, help='Thư mục mới ghi kết quả chấm')
args = parser.parse_args()
source, out = args.traces.resolve(), args.output.resolve()
from video import (verify, E, C, sha, read, save, score, SCORING_PROTOCOL,
                   compute_metrics_from_ground_truth, compute_box_iou)
from evaluation.scoring import MEDIAN_IOU_THRESHOLD as gate

GT = E/'nguon/GT_V15_14.json'
spec = read(GT)
videos = spec['video_sources']
gt = {(i['video_id'], i['object_id']):i for i in spec['ground_truth_items']}
report_id = dict(zip(videos, [f'H{i:02d}' for i in range(1,15)]))
assert list(videos) == [f'H{i:02d}' for i in range(1,12)] + ['videotest4','videotest5','videotest6']
assert set(spec['metadata']['empty']) == {'H01','H11'}
assert len(gt)==len(spec['ground_truth_items'])==87
assert Counter(r['ground_truth_label'] for r in gt.values()) == {'VIOLATION':76,'NORMAL':11}

def geometry(vid):
    s = videos[vid]
    path = E/'nguon/gt/roi'/f'{vid}.json' if vid.startswith('H') else C/s['roi_path']
    assert sha(path)==s['roi_sha256']
    raw=read(path)
    assert [raw['resolution'][k] for k in ('width','height')] == [s['width'],s['height']]
    polys=[Polygon(p) for p in raw['polygons']]
    assert polys and all(p.is_valid and p.area>0 for p in polys)
    group='multi' if len(polys)>1 else ('left' if polys[0].centroid.x < s['width']/2 else 'right')
    return group,polys

def candidates(it,result):
    start,end=it['appearance_time_range_sec']
    times=result['inference_times']
    for tid,t in result['tracks'].items():
        u=[compute_box_iou(it['approx_box_xyxy'],b) for j,b in zip(t['observed_steps'],t['boxes'])
           if start<=times[j]<=end]
        if u and max(u)>0:
            yield dict(track=tid,median_iou=stats.median(u),peak_iou=max(u),observations=len(u),
                       hits_at_050=sum(x>=gate for x in u),status=t['final_status'])

def explain(it,row,r,extras):
    # Ngưỡng 0,40 chỉ mô tả cặp gần ngưỡng trong bảng 14, không tham gia chấm.
    c=list(candidates(it,r))
    matched=row['matched_track_id']
    if matched is not None:
        best=next(x for x in c if x['track']==matched)
        assert best['median_iou']>=gate and best['status']!='CONFIRMED'
        kind='matched_unconfirmed'
    elif not c:
        best=dict(track='',median_iou=0,peak_iou=0,observations=0,hits_at_050=0,status='')
        kind='no_intersection'
    else:
        best=max(c,key=lambda x:(x['median_iou'],x['peak_iou']))
        if .4<=best['median_iou']<gate and best['track'] in extras:
            kind='borderline_fp'
        elif best['median_iou']<.4:
            kind='weak'
        else:
            kind='other'
    return dict(scene=report_id[it['video_id']],video=it['video_id'],object_id=it['object_id'],
                description=it['description'],height_px=it['approx_box_xyxy'][3]-it['approx_box_xyxy'][1],
                category=kind,**best,highest_iou=max((x['peak_iou'] for x in c),default=0))

def signed_times(r,diag):
    if diag is None:
        return {k:r['inference_times'][t['observed_steps'][0]] for k,t in r['tracks'].items()}
    assert not diag['roi_recheck_failed']
    assert all((i-1)%12==0 for i in diag['first_confirmed_frame'].values())
    return {t:r['inference_times'][(i-1)//12] for t,i in diag['first_confirmed_frame'].items()}

def main():
    verify()
    run=read(source/'run.json')
    assert run['ground_truth_sha256']==sha(GT) and run['traces_sha256']==sha(source/'traces.zip')
    assert run['protocol']==SCORING_PROTOCOL and run['source_ids']==list(videos)
    assert run['model_sha256']==sha(C/'models/best.onnx')
    assert run['scorer_sha256']==sha(C/'src/evaluation/scoring.py') and gate==.5
    assert run['helper_sha256']==sha(E/'video.py')
    modes=list(run['variants'])+run['shared_controls']
    assert len(modes)==16
    rows,details,summary,scenes,coverage,misses,objects=[],[],[],[],[],[],[]
    with zipfile.ZipFile(source/'traces.zip') as z:
        assert z.testzip() is None and len(z.namelist())==224
        assert set(z.namelist())=={f'{m}/{v}.json' for m in modes for v in videos}
        for mode in modes:
            results={}
            delays=[]
            for vid,meta in videos.items():
                blob=json.loads(z.read(f'{mode}/{vid}.json'))
                r=blob.get('result',blob)
                diag=blob.get('diag')
                assert (diag is None) == (mode in run['shared_controls'])
                assert len(r['inference_times'])==20
                if diag is not None:
                    assert r['roi_sha256']==meta['roi_sha256'] and r['video_path']==meta['path']
                results[vid]=r
                times=signed_times(r,diag)
                d,t,items=score(vid,r,GT,times)
                assert len(t)==d['tp']
                delays.extend(t)
                rows.append(dict(mode=mode,scene=report_id[vid],video=vid,**d,delays=json.dumps(t),
                                 n640=diag['tracker_imgsz_counts'].get('640',0) if diag else 20,
                                 n960=diag['tracker_imgsz_counts'].get('960',0) if diag else 0,
                                 rechecks=diag['roi_recheck_calls'] if diag else 0))
                for x in items:
                    details.append(dict(mode=mode,scene=report_id[vid],video=vid,id=x['object_id'],
                                        track=x['matched_track_id'],iou=x['match_score'],result=x['eval_result']))
                if mode!='full':
                    continue
                loc,polys=geometry(vid)
                scenes.append(dict(scene=report_id[vid],video=vid,seconds=r['duration_sec'],roi_group=loc,
                                   **d,emitted=len(diag['alerts'])))
                extras={q['matched_track_id'] for q in items if q['row_type']=='unmatched_alert'}
                for x in items:
                    objects.append(dict(scene=report_id[vid],**x))
                    if x['gt_label']!='VIOLATION':
                        continue
                    it=gt[vid,x['object_id']]
                    b=box(*it['approx_box_xyxy'])
                    fraction=max(p.intersection(b).area/b.area for p in polys)
                    coverage.append(dict(scene=report_id[vid],video=vid,id=it['object_id'],fraction=fraction,
                                         group=sum(fraction>=y for y in [.3,.5,.8]),found=int(x['eval_result']=='TP')))
                    if x['eval_result']=='FN':
                        misses.append(explain(it,x,r,extras))
            m=compute_metrics_from_ground_truth(results,str(GT))
            current=[x for x in rows if x['mode']==mode]
            assert len(current)==14
            tp,fp,fn,tn,dup,n640,n960,rc=[sum(x[k] for x in current) for k in
                                          ('tp','fp','fn','tn','duplicates','n640','n960','rechecks')]
            assert [tp,fp,fn,tn]==[m[k] for k in ('true_positives','false_positives','false_negatives','true_negatives')]
            assert tp+fn==76 and fp>=dup and len(delays)==tp and n640+n960==280
            summary.append(dict(mode=mode,tp=tp,fp=fp,fn=fn,tn=tn,alerts=tp+fp,duplicates=dup,
                                precision=m['precision'],recall=m['recall'],f1=m['f1_score'],
                                delay=stats.median(delays) if delays else None,n640=n640,n960=n960,rechecks=rc))
            if mode=='full':
                baseline={k:v for k,v in m.items() if k!='item_evaluations'}
    assert len(misses)==baseline['false_negatives'] and len(coverage)==76
    bins=[]
    for i in range(4):
        g=[x for x in coverage if x['group']==i]
        bins.append(dict(group=i,gt=len(g),tp=sum(x['found'] for x in g)))
    out.mkdir(exist_ok=False,parents=True)
    for name,data in [('metrics',summary),('by_video',rows),('by_object',details),('scenes',scenes),
                      ('objects',objects),('coverage',coverage),('bins',bins),('misses',misses)]:
        save(out/(name+'.csv'),data)
    (out/'summary.json').write_text(json.dumps(dict(video_count=len(scenes),seconds=sum(x['seconds'] for x in scenes),
        protocol=SCORING_PROTOCOL,threshold=gate,**baseline),indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('OK',len(summary),'modes',len(rows),'video / mode scores',len(misses),'FN',Counter(x['category'] for x in misses))
if __name__=='__main__':
    main()
