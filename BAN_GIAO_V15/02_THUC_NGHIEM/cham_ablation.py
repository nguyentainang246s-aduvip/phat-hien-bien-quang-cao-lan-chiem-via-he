"""Chấm Bảng 4b từ lịch sử quan sát GT14. Chỉ ghi kết quả vào thư mục mới."""
import argparse
from pathlib import Path
from statistics import median
import hashlib
import json
import sys
import zipfile

if not __debug__:
    raise SystemExit('Không chạy với -O')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('traces',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('--experiment',type=Path,default=Path(__file__).resolve().parent)
args=parser.parse_args()
source=args.traces.resolve()
out=args.output.resolve()
sys.path.insert(0,str(args.experiment.resolve()))
from video import (C,E,sha,read,save,verify,load_settings,with_overrides,ROIManager,
                   build_checker_from_settings,score,compute_metrics_from_ground_truth,compute_box_iou)
from evaluation.scoring import MEDIAN_IOU_THRESHOLD

A=E/'du_lieu/gt14'
gt=E/'nguon/GT_V15_14.json'
meta=read(gt)
sources=meta['video_sources']
items={r['object_id']:r for r in meta['ground_truth_items']}
scene={v:f'H{n:02d}' for n,v in enumerate(sources,1)}
run=read(source/'run.json')
assert len(items)==87 and len(sources)==14 and run['source_ids']==list(sources)
assert run['protocol']=='object_alert_v4' and MEDIAN_IOU_THRESHOLD==.5
verify()
for field,p in [('origin',A/'run.json'),('traces',source/'traces.zip'),('model',C/'models/best.onnx'),
                ('scorer',C/'src/evaluation/scoring.py'),('ground_truth',gt),('helper',E/'video.py')]:
    assert sha(p)==run[field+'_sha256'],field
assert sha(A/'traces.zip')==read(A/'run.json')['traces_sha256']
cfg=with_overrides(load_settings(),**run['options'])
checker=build_checker_from_settings(cfg)

def digest_tracks(r):
    # ID và mốc, thứ tự quan sát, tọa độ, điểm, tỷ lệ giao và số lần thỏa hình học.
    payload=[r['inference_times'],{k:[t[x] for x in ('observed_steps','boxes','conf_list',
        'overlap_list','is_spatial_viol_count')] for k,t in r['tracks'].items()}]
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()

def direct(vid,r,threshold):
    # Chỉ thay quy tắc công nhận. Vẫn giữ cả hộp dưới ngưỡng trong lịch sử ghép IoU.
    s=sources[vid]
    path=E/'nguon/gt/roi'/f'{vid}.json' if vid.startswith('H') else C/s['roi_path']
    assert sha(path)==s['roi_sha256']
    roi=ROIManager(str(path))
    assert roi.validate_resolution(s['width'],s['height'])
    first={}
    for tid,t in r['tracks'].items():
        mask=[checker.check_multi(tuple(b),roi.polygons)['is_violation'] for b in t['boxes']]
        assert sum(mask)==t['is_spatial_viol_count']
        valid=[i for i,c,ok in zip(t['observed_steps'],t['conf_list'],mask,strict=True)
               if ok and c>=threshold]
        if valid:first[tid]=r['inference_times'][valid[0]]
        t['final_status']='CONFIRMED' if valid else 'NORMAL'
    return first

def localize(z,old):
    # Giải thích các nhãn đổi TP/FN giữa hai dòng cuối của 4a. Không đổi điểm chính thức.
    results=[]
    for vid in sources:
        simple=json.loads(old.read(f'bt/{vid}.json'))
        full=json.loads(z.read(f'full/{vid}.json'))['result']
        left,right=({r['object_id']:r for r in compute_metrics_from_ground_truth(
            {vid:case},gt)['item_evaluations'] if r['row_type']=='ground_truth'} for case in (simple,full))
        for oid,match in left.items():
            if match['eval_result']==right[oid]['eval_result']:continue
            assert match['eval_result']=='TP' and right[oid]['eval_result']=='FN'
            g=items[oid]['approx_box_xyxy']
            def obs(t):return {j:compute_box_iou(g,b) for j,b in zip(t['observed_steps'],t['boxes'],strict=True)}
            st=match['matched_track_id']
            bt=obs(simple['tracks'][st])
            ft=max(full['tracks'],key=lambda k:median(obs(full['tracks'][k]).values()))
            values=obs(full['tracks'][ft])
            common=set(bt)&set(values)
            results.append(dict(scene=scene[vid],object_id=oid,bt_id=st,full_nearest_id=ft,
                bt_n=len(bt),full_n=len(values),bt_iou=median(bt.values()),full_iou=median(values.values()),
                shared_n=len(common),bt_shared_iou=median(bt[i] for i in common),
                full_shared_iou=median(values[i] for i in common),full_status=full['tracks'][ft]['final_status']))
    return results

def export_comparison(sums):
    names={
        'full':'Cấu hình đầy đủ',
        'direct025':'Báo ngay khi đạt không gian và điểm ≥ 0,25',
        'direct_any':'Báo ngay khi đạt không gian, không lọc thêm điểm',
        'no_time':'Bỏ thời gian tích lũy 3 s, giữ cửa sổ 7 mẫu',
        'no_density':'Bỏ tỷ lệ quan sát tối thiểu 75%',
        'no_motion':'Bỏ quyết định chuyển động và đứng yên, giữ xác minh ROI',
        'no_roi':'Tắt xác minh ROI',
        'no_roi_conf':'Bỏ ngưỡng điểm trung bình 0,40 khi đã tắt xác minh ROI',
        'no_cooldown':'Tắt thời gian chờ giữa các ID, vẫn giữ cờ đã báo của từng ID',
        'no_ema':'Tắt làm mượt tọa độ EMA',
        'fixed640':'Suy luận 640 px cố định',
        'no_clahe':'Tắt CLAHE khi thiếu sáng',
        'no_stitch':'Tắt nối lại ID',
        'no_coast':'Tắt duy trì hộp khi mất dấu',
        'no_adaptive':'Tắt ngưỡng điểm thích ứng theo vị trí',
        'no_retention':'Dùng cùng ngưỡng 0,22 để kích hoạt và duy trì',
        'no_foot':'Bỏ kiểm tra chân biển, giữ tỷ lệ giao 30%',
        'no_area':'Bỏ mốc 30%, vẫn cần diện tích giao dương và chân biển đạt',
    }
    index={r['mode']:r for r in sums}
    assert set(names)==set(index)
    records=[]
    for key,label in names.items():
        r=index[key]
        parent=index.get(r['parent'])
        kind='Chấm lại' if r['kind']=='replay' else 'Chạy MP4'
        row={'Mã':key,'Phương án':label,'Đối chứng':r['parent'],'Cách đo':kind,
             'Video có cùng đầu vào xác minh với cấu hình đầy đủ':r['same_input'],
             'TP':r['tp'],'FP':r['fp'],'FN':r['fn'],'TN':r['tn'],
             'Precision (%)':round(r['precision']*100,2),'Recall (%)':round(r['recall']*100,2),
             'F1 (%)':round(r['f1']*100,2),'Chênh F1 (điểm phần trăm)':round((r['f1']-parent['f1'])*100,2) if parent else '',
             'Trễ trung vị TP (giây video)':round(r['median_seconds'],3),
             'Số ID cảnh báo':r['tp']+r['fp'],'Lượt phát sau chống trùng':r['emitted'],
             'Lượt xác minh ROI':r['rechecks'],'Lượt 960 px':r['n960'],'Lượt CLAHE':r['clahe']}
        records.append(row)
    save(out/'doi_chieu.csv',records)

def main():
    variants=run['variants']
    assert len(variants)==16 and run['video_runs']==224
    sums,by_video,objects=[],[],[]
    refs={}
    with zipfile.ZipFile(source/'traces.zip') as z,zipfile.ZipFile(A/'traces.zip') as old:
        assert z.testzip() is None and len(z.namelist())==224
        assert set(z.namelist())=={f'{m}/{vid}.json' for m in variants for vid in sources}
        for mode in list(variants)+['direct025','direct_any']:
            simulated=mode in ('direct025','direct_any')
            parent='full' if simulated else variants[mode][0]
            predictions={}
            records=[]
            times=[]
            for vid in sources:
                data=json.loads(z.read(('full' if simulated else mode)+'/'+vid+'.json'))
                r=data['result']
                d=data['diag']
                assert r['roi_sha256']==sources[vid]['roi_sha256'] and not d['roi_recheck_failed']
                if simulated:
                    first=direct(vid,r,.25 if mode=='direct025' else 0)
                else:
                    assert all((i-1)%12==0 for i in d['first_confirmed_frame'].values())
                    first={tid:r['inference_times'][(i-1)//12] for tid,i in d['first_confirmed_frame'].items()}
                assert set(first)=={k for k,t in r['tracks'].items() if t['final_status']=='CONFIRMED'}
                h=digest_tracks(r)
                if mode=='full':refs[vid]=h
                assert data['same_input']==(h==refs[vid])
                if mode in ('full','direct025','direct_any','no_time','no_motion','no_density','no_roi','no_roi_conf','no_cooldown'):
                    assert h==refs[vid],(mode,vid)
                count,wait,entries=score(vid,r,gt,first)
                assert len(wait)==count['tp']
                for q in entries:
                    objects.append(dict(mode=mode,scene=scene[vid],video=vid,id=q['object_id'],
                        track=q['matched_track_id'],iou=q['match_score'],result=q['eval_result'],
                        status=q['system_status'],first=first.get(q['matched_track_id'])))
                row=dict(mode=mode,scene=scene[vid],video=vid,**count,delays=json.dumps(wait),
                    tracks_sha256=h,same_input=int(h==refs[vid]),tracks=len(r['tracks']),
                    emitted='' if simulated else len(d['alerts']),
                    rechecks='' if simulated else d['roi_recheck_calls'],n960=d['tracker_imgsz_counts'].get('960',0),
                    clahe=d['clahe_count'],coasts=r['coasted_boxes'],checks=data['gate']['checks'],
                    changed=data['gate']['changed'])
                by_video.append(row)
                records.append(row)
                times.extend(wait)
                predictions[vid]=r
            met=compute_metrics_from_ground_truth(predictions,gt)
            total={k:sum(r[k] for r in records) if records[0][k]!='' else '' for k in
                   ('tp','fp','fn','tn','duplicates','same_input','tracks','emitted','rechecks','n960','clahe','coasts','checks','changed')}
            assert [total[k] for k in ('tp','fp','fn','tn')]==[met[k] for k in
                ('true_positives','false_positives','false_negatives','true_negatives')]
            assert total['tp']+total['fn']==76 and total['tp']==len(times)
            sums.append(dict(mode=mode,parent=parent,kind='replay' if simulated else 'inference',
                **total,precision=met['precision'],recall=met['recall'],f1=met['f1_score'],
                median_seconds=median(times) if times else ''))
        contrasts=localize(z,old)
    # So sánh các nhãn theo video, ID dự đoán chỉ có nghĩa trong từng lượt.
    indexed={(r['mode'],r['scene'],r['id']):r for r in objects}
    assert len(indexed)==len(objects)
    changes=[]
    for s in sums:
        mode,parent=s['mode'],s['parent']
        if not parent:continue
        for sc,key in sorted({(r['scene'],r['id']) for r in objects if r['mode'] in (mode,parent)}):
            p=indexed.get((parent,sc,key),{})
            r=indexed.get((mode,sc,key),{})
            if p.get('result')==r.get('result'):continue
            changes.append(dict(mode=mode,parent=parent,scene=sc,id=key,before=p.get('result',''),
                after=r.get('result',''),before_id=p.get('track',''),after_id=r.get('track','')))
    assert len(sums)==18 and len(by_video)==252
    out.mkdir(exist_ok=False,parents=True)
    for name,rows in [('metrics',sums),('by_video',by_video),('by_object',objects),('changes',changes),
                      ('localization',contrasts)]:
        save(out/(name+'.csv'),rows)
    export_comparison(sums)
    for s in sums:
        print(s['mode'],*(s[k] for k in ('tp','fp','fn','tn')),round(s['f1']*100,2),
              round(s['median_seconds'],3),s['same_input'])
if __name__=='__main__':main()
