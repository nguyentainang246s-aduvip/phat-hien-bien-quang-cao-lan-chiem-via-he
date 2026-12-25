"""Prespecified development comparison. No inference, test data or deployment."""
from fractions import Fraction
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
ROOT = REPORTS.parents[1]
sys.path.insert(0, str(REPORTS / "muc_26_6_25"))
import bench
import prepare
from bench import read, sha, check

POLICY = read(HERE / "protocol.json")
RUNS = prepare.RUNS
SIZES = {k: tuple(v["eval"]) for k, v in RUNS.items()}
CANDIDATES = set(POLICY["candidates"])


def verify_policy():
    for line in (HERE / "SHA256SUMS").read_text("utf8").splitlines():
        digest, name = line.split("  ", 1)
        check(sha(ROOT / name) == digest, "Đã thay đổi giao thức hoặc mã đo · " + name)
    check(set(RUNS) == CANDIDATES | {POLICY["control"]} and len(CANDIDATES) == 5
          and SIZES == bench.PROFILES and POLICY["dataset"] == prepare.P["dataset"]["id"]
          and POLICY["ranking"] == ["video_f1_desc", "valid_small_recall_desc", "valid_ap_desc"]
          and POLICY["phase"] == "development_only" and POLICY["pi4_decision"] is None,
          "Sai giao thức 26.6.27")


def count(n):
    return type(n) is int and n >= 0


def probability(n):
    return type(n) in (int, float) and math.isfinite(n) and 0 <= n <= 1


def same(n, expected):
    return probability(n) and math.isclose(n, expected, abs_tol=1e-12, rel_tol=0)


def valid_pair(pair):
    for fmt in ("pt", "onnx"):
        r = pair[fmt]
        check(all(count(r[k]) for k in ("tp", "fp", "fn", "small_tp", "negative_fp_images"))
              and r["tp"] + r["fn"] == 598 and r["small_gt"] == 127 and r["negative_images"] == 17
              and r["small_tp"] <= min(127, r["tp"]) and 127 - r["small_tp"] <= r["fn"]
              and r["negative_fp_images"] <= min(17, r["fp"])
              and same(r["small_recall"], r["small_tp"]/127)
              and same(r["f1"], 2*r["tp"]/(598+r["tp"]+r["fp"]))
              and probability(r["ap"]) and probability(r["ap50"]), "Sai mẫu số hoặc điểm valid")
    c = pair["conversion"]
    for field in ("ap", "small_recall"):
        delta = abs(pair["pt"][field] - pair["onnx"][field])
        check(c["passed"] is True and same(c["delta_"+field], delta)
              and delta <= prepare.P["export"]["max_abs_delta_"+field], "Sai chuyển đổi " + field)
    return pair["onnx"]


def validation(path):
    report = read(path)
    check(report["ready"] is True and report["issues"] == [] and set(report["runs"]) == set(RUNS),
          "Chưa đủ sáu lượt đạt kiểm toán 26.6.24")
    source = prepare.audited(path)
    check(set(source) == set(RUNS), "Thiếu ONNX đã kiểm toán")
    hashes = {k: v[1] for k, v in source.items()}
    check(len(set(hashes.values())) == len(RUNS), "Trùng trọng số giữa các lượt")
    scores = {(k, int(size)): valid_pair(p) for k, r in report["runs"].items()
              for size, p in r["valid"].items()}
    return hashes, scores


def rank(rows):
    """Return all tied first places. Never use the order of the input or laptop timing."""
    check(len(rows) == len(RUNS) and {r["model"] for r in rows} == set(RUNS), "Thiếu hoặc trùng lượt")
    groups = {}
    for r in rows:
        key = r["model"]
        check(r["px"] == POLICY["base_px"][key[0]] and r["hz"] == POLICY["primary_hz"]
              and all(count(r[k]) for k in ("tp", "fp", "fn", "small_tp", "truck_alerts", "saved_gt_hits"))
              and r["tp"] + r["fn"] == 43 and r["small_tp"] <= 127 and r["saved_gt_hits"] <= 43 and probability(r["ap"]),
              "Sai đầu vào so sánh " + key)
        if key not in CANDIDATES:
            r["status"] = "CONTROL"
        elif r["truck_alerts"] > POLICY["max_s03_truck_alerts"]:
            r["status"] = "S03_ALERT"
        elif r["saved_gt_hits"] < POLICY["min_saved_gt_hits"]:
            r["status"] = "NO_SAVED_HIT"
        else:
            r["status"] = "DEVELOPMENT"
            score = (Fraction(2*r["tp"], 2*r["tp"]+r["fp"]+r["fn"]),
                     Fraction(r["small_tp"], 127), r["ap"])
            groups.setdefault(score, []).append(key)
    tiers = [sorted(groups[s]) for s in sorted(groups, reverse=True)]
    for r in rows:
        r["tier"] = next((i for i, g in enumerate(tiers, 1) if r["model"] in g), None)
    return dict(tiers=tiers, shortlist=tiers[0] if tiers else [], pi4_selection=None,
                status="DEVELOPMENT_ONLY" if tiers else "NO_ELIGIBLE_CANDIDATE")
