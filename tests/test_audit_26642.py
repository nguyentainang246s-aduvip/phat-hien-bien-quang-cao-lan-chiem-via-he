"""Offline scoring protocol. No camera, model, or frozen dataset needed."""
import pytest
from docs.reports.muc_26_6_42 import protocol42 as audit


def item(oid='x', left=0, kind='VIOLATION'):
    return dict(object_id=oid, video_id='clip', approx_box_xyxy=[left,0,left+20,20],
                ground_truth_label=kind, appearance_time_range_sec=[0,3])


def track(box, state='CONFIRMED'):
    return dict(boxes=[box]*3, observed_steps=[0,1,2], final_status=state)


def run(items, tracks, gate=None):
    return audit.replay(items, tracks, [0.5,1.5,2.5], gate)


def test_center_bypass_cannot_pass_strict_iou():
    tiny=track([9,9,11,11])
    assert run([item()],{7:tiny})['counts']==(1,0,0,0)
    assert run([item()],{7:tiny},.05)['counts']==(0,1,1,0)


def test_no_rounding_before_gate_and_inclusive_threshold():
    assert run([item()],{7:track([0,0,10,20])},.5)['counts']==(1,0,0,0)
    assert run([item()],{7:track([0,0,9.999,20])},.5)['counts']==(0,1,1,0)


def test_median_on_observed_window_only():
    t=track([40,0,60,20])
    t['boxes'][1]=[0,0,20,20]
    assert run([item()],{2:t},.5)['counts']==(0,1,1,0)
    g=item()
    g['appearance_time_range_sec']=[1,2]
    assert run([g],{2:t},.5)['counts']==(1,0,0,0)


def test_nearby_signs_require_global_reassignment_after_gate():
    # One weak cross-edge can make a better centered local choice lose a second match.
    tracks={3:track([0,0,20,20]),4:track([-10,0,10,20])}
    result=run([item(),item('y',10)],tracks,.3)
    assert result['matches']=={'x':4,'y':3}
    assert run([item(),item('y',10)],tracks,.5)['matches']=={'x':3}


def test_tied_adjacent_pair_is_flagged_and_one_alert_counted_once():
    r=run([item(),item('y',10)],{3:track([5,0,25,20])},.5)
    assert r['counts']==(1,0,1,0)
    assert r['ties']==1


def test_tp_fp_fn_tn_and_unmatched_alert_are_counted_separately():
    labels=[item(),item('y',40,'NORMAL'),item('z',80),item('w',120,'NORMAL')]
    tracks={1:track([0,0,20,20]),2:track([40,0,60,20]),3:track([160,0,180,20])}
    result=run(labels,tracks,.5)
    assert result['counts']==(1,2,1,1)
    assert result['extras']==[3]
    assert result['unmatched_tn']==1


@pytest.mark.parametrize('field,value',[
    ('approx_box_xyxy',[0,0,25,10]),('approx_box_xyxy',[0,0,0,10]),
    ('appearance_time_range_sec',[2,4]),('ground_truth_label','UNKNOWN')])
def test_invalid_gt_is_rejected(field,value):
    g=item()
    g[field]=value
    with pytest.raises(ValueError):
        audit.validate([g],20,20,3)


def test_repeated_or_duplicate_box_cannot_count_twice():
    audit.validate([item()],20,20,3)
    for b in (item('other'),item('x',20)):
        with pytest.raises(ValueError):
            audit.validate([item(),b],40,20,3)


def empty():
    return dict(reviewed_empty=True,ground_truth_items=[],sha256='1'*64,roi_sha256='2'*64,
                total_frames=240,duration_sec=10,video_id='bg')


def observation():
    return dict(sha256='1'*64,roi_sha256='2'*64,frames_processed=240,duration_sec=10,
                inference_count=20,alerts=[],video_id='bg')


def test_reviewed_empty_does_not_create_tns_or_perfect_precision():
    r=audit.background(empty(),observation())
    assert r['false_alerts']==0 and r['fp_per_hour']==0
    assert 'TN' not in r and 'precision' not in r


def test_background_counts_actual_events_even_if_same_track_realerts():
    log=observation()
    log['alerts']=[dict(frame=1,track_id=7),dict(frame=73,track_id=7)]
    r=audit.background(empty(),log)
    assert (r['false_alerts'],r['fp_per_hour'])==(2,720)


@pytest.mark.parametrize('side,key,value',[
    (0,'reviewed_empty',False),(0,'reviewed_empty','true'),(0,'ground_truth_items',[item()]),
    (0,'sha256','3'*64),(0,'roi_sha256','3'*64),(1,'video_id','other'),(1,'frames_processed',72),
    (1,'inference_count',0),(1,'duration_sec',float('nan')),(1,'alerts',[dict(frame=300,track_id=1)])])
def test_missing_or_partial_evidence_is_not_clean_background(side,key,value):
    pair=[empty(),observation()]
    pair[side][key]=value
    with pytest.raises(ValueError):
        audit.background(*pair)


def test_replay_rejects_differing_ordered_times():
    with pytest.raises(ValueError):
        audit.replay([item()],{1:track([0,0,20,20])},[0,2,1])


def test_diagnostics_reject_missing_alarm_and_preserve_repeated_track_events():
    t={5:track([0,0,20,20])}
    with pytest.raises(ValueError):
        audit.alert_check(t,[])
    with pytest.raises(ValueError):
        audit.alert_check(t,[dict(track_id=55)])
    assert audit.alert_check(t,[dict(track_id=5),dict(track_id=5)])==1


def test_background_refuses_estimated_time_or_dropped_samples():
    meta=empty()
    run=dict(total_frames=240,frames_processed=240,duration_sec=10,roi_sha256='2'*64,
             video_timing={'frame_count_verified':True,'fps_estimated':False},inference_count=20,
             configuration=dict(frame_skip=11))
    diagnostics=dict(alerts=[],roi_recheck_failed=False)
    assert audit.from_run(meta,run,diagnostics,'1'*64)['seconds']==10
    for change in [dict(video_timing={'fps_estimated':True}),dict(inference_count=19),dict(total_frames=10)]:
        with pytest.raises(ValueError):
            audit.from_run(meta,{**run,**change},diagnostics,'1'*64)
    with pytest.raises(ValueError):
        audit.from_run(meta,run,dict(alerts=[],roi_recheck_failed=True),'1'*64)
