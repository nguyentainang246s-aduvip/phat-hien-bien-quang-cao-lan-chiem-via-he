"""Chạy các đối chứng cho Bảng 4. Chỉ ghi vào một thư mục mới, không đổi mã vận hành."""
from contextlib import contextmanager, redirect_stdout
from copy import deepcopy
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch
import argparse
import io
import json
import platform
import sys
import zipfile

if not __debug__:
    raise SystemExit('Không chạy với -O')
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path,help='Thư mục đầu ra chưa tồn tại')
parser.add_argument('--media',type=Path,help='Thư mục chứa 11 MP4 bổ sung')
parser.add_argument('--experiment',type=Path,default=Path(__file__).resolve().parent)
args=parser.parse_args()
out=args.output.resolve()
exp=args.experiment.resolve()
media=args.media.resolve() if args.media else exp.parent.parent/'ground truth'
sys.path.insert(0,str(exp))
from video import (C, E, read, sha, verify, torch, cv2, load_settings,
                   with_overrides, evaluate_single_video, SCORING_PROTOCOL)
from tracking.verifier import TemporalVerifier
from tracking.motion_filter import MotionFilter

assert E==exp
A=E/'du_lieu/gt14'
gt=E/'nguon/GT_V15_14.json'
sources=read(gt)['video_sources']
lock=read(E/'khoa.json')
origin=read(A/'run.json')
# Mỗi hàng chỉ đổi một điều kiện so với parent. Kiểm tra điểm thấp gọi ROI nên
# cặp no_roi/no_roi_conf tách ảnh hưởng của ngưỡng 0,40 khi ROI đã tắt.
variants={
    'full':('','',None),
    'no_time':('full','probe.seconds',False),
    'no_density':('full','probe.density',False),
    'no_motion':('full','probe.motion',False),
    'no_roi':('full','enhancements.roi_recheck.enabled',False),
    'no_roi_conf':('no_roi','temporal.min_avg_confidence',0.0),
    'no_cooldown':('full','temporal.cooldown_seconds',0.0),
    'no_ema':('full','enhancements.zero_retraining.enable_box_smoothing',False),
    'fixed640':('full','enhancements.zero_retraining.enable_multiscale_confirm',False),
    'no_clahe':('full','enhancements.zero_retraining.enable_lowlight_clahe',False),
    'no_stitch':('full','enhancements.hysteresis_tracking.enable_stitching',False),
    'no_coast':('full','enhancements.hysteresis_tracking.enable_coasting',False),
    'no_adaptive':('full','enhancements.spatial_adaptive.enabled',False),
    'no_retention':('full','enhancements.hysteresis_tracking.retention_conf',0.22),
    'no_foot':('full','spatial.ground_contact_rule',False),
    'no_area':('full','spatial.overlap_threshold',0.0),
}
fixed_ids={'full','no_time','no_density','no_motion','no_roi','no_roi_conf','no_cooldown'}
def inputs(vid,meta):
    path=media/Path(meta['path']).name if vid.startswith('H') else C/meta['path']
    roi=E/'nguon/gt/roi'/f'{vid}.json' if vid.startswith('H') else C/meta['roi_path']
    return path,roi
def check_inputs():
    verify()
    assert SCORING_PROTOCOL==origin['protocol']=='object_alert_v4'
    assert origin['options']==lock['options']
    assert origin['source_ids']==list(sources) and len(sources)==14
    for field,p in [('ground_truth',gt),('model',C/'models/best.onnx'),('helper',E/'video.py'),
                    ('scorer',C/'src/evaluation/scoring.py'),('traces',A/'traces.zip')]:
        assert sha(p)==origin[field+'_sha256'],field
    for vid,meta in sources.items():
        video,roi=inputs(vid,meta)
        assert sha(video)==meta['sha256'] and sha(roi)==meta['roi_sha256'],vid
def config_for(mode,base):
    parent,key,val=variants[mode]
    cfg=config_for(parent,base) if parent else deepcopy(base)
    if key and not key.startswith('probe.'):
        section=cfg
        parts=key.split('.')
        for p in parts[:-1]:
            section=section[p]
        assert section[parts[-1]]!=val
        section[parts[-1]]=val
    return with_overrides(cfg)
