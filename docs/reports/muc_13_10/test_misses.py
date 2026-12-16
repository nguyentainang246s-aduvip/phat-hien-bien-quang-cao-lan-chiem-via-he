"""Kiểm tra điểm biên và ghép các vùng cắt của thí nghiệm 13.10."""
import numpy as np
import pytest

from audit_cases import candidate, reason, references
from tiles import windows, restore


@pytest.mark.parametrize("iou,conf,expected", [
    (0.0, None, "no_overlap"), (0.49999, 0.95, "low_iou"),
    (0.5, 0.07999, "very_weak"), (0.5, 0.08, "weak"), (0.5, 0.22, "assigned")])
def test_reason(iou, conf, expected):
    empty = dict(hit=False, iou=0, conf=None)
    query = dict(hit=False, iou=iou, conf=conf)
    assert reason([empty, query]) == reason([query, empty]) == expected


def test_prioritize_confidence_after_iou():
    matrix = np.array([[0.99, 0.7, 0.49]])
    preds = [[0, 0, 10, 10, s] for s in [0.01, 0.13, 0.92]]
    assert candidate(matrix, preds, 0, {})["conf"] == 0.13
    assert candidate(matrix, preds, 0, {0: 0})["conf"] == 0.01
    assert candidate(np.empty((1, 0)), [], 0, {})["box"] is None


def test_horizontal_seam_once():
    a, b = windows(70, 100)
    assert a == (0, 0, 56, 70) and b == (44, 0, 100, 70)
    assert restore([45, 5, 55, 15, 0.4], a, 0, 70, 100) is None
    assert restore([1, 5, 11, 15, 0.4], b, 1, 70, 100) == [45, 5, 55, 15, 0.4]


def test_vertical_and_odd_size():
    a, b = windows(101, 60)
    assert restore([1, 45, 3, 55, 0.4], a, 0, 101, 60) is not None
    assert restore([1, 1, 3, 11, 0.4], b, 1, 101, 60) is None
    assert restore([1, 2, 3, 12, 0.4], b, 1, 101, 60) == [1, 46, 3, 56, 0.4]


def test_references_keep_original_ids():
    refs, notes = references()
    assert len(set(refs.values())) == len(notes) == 39
    assert {r for r in notes if r.startswith("N")} == {f"N{i:02}" for i in range(1, 6)}
    assert not {"M31", "M32", "M33"} & set(notes)
