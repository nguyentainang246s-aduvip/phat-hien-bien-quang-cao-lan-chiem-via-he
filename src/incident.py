"""So sánh hai hộp biển tại cùng camera và độ phân giải, dùng cho cooldown và SQLite."""


def same_sign_box(a, b):
    """Cần cả IoU >= 0,40 và độ lệch tâm <= 35% kích thước theo từng trục."""
    x1, y1, x2, y2 = a
    u1, v1, u2, v2 = b
    w, h = x2 - x1, y2 - y1
    bw, bh = u2 - u1, v2 - v1
    if min(w, h, bw, bh) <= 0:
        return False
    dx = abs((x1 + x2) - (u1 + u2)) / 2
    dy = abs((y1 + y2) - (v1 + v2)) / 2
    if dx > 0.35 * max(w, bw) or dy > 0.35 * max(h, bh):
        return False
    iw = max(0, min(x2, u2) - max(x1, u1))
    ih = max(0, min(y2, v2) - max(y1, v1))
    intersection = iw * ih
    return intersection >= 0.40 * (w * h + bw * bh - intersection)
