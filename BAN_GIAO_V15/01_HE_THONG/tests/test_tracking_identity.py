"""Các tình huống đổi ID, quan sát yếu và tiếp xúc mép vỉa hè. Dùng hộp giả trên CPU."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from ultralytics.engine.results import Boxes
from ultralytics.trackers.basetrack import BaseTrack

from roi import ROIManager
from tracking import ObjectTracker, TemporalVerifier
from tracking.session_bytetrack import start_session_tracker
from utils.config_loader import (
    build_checker_from_settings, build_tracker_from_settings, load_settings, with_overrides,
)
from violation import ViolationChecker


ROI = [[[0, 0], [200, 0], [200, 100], [0, 100]]]
A = (10, 10, 50, 60)
B = (36, 10, 76, 60)
MID = (23, 10, 63, 60)
FRAME = np.zeros((160, 320, 3), dtype=np.uint8)


@pytest.fixture
def make_tracker(monkeypatch):
    def fake_yolo(path):
        return SimpleNamespace(names={0: "sign", 1: "other"}, predictor=None)

    monkeypatch.setattr("tracking.tracker.YOLO", fake_yolo)

    def create(cfg=None, polygons=ROI):
        return build_tracker_from_settings(cfg or load_settings(), roi_polygons=polygons)

    return create


def row(raw_id=1, box=A, conf=0.9, cls=0):
    return [*box, raw_id, conf, cls] if raw_id is not None else [*box, conf, cls]


def step(t, *rows, **kwargs):
    data = torch.tensor(rows, dtype=torch.float64) if rows else torch.empty((0, 7))
    t.model.track = lambda **kw: [SimpleNamespace(boxes=Boxes(data, FRAME.shape[:2]))]
    return t.track(FRAME, **kwargs)


def active(t, *rows, **kwargs):
    return [d["track_id"] for d in step(t, *rows, **kwargs) if not d["is_coasted"]]


def establish(t, *rows):
    for _ in range(2):
        step(t, *rows)


def test_two_hz_carried_sign_bridges_one_miss_without_inventing_observations(make_tracker):
    t = make_tracker()
    t.adapt_to_effective_fps(2)
    verifier = TemporalVerifier(source_fps=2)
    visible, moving = [], []
    for tick, (raw, x) in enumerate([(1, 8), (1, 28), (0, 0), (2, 68),
                                      (0, 0), (3, 108), (0, 0), (4, 148)]):
        tracks = step(t, row(raw, (x, 10, x + 50, 75))) if raw else step(t)
        results = verifier.process_frame(tracks, ViolationChecker(), ROI, current_timestamp=tick / 2)
        for item in results:
            if not item.get("is_coasted"):
                visible.append(item["track_id"])
                moving.append(item["is_moving"])
    assert visible == [1, 1, 1, 1, 1]
    assert all(moving[2:])
    assert verifier.alert_count == 0


@pytest.mark.parametrize("mode", ["static", "reverse", "ambiguous", "expired", "fast", "class", "occupied"])
def test_low_rate_prediction_must_not_take_a_neighbours_identity(make_tracker, mode):
    t = make_tracker()
    t.adapt_to_effective_fps(8 if mode == "fast" else 2)
    def box(x):
        return (x, 10, x + 50, 75)
    step(t, row(1, box(48 if mode == "static" else 28)))
    step(t, row(1, box(48)))
    step(t)
    if mode == "expired":
        step(t)
    candidates = [row(2, box(8 if mode == "reverse" else 88), cls=int(mode == "class"))]
    if mode == "ambiguous":
        candidates += [row(3, box(68))]
    if mode == "occupied":
        candidates += [row(1, box(48))]
    found = step(t, *candidates)
    assert all(obj["track_id"] != 1 for obj in found if not obj["is_coasted"] and obj["box"] != box(48))


def test_new_id_requires_activation_and_existing_id_can_retain(make_tracker):
    t = make_tracker()
    for conf in [0.08, 0.12, 0.21]:
        assert step(t, row(conf=conf)) == []
    assert not t.track_memory and not t.id_mapping
    assert active(t, row(conf=0.22)) == [1]
    assert active(t, row(conf=0.08)) == [1]
    assert active(t, row(conf=0.079)) == []
    assert active(t, row(2, conf=0.12)) == []  # ID mới ở cùng vị trí
    assert active(t, row(1, cls=1, conf=0.12)) == []
    assert active(t, row(1, (80, 10, 120, 60), 0.12)) == []


@pytest.mark.parametrize("override", [0.25, 0.65])
def test_conf_override_even_when_equal_to_detector_default(make_tracker, override):
    t = make_tracker(with_overrides(load_settings(), conf=override))
    assert active(t, row(conf=override - 0.01)) == []
    assert active(t, row(conf=override)) == [1]
    assert active(t, row(conf=0.12)) == [1]
    assert active(make_tracker(), row(conf=0.3), conf=0.65) == []


def test_web_default_and_explicit_override(make_tracker):
    from dashboard.web_app import player_settings

    cfg = load_settings()
    assert player_settings(cfg, {"conf": ["0.25"]}) == cfg
    assert not step(make_tracker(player_settings(cfg, {"conf": ["0.30"]})), row(conf=0.29))


def test_outside_roi_floor_and_missing_id(make_tracker):
    t = make_tracker()
    outside = (250, 10, 290, 60)
    assert active(t, row(None)) == [-1]
    assert not t.track_memory
    assert active(t, row(1, outside, 0.44)) == []
    assert active(t, row(1, outside, 0.45)) == [1]
    assert active(t, row(1, outside, 0.44)) == []


def test_no_roi_and_disabled_hysteresis(make_tracker):
    cfg = load_settings()
    cfg["enhancements"]["hysteresis_tracking"]["enabled"] = False
    t = make_tracker(cfg, [])
    assert active(t, row()) == [1]
    assert active(t, row(conf=0.21)) == []


@pytest.mark.parametrize("gap", [0, 1, 10])
def test_exact_match_is_preferred_to_neighbour(make_tracker, gap):
    t = make_tracker()
    establish(t, row(), row(2, B, 0.85))
    for _ in range(gap):
        step(t)
    assert active(t, row(3)) == [1]
    assert t.track_memory[1]["hits"] == 3
    assert t.id_mapping == {3: 1, 2: 2}


def test_duplicate_scores_flip_on_second_observation(make_tracker):
    t = make_tracker()
    near = (11, 10, 51, 62)
    assert active(t, row(5, A, 0.62), row(7, near, 0.25)) == [5]
    # Hai ID nguồn vẫn cùng thấy một biển, nhưng hộp 7 thắng lần lọc thứ hai.
    second = step(t, row(5, A, 0.57), row(7, near, 0.63))
    assert [(d["track_id"], d["box"], d["conf"]) for d in second] == [(5, near, 0.63)]
    assert t.id_mapping == {7: 5}
    assert t.track_memory[5]["hits"] == 2
    for i in range(40):
        assert active(t, row(5 if i % 2 else 7, near)) == [5]
    assert len(t.track_memory) == len(t.id_mapping) == 1


@pytest.mark.parametrize("case", [
    "no_witness", "gap", "weak_overlap", "shifted_witness", "disabled", "zero_memory",
])
def test_single_hit_does_not_transfer_without_strong_duplicate(make_tracker, case):
    t = make_tracker()
    assert active(t, row()) == [1]
    if case == "gap":
        step(t)
    elif case == "disabled":
        t.enable_stitching = False
    elif case == "zero_memory":
        t.stitch_memory_frames = 0
    # IoU 0,6 đủ để lọc hộp trùng nhưng chưa đủ để nối vết chỉ thấy một lần.
    box = (20, 10, 60, 60) if case == "weak_overlap" else A
    previous_box = (23, 10, 63, 60) if case == "shifted_witness" else A
    witness = [] if case == "no_witness" else [row(1, previous_box, 0.4)]
    assert active(t, row(2, box), *witness) == [2]
    assert t.track_memory[2]["hits"] == 1


def test_first_duplicate_does_not_absorb_neighbour(make_tracker):
    t = make_tracker()
    assert active(t, row(), row(2, B)) == [1, 2]
    objects = step(t, row(3, A, 0.95), row(2, B, 0.8), row(1, A, 0.6))
    assert {o["track_id"]: o["box"] for o in objects} == {1: A, 2: B}
    assert t.id_mapping == {3: 1, 2: 2}


def test_alternating_duplicate_scores_trigger_only_one_alert(make_tracker):
    t = make_tracker()
    verifier = TemporalVerifier(source_fps=8)
    checker = ViolationChecker()
    alerts = []
    for i in range(48):
        first, second = (0.60, 0.86) if i % 2 else (0.86, 0.60)
        tracks = step(t, row(1, A, first), row(2, A, second))
        result, = verifier.process_frame(tracks, checker, ROI, current_timestamp=i / 8)
        if result["is_new_alert"]:
            alerts.append((i, result["track_id"]))
    assert alerts == [(24, 1)]


def test_equal_candidates_do_not_inherit_either_history(make_tracker):
    t = make_tracker()
    establish(t, row(), row(2, B))
    step(t)
    assert active(t, row(3, MID)) == [3]
    assert t.track_memory[3]["hits"] == 1


def test_one_old_track_two_equally_likely_returns(make_tracker):
    t = make_tracker()
    establish(t, row(1, MID))
    step(t)
    assert active(t, row(2), row(3, B)) == [2, 3]


def test_mapped_neighbour_reserved_before_higher_score_new_id(make_tracker):
    t = make_tracker()
    establish(t, row(), row(2, B))
    step(t)
    assert active(t, row(3, (22, 10, 62, 60), 0.98), row(2, B, 0.7)) == [1, 2]
    assert active(t, row(3), row(3, B)) == [1]


def test_narrow_signs_and_classes_are_distinct(make_tracker):
    t = make_tracker()
    small = (10, 10, 16, 66)
    other = (18, 10, 24, 66)
    establish(t, row(1, small))
    assert active(t, row(2, other, 0.15)) == []
    assert active(t, row(2, other), row(3, small, cls=1)) == [2, 3]
    objects = step(t, row(4, small), row(3, small, cls=1))
    assert {(o["class_id"], o["track_id"]) for o in objects if not o["is_coasted"]} == {(0, 1), (1, 3)}


def test_two_raw_ids_switch_at_adjacent_signs(make_tracker):
    t = make_tracker()
    establish(t, row(1, A), row(2, B))
    objects = step(t, row(1, B), row(2, A))
    assert {o["track_id"]: o["box"] for o in objects} == {1: A, 2: B}
    assert t.id_mapping == {1: 2, 2: 1}
    assert set(active(t, row(1, B, 0.12), row(2, A, 0.12))) == {1, 2}


def test_recycled_id_and_expiry_are_safe(make_tracker):
    t = make_tracker()
    t.stitch_memory_frames = 2
    establish(t, row())
    assert active(t, row(1, (90, 10, 130, 60))) == [2]
    assert active(t, row(1, (90, 10, 130, 60))) == [2]
    assert active(t, row(1, (90, 10, 130, 60))) == [2]
    assert t.id_mapping == {1: 2}
    for _ in range(3):
        step(t)
    assert not t.track_memory and not t.id_mapping
    assert active(t, row(1, conf=0.12)) == []
    assert active(t, row()) == [3]


def test_disable_stitching_and_zero_windows(make_tracker):
    cfg = load_settings()
    settings = cfg["enhancements"]["hysteresis_tracking"]
    settings.update(max_coast_frames=0, stitch_memory_frames=0)
    t = make_tracker(cfg)
    t.adapt_to_effective_fps(2)
    assert t.max_coast_frames == t.stitch_memory_frames == 0
    establish(t, row())
    assert active(t, row(2)) == [2]
    t = make_tracker()
    t.enable_stitching = False
    establish(t, row())
    assert active(t, row(2)) == [2]


def test_bounded_aliases_then_reset(make_tracker):
    t = make_tracker()
    establish(t, row())
    for raw_id in range(2, 2102):
        assert active(t, row(raw_id)) == [1]
    assert t.id_mapping == {2101: 1}
    assert len(t.track_memory) == 1
    t.reset()
    assert not t.track_memory and not t.id_mapping
    assert active(t, row(1)) == [1]


def test_coast_gap_and_new_id_do_not_add_unobserved_time(make_tracker):
    t = make_tracker()
    v = TemporalVerifier(source_fps=8)
    checker = ViolationChecker()
    log = []
    for i in range(50):
        rows = [] if 12 <= i < 20 else [row(1 if i < 12 else 9)]
        log.append(v.process_frame(step(t, *rows), checker, ROI, current_timestamp=i / 8)[0])
    assert {obj["track_id"] for obj in log} == {1}
    assert all(obj["is_coasted"] for obj in log[12:20])
    assert log[11]["violation_seconds"] == log[19]["violation_seconds"] == log[20]["violation_seconds"]
    # Đủ 3 s tại i=33, mật độ đạt 19/25 lần quan sát tại i=38.
    assert log[33]["violation_seconds"] == 3.0
    assert [i for i, obj in enumerate(log) if obj["is_new_alert"]] == [38]


def test_real_bytetrack_sessions_do_not_reset_each_other():
    def session():
        p = SimpleNamespace(args=SimpleNamespace(tracker="configs/bytetrack_custom.yaml"),
                            dataset=SimpleNamespace(bs=1))
        start_session_tracker(p)
        original = p.trackers[0]
        start_session_tracker(p)
        assert p.trackers[0] is original
        return original

    def update(t, *boxes):
        data = np.array([[*box, 0.90, 0] for box in boxes], dtype=np.float32)
        return set(t.update(Boxes(data, FRAME.shape[:2]))[:, 4].astype(int))

    initial = BaseTrack._count
    other = (110, 20, 160, 60)
    a = session()
    assert update(a, A) == {1}
    b = session()
    assert update(b, A) == {1}
    a.reset()
    update(b, A, other)
    assert update(b, A, other) == {1, 2}
    assert update(a, A) == {1}
    assert BaseTrack._count == initial


@pytest.mark.parametrize("bottom,inside", [(100, True), (103, True), (104, False)])
def test_shared_margin_and_reversed_narrow_box(make_tracker, bottom, inside):
    cfg = load_settings()
    cfg["spatial"]["base_margin"] = 3
    t = make_tracker(cfg)
    checker = build_checker_from_settings(cfg)
    box = (22, bottom, 20, 30)
    assert t.base_margin == checker.base_margin == 3
    assert checker.check_multi(box, ROI)["is_base_inside"] is inside
    assert t.is_box_in_roi(box, ROI, t.base_margin) is inside
    assert bool(active(t, row(1, box, 0.30))) is inside


def test_ema_contact_is_computed_on_output_box(make_tracker):
    t = make_tracker()
    step(t, row(1, (10, 40, 50, 108)))
    obj = step(t, row(1, (10, 40, 50, 119), 0.18))[0]
    assert obj["box"][3] == 113 and not obj["is_coasted"]
    assert obj["in_roi"] == ViolationChecker().check_multi(obj["box"], ROI)["is_base_inside"] is True


def test_shelf_touching_sidewalk_never_becomes_an_alert():
    # S07, hai hộp đã đo của cùng một giá hàng sát ranh giới vùng.
    polygons = [[[1068, 2], [1355, 1076], [1904, 1067], [1202, 10]]]
    checker = build_checker_from_settings(load_settings())
    v = TemporalVerifier(source_fps=2)
    for tick in range(16):
        box = [(1602, 543, 1732, 761), (1600, 548, 1729, 761)][tick % 2]
        obj = dict(track_id=5, box=box, conf=.82)
        item, = v.process_frame([obj], checker, polygons, current_timestamp=tick/2)
        assert item["spatial_res"]["is_base_inside"]
        assert item["spatial_res"]["overlap_pct"] in (25.9, 27.8)
        assert item["temporal_status"] == "NORMAL"
    assert v.alert_count == 0


def test_only_one_corner_and_exact_overlap_boundary():
    checker = ViolationChecker(base_margin=0)
    box = (170, 0, 270, 100)
    hit = checker.check_multi(box, ROI)
    assert hit["points_inside"] == {"left": True, "center": False, "right": False}
    assert hit["overlap_ratio"] == 0.30 and hit["is_violation"]
    assert not checker.check_multi((171, 0, 271, 100), ROI)["is_violation"]


def test_no_combining_contact_and_area_across_regions():
    upper = [[0, 0], [100, 0], [100, 50], [0, 50]]
    lower = [[0, 98], [100, 98], [100, 110], [0, 110]]
    box = (0, 0, 100, 100)
    assert ObjectTracker.is_box_in_roi(box, [upper, lower], 0)
    assert not ViolationChecker(base_margin=0).check_multi(box, [upper, lower])["is_violation"]


@pytest.mark.parametrize("box", [(210, 20, 220, 40), (200, 0, 225, 100), (10, 0, 10, 10),
                                 (20, 10, 30, 10), (float("nan"), 10, 40, 60)])
def test_zero_threshold_still_requires_actual_area(box):
    c = ViolationChecker(threshold=0, ground_contact_rule=False)
    assert not c.check_multi(box, ROI)["is_violation"]
    assert c.check_multi((199, 10, 220, 50), ROI)["is_violation"]


def test_invalid_polygon_does_not_create_violation():
    crossed = [[0, 0], [100, 100], [100, 0], [0, 100]]
    assert not ObjectTracker.is_box_in_roi(A, [crossed])
    assert not ViolationChecker(0, False).check(A, crossed)["is_violation"]


def test_resize_restore_and_reload_preserve_references(tmp_path, make_tracker):
    path = tmp_path / "roi.json"
    manager = ROIManager(str(path))
    t = make_tracker(polygons=manager.polygons)
    path.write_text(json.dumps({"polygon_points": ROI[0], "resolution": [200, 100]}))
    assert manager.load_config()
    assert manager.validate_resolution(400, 200)
    edge = (330, 100, 340, 180)
    assert t.is_box_in_roi(edge, t.roi_polygons)
    assert manager.validate_resolution(200, 100)
    assert not t.is_box_in_roi(edge, t.roi_polygons)
    assert t.roi_polygons is manager.polygons and manager.polygons == ROI
    path.write_text(json.dumps({"polygons": [[[0, 0], [10, 10], [20, 20]]]}))
    assert not manager.load_config() and not t.roi_polygons


def test_intersection_error_on_cached_polygon_is_safe(monkeypatch):
    checker = ViolationChecker(0, False)
    assert checker.check_multi(A, ROI)["is_violation"]

    def unavailable(*args):
        raise RuntimeError("Lỗi tạo hộp Shapely")

    monkeypatch.setattr("shapely.geometry.box", unavailable)
    result = checker.check_multi(A, ROI)
    assert result["overlap_ratio"] == 0 and not result["is_violation"]
