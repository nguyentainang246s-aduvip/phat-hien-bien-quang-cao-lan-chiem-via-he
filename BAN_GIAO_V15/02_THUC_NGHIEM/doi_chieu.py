"""So sánh duy nhất YOLO11n và YOLO26n trên sáu clip phát triển. Tệp mới."""
import sys
from pathlib import Path
other,out=[Path(v).resolve() for v in sys.argv[1:3]]
from video import E,C,read,sha,save,verify,score,cv2,torch,with_overrides,load_settings,evaluate_single_video,zipfile,json
verify()
ref=read(E/'khoa.json')
cfg=with_overrides(load_settings(),**ref['options'])
cv2.setNumThreads(1);torch.set_num_threads(1);torch.set_num_interop_threads(1)
gt=Path('configs/ground_truth/v1.1/labels.json')
assert sha(other)=='d55bd56a980d170752ee5a47f011dcf22d858dc4e11559c032b9b1fdfc954dea'
out.mkdir(exist_ok=False,parents=True)
rows=[]
with zipfile.ZipFile(out/'doi_chieu.zip','x',zipfile.ZIP_DEFLATED) as z:
    for v in read('configs/video_catalog.json')['videos'][:6]:
        vid=v['video_id']
        assert sha(v['video_path'])==v['sha256']
        reference=read(E/'nguon/goc'/('old_'+vid+'.json'))['result']
        for name,model in [('11n',Path('models/best.onnx')),('26n',other)]:
            diag={}
            r=evaluate_single_video(v['video_path'],v['roi_path'],model_path=str(model),cfg=cfg,crop_dir=None,diagnostics=diag)
            assert r['inference_count']==20 and not diag['roi_recheck_failed']
            opt=r['configuration']
            assert opt['roi_recheck_enabled'] and not opt['roi_crop_enabled'] and opt['enable_multiscale_confirm']
            if name=='11n':
                assert r['confirmed_count']==reference['confirmed_count']
                conf=opt
            else:assert {k:u for k,u in conf.items() if k!='model'}=={k:u for k,u in opt.items() if k!='model'}
            first={str(t):r['inference_times'][(j-1)//12] for t,j in diag['first_confirmed_frame'].items()}
            res,t,labs=score(vid,r,gt,first)
            opt['model']=model.name
            rows.append(dict(model=name,sha256=sha(model),video=vid,**res,emitted=len(diag['alerts'])))
            z.writestr(f'{name}/{vid}.json',json.dumps(dict(result=r,diag=diag,rows=labs)))
save(out/'doi_chieu.csv',rows)
verify()