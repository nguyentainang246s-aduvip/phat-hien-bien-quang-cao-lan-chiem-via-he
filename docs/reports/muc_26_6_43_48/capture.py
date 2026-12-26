"""Execute the preselected profile on previous or sealed scenes."""
from holdout import *
from contextlib import redirect_stdout
import cv2
import torch
import ultralytics
import onnxruntime as ort
from evaluation.evaluate_videos import evaluate_single_video

def run(key,src,roi,n,output):
    diag={}
    with (output/(key+'.txt')).open('x',encoding='utf8') as log,redirect_stdout(log):
        r=evaluate_single_video(src,roi,model_path=read(B/'preset.json')['weights'],cfg=settings(),
                                crop_dir=None,diagnostics=diag)
    check(r and r['frames_processed']==r['total_frames']==n and r['inference_count']==(n+11)//12,key)
    c=r['configuration']
    check(c['imgsz']==640 and c['roi_recheck_enabled'] and not c['roi_crop_enabled']
          and c['frame_skip']==11 and c['confirm_imgsz']==960 and c['confirm_seconds']==3
          and not diag['roi_recheck_failed'] and r['roi_sha256']==sha(Path(roi)),key)
    check(r['video_timing']['frame_count_verified'] and not r['video_timing']['fps_estimated']
          and abs(r['duration_sec']-n/24)<1e-5,key)
    alert_check(r['tracks'],diag['alerts'])
    write(output/(key+'.json'),dict(result=r,diag=diag))
    return dict(scene=key,frames=n,inferences=r['inference_count'],rechecks=diag['roi_recheck_calls'],
                alerts=len(diag['alerts']),wall_sec=round(diag['wall_sec'],4))

def main(group):
    check(group in ('old','new') and Path.cwd()==ROOT,group)
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    pins=read(B/'lock43.json')
    if group=='new':
        verify(read(B/'lock46.json'))
        cases=read(B/'inventory.json')
        check(len(cases)==6,'incomplete group')
    else:
        cases=read(B.parent/'muc_26_6_37/inputs.json')['cases']
        check(len(cases)==13,'incomplete regression')
    verify(pins)
    output=W/group
    output.mkdir(parents=True)
    write(output/'versions.json',dict(ort=ort.__version__,ultralytics=ultralytics.__version__,
                                      torch=torch.__version__,opencv=cv2.__version__,python=sys.version))
    data=[]
    for key,c in cases.items():
        if group=='old':
            verify({c['video']:c['sha'],c['roi']:c['roi_sha']})
            row=run(key,c['video'],c['roi'],c['frames'],output)
            name='installed/2/'+key+'.json'
            ref=ROOT/'artifacts/runs/sweep_26_6_40'/name
            check(sha(ref)==read(B.parent/'muc_26_6_40/installed.json')['files'][name],key)
            row['same_alerts']=read(ref)['diag']['alerts']==read(output/(key+'.json'))['diag']['alerts']
        else:
            row=run(key,c['path'],(B/'roi'/(key+'.json')).relative_to(ROOT).as_posix(),c['total_frames'],output)
        data.append(row)
        print(key,'OK',flush=True)
    verify(pins)
    if group=='new':
        verify(read(B/'lock46.json'))
    save(output/'runs.csv',data)
    write(output/'hashes.json',pin(output.glob('*.json')))

if __name__=='__main__':
    main(sys.argv[1])
