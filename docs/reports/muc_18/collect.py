"""Tổng hợp các phép đo độc lập. Không đọc DB người dùng hoặc ghi đè báo cáo gốc."""
import argparse
from contextlib import closing
import csv
from pathlib import Path
import sqlite3

from snapshot import HERE, read, save, sha


def demo(folder):
    db = folder / "artifacts/demo18/case.db"
    records = []
    images = set()
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        for vid, state, raw, crop, full, expected in conn.execute(
                "SELECT id,status,raw_image_path,crop_image_path,full_image_path,evidence_sha256 "
                "FROM violations ORDER BY id"):
            assert state == "pending" and sha(folder / full) == expected
            layers = {}
            for name, layer in zip((raw, crop, full), ("raw", "crops", "records")):
                image = (folder / name).resolve()
                assert image.is_relative_to(folder / "artifacts/demo18/ev" / layer)
                assert image.read_bytes().startswith(b"\xff\xd8")
                layers[layer] = sha(image)
                images.add(image)
            records.append({"id": vid, "status": state, "sha256": layers})
    assert len(records) == 4 and len(images) == 12
    assert images == set((folder / "artifacts/demo18/ev").rglob("*.jpg"))
    return dict(scene="01", profile="--edge-roi", pending=4, images=12, verified_records=4, records=records)


def rescore(out, monitor):
    from collections import Counter
    import sys
    sys.path.insert(0, str(HERE.parent / "muc_16"))
    from edge_eval import check_evidence, counts, csv_file, score_clip

    folder = out / "preset/edge"
    signs, events = [], []
    for case in monitor["inputs"]:
        key = f"{case['scene']:02d}_B"
        result = monitor["runs"]["edge/" + key]
        path = folder / "traces" / (key + ".json")
        assert sha(path) == result["trace_sha256"]
        trace = read(path)
        assert [step["f"] for step in trace] == list(range(1, case["frames"] + 1, 12))
        positions, alerts = score_clip(case, "edge", trace, result)
        signs.extend(positions)
        events.extend(alerts)
    images = check_evidence(folder, "B", monitor["inputs"], events)
    for name, data in (("signs", signs), ("alerts", events), ("images", images)):
        csv_file(out / (name + ".csv"), data)
    small = [t for t in signs if t["small"]]
    return dict(groups=Counter(t["group"] for t in signs), alerts=len(events), images=len(images),
                small=[t["ref"] for t in small], **counts(signs, events),
                **{k: sum(t[k] for t in small) for k in ("confirmed", "eligible", "absent", "drops")})