@contextmanager
def probe(mode,stats):
    """Sửa hành vi của đúng một điều kiện trong tiến trình đo, hoàn nguyên sau từng lượt."""
    thresh=TemporalVerifier._confirm_threshold_reached
    motion=MotionFilter.update
    def gate(self,record):
        assert self.confirm_seconds==3 and self.observation_window==7 and self.min_observation_ratio==.75
        stats['checks']+=1
        if mode=='no_time':
            # Chỉ cho qua phép so với 3 s, không đổi cửa sổ mật độ hay thời gian đứng yên.
            value=thresh(self,dict(record,observed_seconds=self.confirm_seconds))
        else:
            # Giữ điều kiện 3 s, chỉ bỏ tỷ lệ mẫu hợp lệ.
            with patch.object(self,'min_observation_ratio',0.0):
                value=thresh(self,record)
        stats['changed']+=int(value!=thresh(self,record))
        return value
    def skip_motion(self,*args,**kwargs):
        # Vẫn cập nhật lịch sử, vô hiệu hóa hai quyết định của MotionFilter.
        # Tuyệt đối không đổi require_stationary vì như vậy sẽ tắt cả xác minh ROI.
        actual=motion(self,*args,**kwargs)
        stats['checks']+=1
        stats['changed']+=int(actual['is_moving'] or not actual['is_stationary'])
        return dict(actual,is_moving=False,is_stationary=True)
    if mode in ('no_time','no_density'):
        with patch.object(TemporalVerifier,'_confirm_threshold_reached',gate):
            yield
    elif mode=='no_motion':
        with patch.object(MotionFilter,'update',skip_motion):
            yield
    else:
        yield
    assert TemporalVerifier._confirm_threshold_reached is thresh and MotionFilter.update is motion
def same_input(r,b):
    if r['inference_times']!=b['inference_times'] or set(r['tracks'])!=set(b['tracks']):
        return False
    return all(t[k]==b['tracks'][tid][k] for tid,t in r['tracks'].items() for k in
               ('observed_steps','boxes','conf_list','overlap_list','is_spatial_viol_count'))
def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')
def main():
    check_inputs()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cfg=with_overrides(load_settings(),**lock['options'])
    assert cfg['enhancements']['hysteresis_tracking']['activation_conf']==.22
    configs={k:config_for(k,cfg) for k in variants}
    out.mkdir(exist_ok=False,parents=True)
    record=dict(started=now(),device='cpu',protocol=SCORING_PROTOCOL,python=platform.python_version(),
        versions={p:version(p) for p in ('torch','ultralytics','onnxruntime','numpy','scipy','shapely')},
        variants=variants,options=lock['options'],source_ids=list(sources),
        runner_sha256=sha(Path(__file__).resolve()),origin_sha256=sha(A/'run.json'),
        **{k:origin[k] for k in ('model_sha256','ground_truth_sha256','scorer_sha256','helper_sha256')})
    with zipfile.ZipFile(A/'traces.zip') as old, zipfile.ZipFile(out/'traces.zip','x',zipfile.ZIP_DEFLATED) as dest:
        for mode,opt in configs.items():
            print(now(),mode,flush=True)
            for vid,meta in sources.items():
                path,roi=inputs(vid,meta)
                d={}
                stats={'checks':0,'changed':0}
                with probe(mode,stats),redirect_stdout(io.StringIO()):
                    result=evaluate_single_video(str(path),str(roi),model_path='models/best.onnx',
                        cfg=deepcopy(opt),crop_dir=None,diagnostics=d)
                result['tracks']={str(k):v for k,v in result['tracks'].items()}
                result.update(video_path=meta['path'],roi_config_path=meta['roi_path'])
                c=result['configuration']
                assert c['frame_skip']==11 and c['imgsz']==640 and c['require_stationary']
                assert c['roi_recheck_enabled']==(mode not in ('no_roi','no_roi_conf'))
                assert result['total_frames']==result['frames_processed']==240 and result['inference_count']==20
                assert result['duration_sec']==10 and result['video_timing']['frame_count_verified']
                assert result['roi_sha256']==meta['roi_sha256'] and not d['roi_recheck_failed']
                assert result['observation_protocol']=='observed_only_v1'
                orig=json.loads(old.read('full/'+vid+'.json'))
                matched=same_input(result,orig['result'])
                if mode in fixed_ids:
                    assert matched,(mode,vid)
                if mode in ('full','fixed640','no_roi'):
                    key={'full':'full','fixed640':'fixed','no_roi':'off'}[mode]
                    before=json.loads(old.read(f'{key}/{vid}.json'))
                    assert before['result']['tracks']==json.loads(json.dumps(result['tracks'])),(mode,vid)
                    assert before['diag']['alerts']==json.loads(json.dumps(d['alerts'])),(mode,vid)
                dest.writestr(f'{mode}/{vid}.json',json.dumps(dict(result=result,diag=d,
                    gate=stats,same_input=matched),ensure_ascii=False))
            print(now(),mode,len(dest.namelist()),flush=True)
        assert len(dest.namelist())==len(sources)*len(variants)
    check_inputs()
    record.update(finished=now(),video_runs=len(sources)*len(variants),traces_sha256=sha(out/'traces.zip'))
    (out/'run.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(now(),'OK',record['video_runs'],flush=True)
if __name__=='__main__':
    main()
