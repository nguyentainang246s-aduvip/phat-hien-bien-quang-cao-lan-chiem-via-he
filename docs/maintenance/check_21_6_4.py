"""Đối chứng A04. Chạy từ thư mục dự án, truyền tên JSON mới để giữ nguyên số liệu cũ."""
import json
import sys
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from evaluation import evaluate_videos as ev
from tracking.verifier import TemporalVerifier


def compare_clip(video):
    # Ghi một lần ở đầu ra verifier, dựng lại lịch sử gồm cả hộp tạm như trước A04.
    history = defaultdict(list)
    original = TemporalVerifier.process_frame
    diagnostics = {}
    calls = 0

    def record(self, *args, **kwargs):
        nonlocal calls
        frame = 1 + calls * 3
        calls += 1
        objects = original(self, *args, **kwargs)
        for obj in objects:
            if obj["track_id"] > 0:
                history[obj["track_id"]].append((
                    frame, list(map(int, obj["box"])), obj["conf"],
                    obj["spatial_res"]["overlap_ratio"] * 100, obj.get("is_coasted", False),
                ))
        return objects

    with patch.object(TemporalVerifier, "process_frame", record):
        result = ev.evaluate_single_video(video["video_path"], video["roi_path"], frame_skip=2,
                                          crop_dir=None, diagnostics=diagnostics)
    cfg = result["configuration"]
    assert cfg["model"].endswith(".onnx") and not cfg["roi_crop_enabled"]
    assert calls == result["inference_count"] == 80
    assert history.keys() == result["tracks"].keys()
    old_tracks, changes = {}, []
    for tid, samples in sorted(history.items()):
        track = result["tracks"][tid]
        seen = [s for s in samples if not s[4]]
        assert [s[1] for s in seen] == track["boxes"]
        assert [s[2] for s in seen] == track["conf_list"]
        assert [s[3] for s in seen] == track["overlap_list"]
        assert (track["first_frame"], track["last_frame"]) == (seen[0][0], seen[-1][0])
        assert track["total_detections"] == len(seen)
        assert track["coasted_boxes"] == len(samples) - len(seen)
        old_tracks[tid] = dict(track, first_frame=samples[0][0], last_frame=samples[-1][0],
                               total_detections=len(samples), boxes=[s[1] for s in samples],
                               conf_list=[s[2] for s in samples], overlap_list=[s[3] for s in samples])
        if len(seen) != len(samples):
            changes.append(dict(track_id=tid, observed=len(seen), coasted=len(samples)-len(seen),
                                previous_end=samples[-1][0], observed_end=seen[-1][0]))
    summary = dict(video_sha256=video["sha256"], roi_sha256=result["roi_sha256"],
                   frames=result["total_frames"], calls=calls, scales=diagnostics["tracker_imgsz_counts"],
                   observed=result["observed_boxes"], coasted=result["coasted_boxes"], affected_tracks=changes)
    return result, dict(result, tracks=old_tracks), summary


def compare():
    current, previous, clips = {}, {}, {}
    for video in ev.verified_group(ev.LABELED, ev.GROUND_TRUTH_FILE):
        vid = video["video_id"]
        current[vid], previous[vid], clips[vid] = compare_clip(video)
    old, new = [ev.compute_metrics_from_ground_truth(r, ev.GROUND_TRUTH_FILE) for r in (previous, current)]
    keys = ("matched_track_id", "eval_result", "system_status", "match_score", "spatial_iou",
            "temporal_iou", "total_detections", "avg_conf", "avg_overlap")

    def index(metrics):
        return {(r["video_id"], r["object_id"]): {k: r[k] for k in keys}
                for r in metrics.pop("item_evaluations")}

    before, after = index(old), index(new)
    rows = [dict(video_id=v, object_id=o, previous=before.get((v, o)), observed=after.get((v, o)))
            for v, o in sorted(before.keys() | after.keys())]
    first = next(iter(current.values()))
    files = ["configs/settings.yaml", ev.GROUND_TRUTH_FILE, first["configuration"]["model"],
             "src/evaluation/evaluate_videos.py", "src/evaluation/observations.py", "src/evaluation/scoring.py"]
    return dict(source_type="AI_GENERATED", observation_protocol=first["observation_protocol"],
                configuration=first["configuration"], sha256={p: ev.compute_file_sha256(p) for p in files},
                clips=clips, previous=old, observed=new, rows=rows)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    if output.exists() or output.suffix.lower() != ".json":
        raise SystemExit("Cần đường dẫn JSON mới")
    report = compare()
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(report["clips"], report["observed"])
