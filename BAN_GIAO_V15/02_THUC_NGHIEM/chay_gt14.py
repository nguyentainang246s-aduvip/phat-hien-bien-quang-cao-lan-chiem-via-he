"""Chạy mới các bài đo video của bảng 4–11 và 14. Dùng CPU, không đọc lại dự đoán cũ."""
from pathlib import Path
from datetime import datetime
import sys, os, zipfile, json, argparse, io, contextlib, platform
from importlib.metadata import version

if not __debug__:
    raise SystemExit("Không dùng -O khi đo")
here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path, help="Thư mục mới")
parser.add_argument("--experiment", type=Path, default=here)
parser.add_argument("--media", type=Path, help="Thư mục chứa 11 MP4 bổ sung")
args = parser.parse_args()
out = args.output.resolve()
exp = args.experiment.resolve()
media = args.media.resolve() if args.media else exp.parent.parent / 'ground truth'
sys.path.insert(0, str(exp))
from video import (verify, sha, read, C, controls, torch, cv2, YOLO, load_settings,
                   with_overrides, evaluate_single_video, SCORING_PROTOCOL)
gt = exp / 'nguon/GT_V15_14.json'
spec = read(gt)
videos = spec['video_sources']
assert sha(gt) == '918f9d9a2b9c114b9b96d3557577b687b9f0e819e6940b7fe05126e09730482a'
assert len(videos) == len({v['sha256'] for v in videos.values()}) == 14
lock = read(exp/'khoa.json')
verify()
assert lock['video_score'] == SCORING_PROTOCOL == 'object_alert_v4'
assert sha('models/best.onnx') == read(exp/'nguon/training.json')['onnx_sha256']
assert lock['options'] == dict(skip_frames=11, imgsz=640, roi_recheck=True, roi_crop=False)
variants = {
    'full': {},
    **{f'roi{n}': {'overlap': n / 100} for n in [10,20,40,50]},
    **{f'sec{n}': {'confirm_seconds': n} for n in [1,2,4,5]},
    'fixed': {}, 'off': {'roi_recheck': False},
    'off_motion': {'require_stationary': False, 'roi_recheck': False}
}
def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')
def paths(vid):
    s = videos[vid]
    if vid.startswith('H'):
        return media/Path(s['path']).name, exp/'nguon/gt/roi'/f'{vid}.json'
    return C/s['path'], C/s['roi_path']
def check_inputs():
    for vid,s in videos.items():
        path, roi = paths(vid)
        assert sha(path) == s['sha256'] and sha(roi) == s['roi_sha256'], vid
        assert s['total_frames'] == 240 and s['fps'] == 24 and s['duration_sec'] == 10
def check_result(vid, mode, result, diag, changes):
    cfg = result['configuration']
    assert cfg['imgsz'] == 640 and cfg['frame_skip'] == 11 and not cfg['roi_crop_enabled']
    assert cfg['require_stationary'] == changes.get('require_stationary', True)
    assert cfg['enable_multiscale_confirm'] == (mode != 'fixed')
    assert cfg['roi_recheck_enabled'] == changes.get('roi_recheck', True)
    assert cfg['overlap_threshold'] == changes.get('overlap', .30)
    assert cfg['confirm_seconds'] == changes.get('confirm_seconds', 3)
    assert result['roi_sha256'] == videos[vid]['roi_sha256'] and not diag['roi_recheck_failed']
    assert result['inference_count'] == len(result['inference_times']) == 20
    assert result['frames_processed'] == result['total_frames'] == 240
    assert result['duration_sec'] == 10 and result['observation_protocol'] == 'observed_only_v1'
    assert result['video_timing']['frame_count_verified'] and not result['sync_playback']
    assert result['video_timing']['source_fps'] == 24
    assert sum(diag['tracker_imgsz_counts'].values()) == 20

def main():
    check_inputs()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cfg = with_overrides(load_settings(), **lock['options'])
    out.mkdir(parents=True, exist_ok=False)
    record = dict(started=now(), device='cpu', python=platform.python_version(),
        versions={p: version(p) for p in ['torch','ultralytics','onnxruntime','numpy','scipy','shapely']},
        ground_truth_sha256=sha(gt), model_sha256=sha('models/best.onnx'), scorer_sha256=sha(C/'src/evaluation/scoring.py'),
        runner_sha256=sha(Path(__file__)), helper_sha256=sha(exp/'video.py'),
        options=lock['options'], source_ids=list(videos), protocol=SCORING_PROTOCOL,
        variants=variants, fixed_disables_multiscale=True,
        shared_controls=['det','foot','spatial','bt'], inference_replayed=False)
    print(now(), 'Verified 14 sources, 14 ROI, model, labels and code.',flush=True)
    with zipfile.ZipFile(out/'traces.zip','x',zipfile.ZIP_DEFLATED) as z:
        for mode,changes in variants.items():
            c = with_overrides(cfg,**changes)
            if mode == 'fixed':
                c['enhancements']['zero_retraining']['enable_multiscale_confirm'] = False
            for vid,s in videos.items():
                path,roi = paths(vid)
                diag = {}
                with contextlib.redirect_stdout(io.StringIO()):
                    result = evaluate_single_video(str(path), str(roi), model_path='models/best.onnx',
                                                   cfg=c, crop_dir=None, diagnostics=diag)
                check_result(vid, mode, result, diag, changes)
                result.update(video_path=s['path'], roi_config_path=s['roi_path'])
                z.writestr(f'{mode}/{vid}.json', json.dumps(dict(result=result, diag=diag)))
                print(now(),mode,vid,result['confirmed_count'],flush=True)
        detector = YOLO('models/best.onnx',task='detect')
        for vid,s in videos.items():
            path,roi = paths(vid)
            v = dict(video_path=str(path),roi_path=str(roi))
            for mode,r,first in controls(v,detector):
                assert len(r['inference_times']) == 20
                z.writestr(f'{mode}/{vid}.json', json.dumps(r))
            print(now(),'controls',vid,flush=True)
        assert len(z.namelist()) == 224
    verify()
    check_inputs()
    record.update(finished=now(), traces_sha256=sha(out/'traces.zip'), pipeline_video_runs=168,
                  shared_detector_video_runs=14, video_mode_pairs=224)
    (out/'run.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(now(),'OK. Run tong_hop_gt14.py on this directory.',flush=True)
if __name__ == '__main__':
    main()
