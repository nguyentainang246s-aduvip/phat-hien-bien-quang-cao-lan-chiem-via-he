"""Đối chiếu dữ liệu đã lưu cho mục 21.8.4, chỉ dùng thư viện chuẩn."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import NormalDist


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVIDENCE = HERE / "evidence"
RUN = EVIDENCE / "21_8_4"
REPORTS = ROOT / "docs/reports"
M18 = REPORTS / "muc_18"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(actual, expected, name):
    if actual != expected:
        raise ValueError(f"{name} — đọc được {actual!r}, cần {expected!r}")


def wilson(n, total):
    z = NormalDist().inv_cdf(0.975)
    center = n + z**2 / 2
    radius = z * math.sqrt(n * (1 - n / total) + z**2 / 4)
    return [round((center + sign * radius) / (total + z**2), 4) for sign in (-1, 1)]


def score(metrics, labels):
    rows = metrics["item_evaluations"]
    outcomes = {}
    counts = Counter()
    for row in rows:
        key = row["video_id"], row["object_id"]
        check(key in outcomes, False, key)
        positive = row["system_status"] == "CONFIRMED"
        if row["row_type"] == "unmatched_alert":
            check((key in labels, positive), (False, True), key)
            result = "FP"
        else:
            check(row["gt_label"], labels[key], key)
            if labels[key] == "VIOLATION":
                result = "TP" if positive else "FN"
            else:
                result = "FP" if positive else "TN"
        check(row["eval_result"], result, key)
        outcomes[key] = (row["matched_track_id"], result)
        counts[result] += 1
    check(set(labels) - outcomes.keys(), set(), "Nhãn bị thiếu")
    tp, fp, fn, tn = (counts[k] for k in ("TP", "FP", "FN", "TN"))
    expected = dict(true_positives=tp, false_positives=fp, false_negatives=fn, true_negatives=tn,
                    evaluation_row_count=len(rows), total_ground_truth_objects=len(labels),
                    precision=round(tp / (tp + fp), 4), recall=round(tp / (tp + fn), 4),
                    f1_score=round(2 * tp / (2 * tp + fp + fn), 4),
                    precision_wilson_95_ci=wilson(tp, tp + fp), recall_wilson_95_ci=wilson(tp, tp + fn))
    for key, value in expected.items():
        check(metrics[key], value, key)
    print(metrics["description"], dict(counts), metrics["precision"], metrics["recall"], metrics["f1_score"])
    return outcomes


def rates(data, labeled):
    check(data["metadata"]["ground_truth_used"], labeled, "Nhãn")
    check(data["metadata"]["field_recording"], False, "Nguồn")
    config = data["configuration"] if labeled else data["metadata"]
    check((config["frame_skip"], config["roi_crop_enabled"]), (2, False), "Cấu hình")
    videos = data["videos"]
    check(len(videos), 3, "Số clip")
    for v in videos:
        check((v["frames_processed"], v["inference_count"], v["sync_playback"]), (240, 80, False), v["video_id"])
        for key, count in [("processing_fps", 240), ("inference_hz", 80)]:
            check(math.isclose(v[key], count / v["elapsed_sec"]), True, key)
    seconds = sum(v["elapsed_sec"] for v in videos)
    check((round(720 / seconds, 2), round(240 / seconds, 2)),
          (69.30, 23.10) if labeled else (72.19, 24.06), "Thông lượng bản lưu")
    print(data["metadata"]["purpose"], f"{720 / seconds:.2f} FPS, {240 / seconds:.2f} Hz")


def main():
    d = read(RUN / "system_eval_results.json")
    s = read(RUN / "synthetic_stress_test_results.json")
    rates(d, True)
    rates(s, False)
    inputs = dict(d["integrity_hashes"])
    for v in s["videos"]:
        inputs[v["video_path"]] = v["video_sha256"]
        inputs[v["roi_path"]] = v["roi_sha256"]
    check(len(inputs), 20, "Số tệp đầu vào")
    for path, digest in inputs.items():
        check(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)
    print(len(inputs), "tệp đầu vào khớp SHA-256")
    gt = read(ROOT / "configs/video_ground_truth.json")["ground_truth_items"]
    labels = {(r["video_id"], r["object_id"]): r["ground_truth_label"] for r in gt}
    check((len(labels), len(gt)), (16, 16), "Nhãn")
    a = score(d["metrics_version_a_baseline"], labels)
    b = score(d["metrics_version_b_official"], labels)
    check([key for key in b if a[key] != b[key]], [("video_test", "V1_OBJ_1")], "Đổi ROI")
    check((a["video_test", "V1_OBJ_1"][1], b["video_test", "V1_OBJ_1"][1]), ("FN", "TP"), "ROI A/B")
    for version, expected in [("metrics_version_a_baseline", 0.8571), ("metrics_version_b_official", 0.8966)]:
        for folder in [RUN, M18 / "evaluation", ROOT / "artifacts/evaluation"]:
            check(read(folder / "system_eval_results.json")[version]["f1_score"], expected, folder)
    prev = read(EVIDENCE / "21_6_4_observations.json")["rows"]
    check({(r["video_id"], r["object_id"]): (r["observed"]["matched_track_id"], r["observed"]["eval_result"])
           for r in prev}, b, "18 dòng đối chiếu 21.6.4")
    tracks = [t for v in d["videos"] for t in v["tracks"]]
    check((len(tracks), sum(t["detections"] for t in tracks), sum(t["coasted_boxes"] for t in tracks)),
          (21, 1417, 112), "Track, quan sát, hộp tạm")
    for name, value in [("tp", 13), ("fp", 2), ("fn", 1), ("tn", 2)]:
        check(d["stability_analysis"]["metric_consistency"][name + "_across_trials"], [value] * 3, name)
    for v in s["videos"]:
        check(sum(t["final_status"] == "CONFIRMED" for t in v["tracks"]), v["confirmed_tracks"], v["video_id"])
        check(len(v["unique_alerts"]), v["unique_new_alerts_after_spatial_cooldown"], v["video_id"])
    for folder, first in [(RUN, 9), (M18 / "evaluation", 9), (ROOT / "artifacts/evaluation", 10)]:
        stress = read(folder / "synthetic_stress_test_results.json")
        check({v["video_id"]: (v["confirmed_tracks"], v["unique_new_alerts_after_spatial_cooldown"])
               for v in stress["videos"]},
              {"videotest4": (first, 9), "videotest5": (5, 5), "videotest6": (12, 12)}, folder)
    for key, total, count in [("confirmed_tracks", "total_confirmed_tracks", 26),
                              ("unique_new_alerts_after_spatial_cooldown", "total_unique_alerts_after_spatial_cooldown", 26),
                              ("duplicate_alerts_suppressed_by_spatial_cooldown", "duplicate_alerts_suppressed_by_spatial_cooldown", 0)]:
        check((sum(v[key] for v in s["videos"]), s["aggregate"][total]), (count, count), key)
    with (M18 / "signs.csv").open(encoding="utf-8-sig", newline="") as stream:
        signs = list(csv.DictReader(stream))
    check(Counter(r["group"] for r in signs), dict(inside=16, outside=7, moving=1, review=5), "Nhóm M18")
    for r in signs:
        check(len(json.loads(r["alerts"])), int(r["group"] == "inside"), r["ref"])
    check({r["ref"]: (r["confirmed"], r["eligible"]) for r in signs if r["ref"] in ("03.1", "05.2")},
          {"03.1": ("4", "14"), "05.2": ("10", "14")}, "Xác nhận từ giây 3")
    soak = read(M18 / "skip11/summary.json")
    check((round(soak["frames"] / soak["elapsed_s"], 2), round(soak["steps"] / soak["elapsed_s"], 2)),
          (23.10, 1.93), "FPS và Hz M18")
    valid = read(REPORTS / "muc_13_9/validation.json")["results"]["onnx"]
    for size, percent in [("640", 58.23), ("960", 62.76)]:
        v = valid[size]
        check((v["images"], v["labels"], round(100 * v["mAP50_95"], 2)), (257, 704, percent), size)
    print("Đạt đối chiếu 21.8.4")


if __name__ == "__main__":
    main()