def collect(out):
    pkg = out / "package"
    save(out / "demo.json", demo(pkg))
    root = pkg / "artifacts/evaluation"
    labeled = read(root / "system_eval_results.json")
    stress = read(root / "synthetic_stress_test_results.json")
    files = read(out / "baseline.json")
    for key, expected in labeled["integrity_hashes"].items():
        assert files[key] == expected, key
    for result in (labeled, stress):
        assert result["metadata"]["source_type"] == "AI_GENERATED" and not result["metadata"]["field_recording"]
        for video in result["videos"]:
            assert files[video["video_path"]] == video["video_sha256"]
            assert files[video.get("roi_path") or video["roi_config_path"]] == video["roi_sha256"]
    assert not stress["metadata"]["ground_truth_used"]
    assert labeled["configuration"]["frame_skip"] == stress["metadata"]["frame_skip"] == 2
    official = labeled["metrics_version_b_official"]
    a = labeled["metrics_version_a_baseline"]
    agg = stress["aggregate"]
    check = read(out / "preset/check.json")
    monitor = read(out / "preset/monitor.json")
    prev = HERE.parent / "muc_17"
    reference = read(prev / "preset/monitor.json")
    assert monitor["inputs"] == reference["inputs"] and monitor["sha256"] == reference["sha256"]
    for key, item in monitor["runs"].items():
        for field in ("trace_sha256", "deliveries", "frames", "steps", "crop"):
            assert reference["runs"][key][field] == item[field], (key, field)
    assert check["equal_traces"] == len(monitor["runs"]) == 7
    metrics = read(prev / "clips/metrics.json")
    edge = rescore(out, monitor)
    assert edge == metrics["edge"]
    assert check["alerts"] == edge["alerts"] and check["images"] == edge["images"]
    night = read(prev / "night.json")
    validation = read(HERE.parent / "muc_13_9/validation.json")
    assert files["models/best.onnx"] == validation["manifest"]["models"]["onnx"]
    valid = validation["results"]["onnx"]
    soak = read(out / "skip11/summary.json")
    run = read(out / "skip11/run.json")
    review = read(out / "review.json")
    assert soak["audit"]["expected_once"] and review["original_pending"] == soak["new"]
    assert run["source_sha"] == read(HERE.parent / "muc_16/skip11/run.json")["source_sha"]
    assert all(files[k] == v for k, v in run["sha256"].items() if not k.startswith("docs/"))
    groups = edge["groups"]
    save(out / "evaluation.json", dict(
        source_type="AI_GENERATED", protocol=labeled["metadata"]["scoring_protocol"],
        raw_sha256={p.name: sha(p) for p in sorted(root.glob("*.json"))},
        configuration=labeled["configuration"], roi_b=official, roi_a_f1=a["f1_score"],
        stability=labeled["stability_analysis"]["metric_consistency"], stress=agg,
        edge_replay=check, edge=edge, night_reference_m17={
            name: {k: night[name][k] for k in ("confirmed", "eligible", "drops")}
            for name in ("before", "recovery")},
        edge_files={k: v["trace_sha256"] for k, v in monitor["runs"].items()},
        valid_reference_m13_9={res: {k: valid[res][k] for k in ("images", "labels", "mAP50_95")}
                               for res in ("640", "960")}))
    with (out / "so_lieu.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Nhóm", "Chỉ số", "Giá trị", "Đơn vị", "Mẫu số hoặc phạm vi", "Nguồn"])
        def row(group, metric, value, unit, scope, source="evaluation.json"):
            writer.writerow([group, metric, value, unit, scope, source])

        for res in ("640", "960"):
            row("Ảnh tĩnh · kế thừa 13.9", f"ONNX mAP50–95 ở {res} px",
                round(valid[res]["mAP50_95"] * 100, 2), "%", "257 ảnh valid v13_7 · 704 hộp")
        for key, name in (("true_positives", "TP"), ("false_positives", "FP"),
                          ("false_negatives", "FN"), ("true_negatives", "TN")):
            row("3 clip có nhãn · ROI B", name, official[key], "dòng chấm", "16 nhãn và 2 cảnh báo chưa ghép")
        for key, name in (("precision", "Precision"), ("recall", "Recall"), ("f1_score", "F1")):
            row("3 clip có nhãn · ROI B", name, round(official[key] * 100, 2), "%", "30 giây · toàn khung · skip 2")
        row("3 clip có nhãn · ROI A", "F1", round(a["f1_score"] * 100, 2), "%", "Cùng ba clip · thay ROI clip 1")
        row("3 clip thử tải", "Sau chống trùng", agg["total_unique_alerts_after_spatial_cooldown"],
            "cảnh báo", "30 giây · không nhãn")
        row("7 clip · Edge ROI", "Vị trí được báo đúng", edge["tp"], "vị trí", groups["inside"])
        row("7 clip · Edge ROI", "Cảnh báo đối chứng", edge["fp"], "cảnh báo", groups["outside"] + groups["moving"])
        row("7 clip · Edge ROI", "Để riêng", groups["review"], "vị trí", "Chưa chắc nhãn")
        row("7 clip · Edge ROI", "Ảnh đã kiểm tra", check["images"], "JPEG", "16 hồ sơ")
        row("7 clip · Edge ROI", "Biển nhỏ được xác nhận", edge["confirmed"], "lượt", edge["eligible"])
        row("7 clip · Edge ROI", "Biển đêm 05.2 sau mốc 3 giây", night["recovery"]["confirmed"],
            "lượt", night["recovery"]["eligible"])
        for key, name, unit in (("frames", "Khung nguồn", "khung"), ("steps", "Suy luận", "lượt"),
                                ("elapsed_s", "Thời gian xử lý", "giây"), ("fps", "Tốc độ đọc", "khung/s"),
                                ("ai_hz", "Tốc độ AI", "lượt/s"), ("cpu_pct", "CPU tiến trình", "% máy"),
                                ("new", "Ghi mới", "hồ sơ"), ("duplicate", "Bỏ qua trùng", "hồ sơ"),
                                ("failed", "Ghi lỗi", "hồ sơ")):
            row("Thử bền · Edge ROI", name, round(soak[key], 2), unit, "Cảnh 01 × 60", "skip11/summary.json")
        for key, name in (("sample_max", "RSS cao nhất khi lấy mẫu"), ("delta", "Chênh lệch RSS trung vị")):
            row("Thử bền · Edge ROI", name, round(soak["rss"][key], 2), "MiB",
                "60 lần lấy mẫu" if key == "sample_max" else "Phút 10 trừ phút 2", "skip11/summary.json")
        row("Duyệt hồ sơ", "Ảnh có lớp phủ khớp SHA-256", review["verified"], "ảnh", "4 hồ sơ", "review.json")
        row("Duyệt hồ sơ", "Thay đổi có nhật ký", len(review["audit"]), "thao tác", "Bản sao thử", "review.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    if not __debug__:
        parser.error("Không dùng -O")
    collect(parser.parse_args().out.resolve())
