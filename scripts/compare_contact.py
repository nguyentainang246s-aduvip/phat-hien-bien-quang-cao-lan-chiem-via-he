"""22.4.4 · Compare checker-only contact rules on identical observed tracks."""
import argparse
from contextlib import redirect_stdout
import csv
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluation.evaluate_videos import evaluate_single_video
from evaluation.scoring import compute_metrics_from_ground_truth, export_metrics, SCORING_PROTOCOL
from frozen_gt import LABEL_FILE, reference
from roi.geometry import region, ground_contact
from tracking.verifier import TemporalVerifier, TrackState
from utils.config_loader import build_verifier_from_settings, load_settings
from video_catalog import sha256
from violation.checker import ViolationChecker

BASE = Path("artifacts/evaluation/gt_v1_1/scale")


def replay_inputs(hashes):
    """Keep the source used for the timed run, even after the CLI metadata fix."""
    key = "src/evaluation/compare_settings.py"
    archived = BASE.parent / "compare_settings_at_capture.py.txt"
    if key in hashes and sha256(key) != hashes[key] and sha256(archived) == hashes[key]:
        fixed = archived.read_bytes().replace(b'else "1.0",', b'else VERSION,').replace(
            b'from frozen_gt import LABEL_FILE, reference', b'from frozen_gt import LABEL_FILE, VERSION, reference')
        if Path(key).read_bytes() != fixed:
            raise ValueError("Mã so sánh đã đổi ngoài phần phiên bản GT")
        hashes = dict(hashes)
        hashes[archived.as_posix()] = hashes[key]
        hashes[key] = sha256(key)
    return hashes


class StrictContact(ViolationChecker):
    """Apply extra conditions per polygon before check_multi selects a region."""
    def __init__(self, rule):
        super().__init__(base_margin=0)
        self.rule = rule

    def check(self, box, polygon_points):
        result = super().check(box, polygon_points)
        if result["is_violation"]:
            points = result["points_inside"]
            valid = {"center": points["center"], "two": sum(points.values()) >= 2,
                     "all": all(points.values())}[self.rule]
            if not valid:
                result.update(is_violation=False, is_base_inside=False, status_text="Không đạt quy tắc thử")
        return result


def checkers():
    return {"default": ViolationChecker(), "any0": ViolationChecker(base_margin=0),
            **{rule+"0": StrictContact(rule) for rule in ("center", "two", "all")},
            **{f"overlap{pct}": ViolationChecker(threshold=pct/100) for pct in (50, 70, 75, 80)}}


def replay(sequence, times, polygons, checker, cfg):
    """Use the same verifier for each arm, starting from a fresh state on each clip."""
    if len(sequence) != len(times):
        raise ValueError("Thiếu mốc thời gian hoặc lượt quan sát")
    stride = cfg["performance"]["frame_skip"] + 1
    verifier = build_verifier_from_settings(cfg, source_fps=24 / stride)
    rank = {TrackState.NORMAL: 0, TrackState.SUSPECTED: 1, TrackState.CONFIRMED: 2}
    statuses, alerts = {}, []
    for index, (objects, timestamp) in enumerate(zip(sequence, times)):
        for obj in verifier.process_frame(objects, checker, polygons, current_timestamp=timestamp):
            tid = obj["track_id"]
            if tid <= 0 or obj.get("is_coasted"):
                continue
            state = obj["temporal_status"]
            if tid not in statuses or rank[state] > rank[statuses[tid]]:
                statuses[tid] = state
            if obj["is_new_alert"]:
                alerts.append(dict(frame=index*stride+1, track_id=tid, box=list(obj["box"])))
    return statuses, alerts


def capture(video, cfg):
    sequence, diag = [], {}
    process = TemporalVerifier.process_frame

    def record(self, objects, checker, polygons, **kwargs):
        sequence.append([obj.copy() for obj in objects])
        return process(self, objects, checker, polygons, **kwargs)

    with patch.object(TemporalVerifier, "process_frame", record), redirect_stdout(io.StringIO()):
        result = evaluate_single_video(video["video_path"], video["roi_path"], cfg=cfg,
                                       crop_dir=None, diagnostics=diag)
    if (len(sequence) != 80 or result["total_frames"] != 240 or diag["roi_crop_count"]
            or not diag["multiscale_active_at_end"] or result["configuration"]["frame_skip"] != 2):
        raise ValueError("Sai số lượt suy luận, số khung hoặc chế độ xử lý ảnh")
    roi = json.loads(Path(video["roi_path"]).read_text("utf-8-sig"))
    polygons = roi.get("polygons") or [roi["polygon_points"]]
    return result, sequence, polygons, diag["alerts"]


