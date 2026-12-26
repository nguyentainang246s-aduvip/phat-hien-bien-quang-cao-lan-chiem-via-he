"""Đo đối chứng trên sáu clip phát triển. Chỉ ghi vào thư mục mới."""
from pathlib import Path
from contextlib import redirect_stdout
import csv,json,os,sys,hashlib,statistics,io,zipfile
E=Path(__file__).resolve().parent
C=E.parent/'01_HE_THONG'
os.chdir(C)
sys.path[:0]=[str(C),str(C/'src')]
os.environ.update(YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',MPLBACKEND='Agg')
import torch,cv2
from evaluation.evaluate_videos import evaluate_single_video
from evaluation.scoring import compute_metrics_from_ground_truth,compute_box_iou,SCORING_PROTOCOL
from utils.config_loader import with_overrides,load_settings,build_checker_from_settings
from roi.roi_manager import ROIManager
from tracking.session_bytetrack import SessionByteTracker,YAML,IterableSimpleNamespace
from ultralytics import YOLO

def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def save(p,rows):
    with p.open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify():
    for path,h in read(E/'khoa.json')['files'].items():
        if sha(path)!=h:raise ValueError(path)
    assert SCORING_PROTOCOL=='object_alert_v4'
def score(vid,run,gt,first):
    s=compute_metrics_from_ground_truth({vid:run},gt)
    delays=[];dup=0
    items={i['object_id']:i for i in read(gt)['ground_truth_items'] if i['video_id']==vid}
    for row in s['item_evaluations']:
        tid=row['matched_track_id']
        if row['eval_result']=='TP':
            delays.append(first[str(tid)]-items[row['object_id']]['appearance_time_range_sec'][0])
        if row['row_type']=='unmatched_alert':
            tr=run['tracks'][tid]
            for it in items.values():
                if it['ground_truth_label']!='VIOLATION':continue
                a,b=it['appearance_time_range_sec']
                u=[compute_box_iou(it['approx_box_xyxy'],box) for j,box in zip(tr['observed_steps'],tr['boxes']) if a<=run['inference_times'][j]<=b]
                if u and statistics.median(u)>=0.5:
                    dup+=1;break
    d=dict(tp=s['true_positives'],fp=s['false_positives'],fn=s['false_negatives'],tn=s['true_negatives'],duplicates=dup)
    return d,delays,s['item_evaluations']

def controls(v,model):
    # Identical raw candidate stream to both arms. Without tracking each accepted box is a new alert.
    from camera.video_file import open_video
    roi=ROIManager(v['roi_path']);checker=build_checker_from_settings(load_settings())
    bt=SessionByteTracker(args=IterableSimpleNamespace(**YAML.load('configs/bytetrack_custom.yaml')))
    times=[];data={k:{} for k in ('det','foot','spatial','bt')}
    with open_video(v['video_path']) as video:
        while True:
            ok,f=video.read()
            if not ok:break
            if video.decoded%12!=1:continue
            j=len(times);times.append(video.timestamp)
            b=model.predict(f,conf=.08,iou=.5,imgsz=640,device='cpu',verbose=False)[0].boxes.cpu().numpy()
            ids={int(r[-1]):int(r[4]) for r in bt.update(b,f)}
            for pos,(bb,conf) in enumerate(zip(b.xyxy,b.conf)):
                if conf<.25:continue
                box=list(map(int,bb));g=checker.check_multi(box,roi.polygons)
                foot=any(checker.check(box,p)['is_base_inside'] for p in roi.polygons)
                for k,keep in [('det',True),('foot',foot),('spatial',g['is_violation']),('bt',g['is_violation'] and pos in ids)]:
                    if not keep:continue
                    tid=ids[pos] if k=='bt' else len(data[k])+1
                    t=data[k].setdefault(tid,dict(boxes=[],observed_steps=[],total_detections=0,final_status='CONFIRMED'))
                    t['boxes'].append(box); t['observed_steps'].append(j);t['total_detections']+=1
    assert len(times)==20
    for k,tracks in data.items():
        yield k,dict(tracks=tracks,inference_times=times),{str(t):times[r['observed_steps'][0]] for t,r in tracks.items()}

def main(out):
    verify();out.mkdir(parents=True)
    cv2.setNumThreads(1);torch.set_num_threads(1);torch.set_num_interop_threads(1)
    gt=Path('configs/ground_truth/v1.1/labels.json')
    cfg=with_overrides(load_settings(),**read(E/'khoa.json')['options'])
    variants={'full':{}, **{f'roi{n}':{'overlap':n/100} for n in [10,20,40,50]},
              **{f'sec{n}':{'confirm_seconds':n} for n in [1,2,4,5]},
              'fixed':{},'off':{'roi_recheck':False},'off_motion':{'require_stationary':False,'roi_recheck':False}}
    videos=read('configs/video_catalog.json')['videos'][:6]
    assert len(videos)==6 and {v['video_id'] for v in videos}=={a['video_id'] for a in read(gt)['ground_truth_items']}
    details=[]; rows=[];delay={};summaries=[]
    def add(key,vid,run,first):
        d,t,labels=score(vid,run,gt,first)
        rows.append(dict(mode=key,video=vid,**d,delays=json.dumps(t)))
        delay.setdefault(key,[]).extend(t)
        for r in labels:details.append(dict(mode=key,video=vid,id=r['object_id'],track=r['matched_track_id'],iou=r['match_score'],result=r['eval_result']))
    with zipfile.ZipFile(out/'traces.zip','x',zipfile.ZIP_DEFLATED) as z:
        for mode,changes in variants.items():
            c=with_overrides(cfg,**changes)
            if mode=='fixed':c['enhancements']['zero_retraining']['enable_multiscale_confirm']=False
            for v in videos:
                vid=v['video_id'];diag={}
                assert sha(v['video_path'])==v['sha256']
                with redirect_stdout(io.StringIO()):
                    r=evaluate_single_video(v['video_path'],v['roi_path'],model_path='models/best.onnx',cfg=c,crop_dir=None,diagnostics=diag)
                assert r['inference_count']==20 and r['frames_processed']==240 and not diag['roi_recheck_failed']
                assert r['configuration']['enable_multiscale_confirm']==(mode!='fixed')
                first={str(t):r['inference_times'][(idx-1)//12] for t,idx in diag['first_confirmed_frame'].items()}
                if mode=='full':
                    a=read(E/'nguon/goc'/('old_'+vid+'.json'))
                    assert a['diag']['alerts']==diag['alerts'] and a['result']['inference_times']==r['inference_times'],vid
                    for tid,tr in r['tracks'].items():
                        assert all(a['result']['tracks'][str(tid)][k]==tr[k] for k in ('boxes','observed_steps','final_status'))
                    assert len(r['tracks'])==len(a['result']['tracks'])
                z.writestr(f'{mode}/{vid}.json',json.dumps(dict(result=r,diag=diag)))
                add(mode,vid,r,first)
            print(mode,rows[-1]['video'],flush=True)
        detector=YOLO('models/best.onnx',task='detect')
        for v in videos:
            for mode,r,first in controls(v,detector):
                z.writestr(f'{mode}/{v["video_id"]}.json',json.dumps(r))
                add(mode,v['video_id'],r,first)
    for k,delaylist in delay.items():
        tp,fp,fn,tn,du=[sum(r[f] for r in rows if r['mode']==k) for f in ('tp','fp','fn','tn','duplicates')]
        summaries.append(dict(mode=k,tp=tp,fp=fp,fn=fn,tn=tn,alerts=tp+fp,duplicates=du,
                              precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn),
                              delay=statistics.median(delaylist) if delaylist else None))
    save(out/'dev.csv',summaries);save(out/'dev_video.csv',rows);save(out/'dev_gt.csv',details)
    verify()
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
