"""Sensitivity only. Turn off multiscale in the in-memory configuration."""
from paired import WORK,inputs,read,save,sha,check,cv2,ev,clip,patch,redirect_stdout
import gc
def main():
    meta=inputs()
    check(meta==read(WORK/'inputs.json'),'inputs')
    cv2.setNumThreads(1)
    original=ev.load_settings
    def fixed():
        cfg=original()
        cfg['enhancements']['zero_retraining']['enable_multiscale_confirm']=False
        return cfg
    files={}
    for i,(v,case) in enumerate(meta['cases'].items()):
        if case['role']!='gt':continue
        for mode in ('full','crop'):
            keys=list(meta['models'])
            if (i+(mode=='crop'))%2:keys.reverse()
            for k in keys:
                tag=f'fixed640/{mode}/{k}/{v}'
                path=WORK/(tag+'.json')
                with patch.object(ev,'load_settings',fixed), (WORK/'fixed.log').open('a',encoding='utf8') as log,redirect_stdout(log):
                    x=fixed_clip(case,meta['models'][k]['path'],mode=='crop',2)
                check(x['ort_calls']==len(x['trace'])==80 and all(t['size']==640 for t in x['trace']),tag)
                save(path,dict(tag=tag,**x))
                files[tag]=sha(path)
                print(tag,len(x['diag']['alerts']),flush=True)
                gc.collect()
    check(inputs()==meta and len(files)==24,'inputs')
    save(WORK/'fixed.json',dict(driver=sha(__file__),files=files))

from paired import ort,TemporalVerifier,Observations,track_data
def fixed_clip(case,model,crop,skip):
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
    check(not diag["multiscale_active_at_end"] and len(trace)==diag["inference_count"]==len(range(0,case["frames"],skip+1)),diag)
    check(set(diag["tracker_imgsz_counts"])<={"640","960"} and diag["roi_crop_count"] in (0,len(trace)),diag)
    check(all(t["size"] in (640,960) for t in trace),"imgsz")
    return dict(result=result,diag=diag,trace=trace,ort_calls=len(actual))


if __name__=='__main__':main()
