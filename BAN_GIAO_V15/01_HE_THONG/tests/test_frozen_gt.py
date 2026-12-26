"""Regression checks for the six-clip snapshot, separate from the v2.0 catalog split."""
import copy

import pytest

from scripts import check_frozen_gt as gt
from src.video_catalog import read_json, sha256


@pytest.fixture
def labels():
    return read_json(gt.BUNDLE / "labels.json")


def test_frozen_six_clips_and_original_protocol(labels):
    assert gt.verify() == (6, 45, 43, 2)
    items = labels["ground_truth_items"]
    assert len(labels["metadata"]["excluded_object_ids"]) == 14
    assert [sum(t["video_id"] == key for t in items)
            for key in labels["video_sources"]] == [6, 5, 9, 9, 5, 11]
    assert {t["object_id"] for t in items if t["ground_truth_label"] == "NORMAL"} == {
        "V1_OBJ_5", "V3_OBJ_14"}
    assert sha256(gt.ROOT / "configs/video_ground_truth.json") == (
        "0fe2bc9d4c3f49f96210faac97c1f83e2622dbdef8b5ff77065907e5347bd380")


@pytest.mark.parametrize("field,value", [
    ("video_id", "videotesst2"), ("object_id", "V1_OBJ_2"),
    ("approx_box_xyxy", [1, 0, 1281, 720]), ("approx_box_xyxy", [1, 2, 1, 6]),
    ("approx_box_xyxy", [False, 0, 3, 5]), ("appearance_time_range_sec", [1, 11]),
    ("appearance_time_range_sec", [0, float("nan")]), ("appearance_time_range_sec", [2, 2]),
    ("ground_truth_label", "UNKNOWN"), ("justification", " "), ("description", ""),
])
def test_malformed_rows_fail_before_scoring(labels, field, value):
    labels["ground_truth_items"][0][field] = value
    with pytest.raises(ValueError):
        gt.validate(labels)


def test_identical_boxes_are_rejected(labels):
    a, b = labels["ground_truth_items"][:2]
    b["approx_box_xyxy"] = a["approx_box_xyxy"]
    with pytest.raises(ValueError, match="trùng"):
        gt.validate(labels)


@pytest.mark.parametrize("change", ["extra", "missing", "shift", "relabel", "origin", "sha", "excluded"])
def test_decisions_must_match_reviewed_exports(labels, change):
    items = labels["ground_truth_items"]
    if change == "extra":
        new = copy.deepcopy(items[0])
        new.update(object_id="V1_OBJ_99", approx_box_xyxy=[1, 1, 42, 42])
        items.append(new)
    elif change == "missing":
        items.pop()
    elif change == "shift":
        items[0]["approx_box_xyxy"][0] += 1
    elif change == "relabel":
        items[0]["ground_truth_label"] = "NORMAL"
    elif change == "origin":
        labels["metadata"]["field_recording"] = True
    elif change == "excluded":
        labels["metadata"]["excluded_object_ids"][0] = items[0]["object_id"]
    else:
        labels["video_sources"]["video_test"]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        gt.validate(labels)


def test_byte_change_is_detected_even_when_json_is_valid(tmp_path):
    import shutil
    bundle = shutil.copytree(gt.BUNDLE, tmp_path / "gt")
    path = bundle / "labels.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256"):
        gt.verify(bundle)



def test_current_export_and_parent_unchanged(labels):
    assert labels["metadata"]["reviewed_exports"][0]["revision"] == 87
    assert "V6_OBJ_13" in labels["metadata"]["excluded_object_ids"]
    assert next(r["approx_box_xyxy"] for r in labels["ground_truth_items"]
                if r["object_id"] == "V5_OBJ_3") == [790, 267, 844, 357]
    parent = gt.BUNDLE.parent / "v1.0"
    manifest = parent / "SHA256SUMS"
    assert sha256(manifest) == "c75b6f31ac3c5b80920766400ec9f720bf6da89f523635c1ba7a5de964bcb86e"
    for line in manifest.read_text("ascii").splitlines():
        digest, file = line.split("  ", 1)
        assert sha256(parent / file) == digest