def probe(sequence, polygons, policies):
    rows = []
    for index, objects in enumerate(sequence):
        target = next((o for o in objects if o["track_id"] == 11 and not o.get("is_coasted")), None)
        if not target:
            continue
        box = target["box"]
        spatial = policies["default"].check_multi(box, polygons)
        roi = spatial["sidewalk_index"]
        contour = region(polygons[roi-1])[1]
        points, _ = ground_contact(box, contour, 0)
        distances = [round(cv2.pointPolygonTest(contour, pt, True), 4) for pt in points]
        rows.append(dict(frame=1+index*3, box=list(box), confidence=target["conf"], roi=roi,
                         overlap_pct=spatial["overlap_pct"], left_px=distances[0],
                         center_px=distances[1], right_px=distances[2],
                         **{k: c.check_multi(box, polygons)["is_violation"] for k, c in policies.items()}))
    return rows


def table(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(folder):
    videos, _ = reference()
    cfg = load_settings()
    policies = checkers()
    prior = json.loads((BASE/"round_1.json").read_text("utf-8"))["default"]
    hashes = json.loads((BASE/"summary.json").read_text("utf-8"))["sha256"]
    hashes = replay_inputs({p: h for p, h in hashes.items() if not p.startswith("scripts/")})
    if any(sha256(p) != h for p, h in hashes.items()):
        raise ValueError("Đầu vào khác mục 22.4.3")
    for path in ("scripts/compare_contact.py", "src/roi/geometry.py", "src/violation/checker.py",
                 (BASE/"round_1.json").as_posix()):
        hashes[path] = sha256(path)
    if folder.exists():
        raise FileExistsError(folder)
    by_policy = {k: {} for k in policies}
    alerts = {k: {} for k in policies}
    t11 = []
    for video in videos:
        vid = video["video_id"]
        print(vid, flush=True)
        result, sequence, polygons, actual = capture(video, cfg)
        if vid == "videotest6":
            t11 = probe(sequence, polygons, policies)
        tracks = result["tracks"]
        for name, checker in policies.items():
            states, events = replay(sequence, result["inference_times"], polygons, checker, cfg)
            if states.keys() != tracks.keys():
                raise ValueError(f"Khác tập track trong {vid}")
            if name == "default":
                old = next(v for v in prior["clips"] if v["video_id"] == vid)
                if (events != actual or events != old["alerts"] or
                        any(states[t] != v["final_status"] for t, v in tracks.items())):
                    raise ValueError(f"Không tái hiện được đối chứng ở {vid}")
            by_policy[name][vid] = dict(result, tracks={
                t: dict(v, final_status=states[t]) for t, v in tracks.items()
            })
            alerts[name][vid] = events

    report = dict(scoring_protocol=SCORING_PROTOCOL, source="AI_GENERATED", sha256=hashes, profiles={})
    summary, rows = [], []
    for name, results in by_policy.items():
        scores = export_metrics(compute_metrics_from_ground_truth(results, LABEL_FILE))
        items = scores.pop("item_evaluations")
        if name == "default":
            old = prior["metrics"]["rows"]
            if [{k: r[k] for k in old[0]} for r in items] != old:
                raise ValueError("Khác bảng chấm gốc")
            baseline = {(r["video_id"], r["object_id"]): r["eval_result"] for r in items}
        lost = [r["object_id"] for r in items if r["eval_result"] == "FN" and
                baseline.get((r["video_id"], r["object_id"])) == "TP"]
        for r in items:
            rows.append(dict(policy=name, **{k: r[k] for k in (
                "video_id", "object_id", "matched_track_id", "gt_label", "system_status", "eval_result")}))
        summary.append(dict(policy=name, t11_samples=sum(t[name] for t in t11),
                            t11_alert=any(a["track_id"] == 11 for a in alerts[name]["videotest6"]),
                            **{k: scores[k] for k in ("true_positives", "false_positives", "false_negatives",
                                                       "true_negatives", "precision", "recall", "f1_score")},
                            lost_tp=" ".join(lost)))
        report["profiles"][name] = dict(metrics=scores, alerts=alerts[name], lost_tp=lost)
    if not t11 or any(sha256(p) != h for p, h in hashes.items()):
        raise ValueError("Thiếu T11 hoặc thay đổi dữ liệu khi đo")
    folder.mkdir(exist_ok=False, parents=True)
    table(folder/"t11.csv", t11)
    table(folder/"summary.csv", summary)
    table(folder/"objects.csv", rows)
    with (folder/"results.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, allow_nan=False, ensure_ascii=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
