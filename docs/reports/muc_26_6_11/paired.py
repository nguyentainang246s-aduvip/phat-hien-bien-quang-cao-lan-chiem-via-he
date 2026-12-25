"""Paired runs at the native laptop skip and 26.3 skip. No production DB or model writes."""
from pathlib import Path
import hashlib, json, sys, gc, os
from contextlib import redirect_stdout
from unittest.mock import patch
from importlib.metadata import version
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
WORK=ROOT/'artifacts/runs/report_26_6_11'
PREV=D.parent/'muc_26_6_5'
sys.path.insert(0,str(PREV))
from capture import read,save,sha,check,cv2,ort,ev,TemporalVerifier,Observations,track_data

def inputs():
    old=read(PREV/'results.json')['meta']
    files=old['inputs'].copy()
    files['src/tracking/tracker.py']=read(D.parent/'muc_26_6_7/revision.json')['updated']
    for f,h in files.items():
        check(sha(f)==h,f)
    for k,c in old['cases'].items():
        check(sha(c['video'])==c['sha'] and sha(c['roi'])==c['roi_sha'] and c['fps']==24,k)
    models={'demo':dict(path='models/best.onnx',sha=files['models/best.onnx']),'B_26n':old['models']['B_26n']}
    for m in models.values():check(sha(m['path'])==m['sha'],m)
    check(all(version(k)==v for k,v in old['versions'].items()),'environment')
    check(ev.load_settings()['performance']['frame_skip']==2,'laptop')
    return dict(inputs=files,cases=old['cases'],models=models,versions=old['versions'],driver=sha(__file__),
                settings_sha=sha('configs/settings.yaml'),base_pt=sha('models/best.pt'))

# Adapted from 26.6.5/capture.py with timestamps indexed by the actual sampling stride.
def clip(case,model,crop,skip):
    cfg=ev.load_settings()
    cfg["performance"]["frame_skip"]=skip
    cfg["enhancements"]["roi_crop"]["enabled"]=crop
    cfg["requested_model"]=model
    diag,trace,actual={},[],[]
    build=ev.build_tracker_from_settings
    process=TemporalVerifier.process_frame
    original_run=ort.InferenceSession.run
    def record_run(session,outputs,feed,*a,**kw):
        x=next(iter(feed.values()))
        check(session.get_providers()==["CPUExecutionProvider"],session.get_providers())
        actual.append(list(x.shape))
        return original_run(session,outputs,feed,*a,**kw)
    def observe(*a,**kw):
        nonlocal tracker,watch
        tracker=build(*a,**kw)
        watch=Observations(tracker.model)
        watch.shape=(case["height"],case["width"])
        return tracker
    def report(verifier,*a,**kw):
        objects=process(verifier,*a,**kw)
        check(watch.raw is not None and watch.byte is not None,"missing observations")
        shape=actual[-1]
        check(max(shape[-2:])==tracker.last_infer_imgsz,shape)
        trace.append(dict(f=1+(skip+1)*len(trace),t=len(trace)*(skip+1)/case["fps"],size=tracker.last_infer_imgsz,
            shape=shape,clahe=tracker.last_lowlight_applied,crop=tracker.last_roi_crop,
            raw=watch.raw,byte=watch.byte,tracks=[track_data(x) for x in objects]))
        watch.raw=watch.byte=None
        return objects
    tracker=watch=None
    with patch.object(ev,"build_tracker_from_settings",observe),patch.object(TemporalVerifier,"process_frame",report), \
         patch.object(ort.InferenceSession,"run",record_run):
        result=ev.evaluate_single_video(case["video"],case["roi"],cfg=cfg,model_path=model,
                                        crop_dir=None,diagnostics=diag)
    c=result["configuration"]
    expected=dict(model=model,frame_skip=skip,device="cpu",imgsz=640,confirm_imgsz=960,activation_conf=.22,
                  retention_conf=.08,overlap_threshold=.30,ground_contact_rule=True,confirm_seconds=3.,
                  min_observation_ratio=.75,cooldown_seconds=60.,roi_crop_enabled=crop,roi_crop_padding_ratio=.08)
    check(all(c[k]==v for k,v in expected.items()),c)
    check(result["total_frames"]==case["frames"] and result["roi_sha256"]==case["roi_sha"],case)
    check(diag["multiscale_active_at_end"] and len(trace)==diag["inference_count"]==len(range(0,case["frames"],skip+1)),diag)
    check(set(diag["tracker_imgsz_counts"])<={"640","960"} and diag["roi_crop_count"] in (0,len(trace)),diag)
    check(all(t["size"] in (640,960) for t in trace),"imgsz")
    return dict(result=result,diag=diag,trace=trace,ort_calls=len(actual))


def main():
    cv2.setNumThreads(1)
    meta=inputs()
    key=hashlib.sha256(json.dumps(meta,sort_keys=True).encode()).hexdigest()
    WORK.mkdir(parents=True,exist_ok=True)
    save(WORK/'inputs.json',meta)
    hashes={}
    for skip in (2,11):
        for i,(name,case) in enumerate(meta['cases'].items()):
            for mode in ('full','crop'):
                order=list(meta['models'])
                if (i+(mode=='crop'))%2:order.reverse()
                for run in order:
                    tag=f'skip{skip}/{mode}/{run}/{name}'
                    path=WORK/(tag+'.json')
                    if not path.exists() or read(path).get('key')!=key:
                        with (WORK/'engine.log').open('a',encoding='utf8') as log,redirect_stdout(log):
                            x=clip(case,meta['models'][run]['path'],mode=='crop',skip)
                        check(x['ort_calls']==len(x['trace']) and x['diag']['roi_crop_count']==(len(x['trace']) if mode=='crop' else 0),tag)
                        save(path,dict(key=key,tag=tag,**x))
                        print(tag,x['diag']['tracker_imgsz_counts'],len(x['diag']['alerts']),flush=True)
                        gc.collect()
                    hashes[tag]=sha(path)
    check(inputs()==meta and len(hashes)==104,'input drift')
    save(WORK/'index.json',dict(key=key,files=hashes))
    print("OK",len(hashes))

if __name__=='__main__':main()
