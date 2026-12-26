"""Two steps: prepare a review record, then measure verified empty scenes. Local files only."""
import argparse
from audit42 import ROOT, Path, json, read, sha, check
from protocol42 import from_run


def write_new(path, data):
    with path.open('x',encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)


def source(video, roi):
    import cv2
    from roi.roi_manager import ROIManager
    check(video.is_file() and roi.is_file(),'video or ROI missing')
    cap=cv2.VideoCapture(str(video))
    try:
        check(cap.isOpened(),'unreadable video')
        w,h,n=(int(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,
                                          cv2.CAP_PROP_FRAME_COUNT))
        fps=cap.get(cv2.CAP_PROP_FPS)
    finally:
        cap.release()
    zone=ROIManager(str(roi))
    check(zone.polygons and zone.has_resolution and zone.validate_resolution(w,h),'ROI mismatch')
    check(n>0 and fps>0,'unknown video length')
    return dict(video_id=video.stem,sha256=sha(video),roi_sha256=sha(roi),total_frames=n,duration_sec=n/fps)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','score'])
    p.add_argument('video',type=Path)
    p.add_argument('roi',type=Path)
    p.add_argument('review',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--skip',type=int,default=11)
    p.add_argument('--recheck',action='store_true')
    args=p.parse_args()
    check(Path.cwd()==ROOT,'run at project root')
    fields=source(args.video,args.roi)
    if args.action=='prepare':
        write_new(args.review,dict(**fields,reviewed_empty=False,reviewer='',ground_truth_items=[]))
        print('Pending human review. Confirm the entire clip and ROI before scoring.')
        return
    meta=read(args.review)
    check(all(meta.get(k)==v for k,v in fields.items()),'video or ROI differs from review')
    check(meta.get('reviewed_empty') is True and meta.get('ground_truth_items')==[]
          and isinstance(meta.get('reviewer'),str) and meta['reviewer'].strip(),'review required')
    check(args.out and not args.out.exists() and args.skip>=0,'new --out and nonnegative --skip required')
    from evaluation.evaluate_videos import evaluate_single_video
    from utils.config_loader import load_settings,with_overrides,resolve_model_path
    cfg=with_overrides(load_settings(),skip_frames=args.skip,roi_crop=False,roi_recheck=args.recheck)
    model=Path(resolve_model_path(cfg,None))
    check(model.is_file(),'model missing')
    pins={path:sha(path) for path in (args.review,model,Path('configs/settings.yaml'),Path('configs/bytetrack_custom.yaml'))}
    diag={}
    result=evaluate_single_video(str(args.video),str(args.roi),cfg=cfg,crop_dir=None,diagnostics=diag)
    check(result and result['configuration']['roi_recheck_enabled']==args.recheck,'failed inference')
    check(source(args.video,args.roi)==fields and all(sha(k)==v for k,v in pins.items()),'source changed')
    score=from_run(meta,result,diag,fields['sha256'])
    write_new(args.out,dict(metrics=score,review=meta,configuration=result['configuration'],
                             inference_count=result['inference_count'],events=diag['alerts'],
                             inputs={k.name:v for k,v in pins.items()}))
    print(score)


if __name__=='__main__':
    main()
