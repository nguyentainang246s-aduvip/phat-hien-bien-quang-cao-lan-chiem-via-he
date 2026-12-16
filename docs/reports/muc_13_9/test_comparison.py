"""Kiểm tra phép so sánh hộp trước bước bám vết."""
from compare import compare_boxes, compare_targets


def sample(*boxes):
    return {"a.jpg": {"hw": [100, 100], "preds": list(boxes)}}


def test_permutation_and_precision():
    a, b = [0, 0, 10, 10, 0.22], [20, 20, 30, 30, 0.60]
    out = compare_boxes(sample(a, b), sample(b, [0, 0, 10, 10.01, 0.23]), 0.22)
    assert out["matched"] == 2 and not out["only_onnx"] and not out["only_pt_e2e"]
    assert abs(out["max_bottom_px"]-0.01) < 1e-9 and abs(out["max_conf"]-0.01) < 1e-9


def test_unmatched_and_duplicate():
    b = [0, 0, 10, 10, 0.8]
    out = compare_boxes(sample(b), sample(b, b), 0.22)
    assert out["matched"] == out["only_onnx"] == 1
    assert compare_boxes(sample(b), sample(), 0.22)["only_pt_e2e"] == 1


def test_count_before_iou_sum():
    # Hộp đầu tiên có thể ghép hai cách, hộp thứ hai chỉ còn một lựa chọn.
    b = [0, 0, 12, 10, 0.5]
    out = compare_boxes(sample(b, [4, 0, 16, 10, 0.5]),
                        sample(b, [-4, 0, 8, 10, 0.5]), 0.22)
    assert out["matched"] == 2


def test_empty_and_below_threshold():
    r = compare_boxes(sample(), sample([0, 0, 1, 1, 0.219]), 0.22)
    assert r["matched"] == r["only_onnx"] == 0 and r["max_bottom_px"] is None


def test_equal_hits_can_cover_different_signs():
    yes = dict(hit=True, group="small", dy_px=0.0)
    no = dict(hit=False, group="small", dy_px=None)
    r = compare_targets({1: yes, 2: no}, {1: no, 2: yes}, small=True)
    assert r["only_left"] == r["only_right"] == 1 and r["both"] == 0
    assert r["max_abs_bottom_px"] is None


def test_bottom_uses_paired_signs():
    x = dict(hit=True, group="small", dy_px=-7)
    y = dict(hit=True, group="small", dy_px=9)
    z = dict(hit=True, group="large", dy_px=90)
    r = compare_targets({1: x, 2: z}, {1: y, 2: z}, small=True)
    assert r["both"] == r["above_15px"] == 1 and r["max_abs_bottom_px"] == 16
