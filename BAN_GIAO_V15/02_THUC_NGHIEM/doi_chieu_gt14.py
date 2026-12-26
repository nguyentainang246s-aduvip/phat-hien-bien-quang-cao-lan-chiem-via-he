"""Đối chứng bổ sung trong báo cáo. Giữ mô hình YOLO11n của hệ thống."""
import argparse
from contextlib import redirect_stdout
from pathlib import Path
import io, json, zipfile
if not __debug__:
    raise SystemExit('Không dùng -O')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('model', type=Path, help='Trọng số ONNX YOLO26n đối chứng')
parser.add_argument('output', type=Path, help='Thư mục mới')
parser.add_argument('--media', type=Path, help='Thư mục 11 tệp MP4 bổ sung')
args=parser.parse_args()
model, out = args.model.resolve(), args.output.resolve()
media = args.media.resolve() if args.media else Path(__file__).resolve().parents[2]/'ground truth'
from video import (verify, E, C, sha, save, read, cv2, torch, evaluate_single_video,
                   with_overrides, load_settings, compute_metrics_from_ground_truth)
verify()
assert sha(model)=='d55bd56a980d170752ee5a47f011dcf22d858dc4e11559c032b9b1fdfc954dea'
gt=E/'nguon/GT_V15_14.json'
assert sha(gt)=='918f9d9a2b9c114b9b96d3557577b687b9f0e819e6940b7fe05126e09730482a'
cfg=with_overrides(load_settings(),**read(E/'khoa.json')['options'])
cv2.setNumThreads(1)
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
out.mkdir(exist_ok=False,parents=True)
rows=[]
with zipfile.ZipFile(out/'control26.zip','x',zipfile.ZIP_DEFLATED) as z:
    for idx,(vid,s) in enumerate(read(gt)['video_sources'].items(),1):
        path=media/Path(s['path']).name if vid.startswith('H') else C/s['path']
        roi=E/'nguon/gt/roi'/f'{vid}.json' if vid.startswith('H') else C/s['roi_path']
        assert sha(path)==s['sha256'] and sha(roi)==s['roi_sha256']
        diag={}
        with redirect_stdout(io.StringIO()):
            r=evaluate_single_video(str(path),str(roi),model_path=str(model),cfg=cfg,crop_dir=None,diagnostics=diag)
        assert r['inference_count']==20 and r['frames_processed']==240 and not diag['roi_recheck_failed']
        opt=r['configuration']
        assert opt['roi_recheck_enabled'] and not opt['roi_crop_enabled'] and opt['enable_multiscale_confirm']
        opt['model']=model.name
        r.update(video_path=s['path'],roi_config_path=s['roi_path'])
        m=compute_metrics_from_ground_truth({vid:r},gt)
        rows.append(dict(scene=f'H{idx:02d}',video=vid,model='YOLO26n',sha256=sha(model),tp=m['true_positives'],
                         fp=m['false_positives'],fn=m['false_negatives'],tn=m['true_negatives']))
        z.writestr(vid+'.json',json.dumps(dict(result=r,diag=diag,rows=m['item_evaluations'])))
        print(vid,r['confirmed_count'],flush=True)
save(out/'control26.csv',rows)
verify()
print('OK',len(rows),[sum(x[k] for x in rows) for k in ('tp','fp','fn','tn')])
