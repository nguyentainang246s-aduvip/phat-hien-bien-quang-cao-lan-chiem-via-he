"""Regression tests for draft separation, review, and export."""
import copy
import json

import pytest


from scripts.gt_editor import app as tool


def test_review_preserves_sources_and_excludes_pending(tmp_path):
    from src.video_catalog import load_catalog, validate_labels
    s = tool.Store(tmp_path)
    initial = s.read()
    assert len(initial['clips']) == 6
    assert all(c['items'] for c in initial['clips'])
    assert all(not t['approved'] for c in initial['clips'] for t in c['items'])
    source = (tool.ROOT / 'configs/video_ground_truth.json').read_bytes()
    with pytest.raises(ValueError):
        s.export('all', initial['version'])
    clips = initial['clips']
    with pytest.raises(ValueError):
        s.export('first3', initial['version'])
    for c in clips[:3]:
        for t in c['items']:
            t.update(label='NORMAL', approved=True)
    clips[0]['items'][0].update(name='Biển mới', box=[10, 20, 45, 98], start=0.25, end=8.5)
    clips[0]['items'][1]['removed'] = True
    current = s.save(clips, initial['version'])
    assert tool.Store(tmp_path).read()['clips'][0]['items'][0]['name'] == 'Biển mới'
    with pytest.raises(tool.Conflict):
        s.save(initial['clips'], initial['version'])
    with pytest.raises(tool.Conflict):
        s.export('first3', initial['version'])
    file = s.export('first3', current)
    rows = validate_labels(load_catalog(tool.ROOT / 'configs/video_catalog.json'), file)
    assert rows[0]['description'] == 'Biển mới'
    assert rows[0]['appearance_time_range_sec'] == [0.25, 8.5]
    assert rows[0]['approx_box_xyxy'] == [10, 20, 45, 98]
    assert all(x['object_id'] != clips[0]['items'][1]['id'] for x in rows)
    assert len(rows) == sum(len(c['items']) for c in clips[:3]) - 1
    assert (tool.ROOT / 'configs/video_ground_truth.json').read_bytes() == source


def test_reject_invalid_draft(tmp_path):
    s = tool.Store(tmp_path)
    x = s.read()
    for change in [dict(box=[0,0,0,10]),dict(box=[0,0,1281,90]),dict(start=-1),
                   dict(end=11),dict(end=0),dict(start=float('nan')),
                   dict(approved=True,label='UNKNOWN'),dict(name='')]:
        clips = copy.deepcopy(x['clips'])
        clips[0]['items'][0].update(change)
        with pytest.raises(ValueError):
            s.save(clips,x['version'])
    clips[0]['items'] = [x['clips'][0]['items'][0]] * 2
    with pytest.raises(ValueError):
        s.save(clips,x['version'])
    assert s.read() == x


def test_six_reviewed_export(tmp_path):
    s = tool.Store(tmp_path)
    x = s.read()
    for c in x['clips']:
        for t in c['items']:
            t.update(label='VIOLATION',approved=True)
    latest = s.save(x['clips'],x['version'])
    result = json.loads(s.export('all',latest).read_text('utf-8'))
    assert len(result['video_sources']) == 6
    assert result['metadata']['field_recording'] is False
    assert len(result['ground_truth_items']) == sum(len(c['items']) for c in x['clips'])
    assert len(json.loads(s.export('4',latest).read_text('utf-8'))['video_sources']) == 1

