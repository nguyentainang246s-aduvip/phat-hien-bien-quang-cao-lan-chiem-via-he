from pathlib import Path

import pytest
from PIL import Image

from scripts.audit_retraining import band, dimensions, inspect_split, match_small, trace_counts


def test_resize_preserves_aspect_ratio():
    assert dimensions(1280, 720, 23, 38) == (11.5, 19)
    assert dimensions(720, 1280, 38, 23) == (19, 11.5)
    assert band(16, 63) == "small_w16"
    assert band(16.01, 30) == "small_other"
    assert band(16, 64) == band(31, 36) == "other"


def test_label_pairs_and_empty_image(tmp_path: Path):
    root = tmp_path / "train"
    for folder in ("images", "labels"):
        (root / folder).mkdir(parents=True)
    for name in ("a", "b"):
        Image.new("RGB", (1280, 720)).save(root / "images" / f"{name}.jpg")
    a = root / "labels/a.txt"
    a.write_text("0 .5 .5 .025 .05\n")
    with pytest.raises(ValueError, match="pairs"):
        inspect_split(tmp_path, "train")
    (root / "labels/b.txt").write_text("")
    stats, boxes, hashes = inspect_split(tmp_path, "train")
    assert stats["empty"] == 1 and stats["distinct_images"] == 1
    assert stats["filename_groups"] == 2
    assert stats["narrow_filename_groups"] == 1
    assert boxes == {("a.jpg", 1): "small_w16"} and len(hashes) == 4
    for invalid in ("1 .5 .5 .1 .1", "0 .2 .4 nan .4", "0 .1 .5 0 .2"):
        a.write_text(invalid)
        with pytest.raises(ValueError, match="a.txt"):
            inspect_split(tmp_path, "train")


def test_match_by_filename_and_label_line():
    boxes = {("a.jpg", 1): "small_other", ("a.jpg", 2): "small_w16", ("b.jpg", 1): "other"}
    rows = [dict(image="a.jpg", line="2", runtime_onnx="miss"),
            dict(image="a.jpg", line="1", runtime_onnx="640+960")]
    result = match_small(boxes, rows)
    assert result["small_w16"]["miss"] == result["small_other"]["640+960"] == 1
    for bad in [rows[:1], rows + rows[:1], [rows[0], dict(rows[1], runtime_onnx="unknown")]]:
        with pytest.raises(ValueError):
            match_small(boxes, bad)


def test_nearby_box_and_observed_track_are_separate():
    rows = [dict(frame="1", pre_conf=".18", kind="missing"),
            dict(frame="4", pre_conf=".24", kind="seen"),
            dict(frame="7", pre_conf="", kind="seen")]
    assert trace_counts(rows, 3) == dict(steps=3, nearby=2, nearby_ge022=1, seen=2, nearby_without_seen=1)
    with pytest.raises(ValueError):
        trace_counts(rows + rows, 6)
