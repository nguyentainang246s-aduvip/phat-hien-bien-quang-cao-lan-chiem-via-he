"""Checks for the isolated v15 video protocol. No large assets needed."""
import sys
from pathlib import Path
import pytest

@pytest.fixture
def h(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"docs/reports/muc_26_6_43_48"))
    import holdout
    return holdout

def test_holdout_preset(h):
    cfg=h.settings()
    assert cfg['detector']['imgsz']==640
    assert cfg['enhancements']['roi_recheck']['enabled']
    assert not cfg['enhancements']['roi_crop']['enabled']
    assert cfg['enhancements']['zero_retraining']['confirm_imgsz']==960

def test_changed_bytes_block_run(h,tmp_path):
    p=tmp_path/'x'
    p.write_bytes(b'one')
    pins={str(p):h.sha(p)}
    h.verify(pins)
    p.write_bytes(b'two')
    with pytest.raises(ValueError):
        h.verify(pins)

def test_separate_empty_clips(h):
    assert h.tally([],{},[],[0.],True)==[0,0,0,0]
    with pytest.raises(ValueError):
        h.tally([],{},[],[0.],False)
    with pytest.raises(ValueError):
        h.tally([{}],{},[],[0.],True)
    assert h.tally([],{5:{'final_status':'CONFIRMED'}},[{'track_id':5}]*2,[0.],True)==[0,1,0,0]

def test_no_fake_precision(h):
    assert h.metrics(0,0,1,0)==[None,0,0]
    assert h.metrics(0,0,0,0)==[None,None,None]
    assert h.metrics(2,1,0,3)==[0.666667,1.,.8]

def test_hash_search_mirror(h):
    assert h.closest([(3,7),(8,1)],[(8,1),(0,0)])==[(0,1),(2,1)]

def test_v15_launcher_forbids_mixed_versions(h):
    import launch_v15 as launcher
    original = {k: 'old' for k in launcher.V4_DIGESTS}
    original["main.py"] = "unchanged"
    updated = {**original, **launcher.V4_DIGESTS}
    launcher.verify_version(original, original)
    launcher.verify_version(original, updated)
    for key in updated:
        with pytest.raises(SystemExit):
            launcher.verify_version(original, {**updated, key: 'old'})


def test_v15_launcher_never_mixes_player_and_recorder_revisions(h):
    import launch_v15 as launcher
    original = {key: 'old' for key in launcher.REVIEW_DIGESTS}
    current = {**original, **launcher.REVIEW_DIGESTS}
    launcher.verify_version(original, current)
    for key in ["src/evidence/recorder.py", "src/tracking/tracker.py", "main.py"]:
        with pytest.raises(SystemExit):
            launcher.verify_version(original, {**current, key: 'old'})

def test_defense_profile_rejects_mixed_and_missing_files(h):
    import launch_v15 as launcher
    original = {key: 'old' for key in launcher.CONFIDENCE_FIX_DIGESTS}
    current = {**original, **launcher.DEFENSE_DIGESTS}
    launcher.verify_version(original, current)
    for key in launcher.DEFENSE_DIGESTS:
        with pytest.raises(SystemExit):
            launcher.verify_version(original, {**current, key: 'broken'})
    current.pop("src/evaluation/gt14.py")
    with pytest.raises(SystemExit):
        launcher.verify_version(original, current)


def test_dashboard_profile_rejects_mixed_assets(h):
    import launch_v15 as launcher
    original = {key: 'old' for key in launcher.CONFIDENCE_FIX_DIGESTS}
    current = {**original, **launcher.DEFENSE_DIGESTS, **launcher.DASHBOARD29_DIGESTS}
    launcher.verify_version(original, current)
    for key in launcher.DASHBOARD29_DIGESTS:
        with pytest.raises(SystemExit):
            launcher.verify_version(original, {**current, key: 'broken'})
        with pytest.raises(SystemExit):
            launcher.verify_version(original, {k: v for k, v in current.items() if k != key})


@pytest.mark.parametrize('mode',['dashboard','monitor'])
def test_v15_profile_matches_evaluation(h,mode,monkeypatch):
    import main
    import launch_v15
    seen=[]
    def inspect(args):
        seen.append(main.settings_for_cli(args))
        return True
    monkeypatch.setattr(main,'run_'+mode+'_mode',inspect)
    main.main(launch_v15.arguments([mode] if mode=='dashboard' else [mode,'video.mp4','roi.json']))
    cfg,=seen
    ref=h.settings()
    assert cfg['requested_model'].replace('\\','/').endswith('models/best.onnx')
    assert cfg['performance']['frame_skip']==ref['performance']['frame_skip']==11
    for k in ['enhancements','spatial','temporal','detector']:
        assert cfg[k]==ref[k]
