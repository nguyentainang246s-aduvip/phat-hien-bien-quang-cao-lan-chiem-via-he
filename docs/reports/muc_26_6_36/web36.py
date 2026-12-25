"""Real MJPEG handler and six-video batch. No listening socket or production database."""
import json
import uuid
from unittest.mock import Mock

from monitor36 import HERE, ROOT, load_settings, cv2, torch, check
from monitor26 import ViolationDatabase
from dashboard import web_app as web
from utils.config_loader import with_overrides


def main():
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    work = ROOT / "artifacts/runs/sweep_26_6_36" / ("web_" + uuid.uuid4().hex)
    work.mkdir(parents=True)
    db = web.db = ViolationDatabase(str(work / "demo.db"))
    cfg = with_overrides(load_settings(), skip_frames=11, roi_crop=True,
                         db=str(work / "demo.db"), evidence_dir=str(work / "evidence"))
    name = "gemini_generated_video_144e1ad8.mp4"
    handler = Mock()
    sent = 0

    def send(chunk):
        nonlocal sent
        if sent == 240:
            raise BrokenPipeError
        check(b"Content-Type: image/jpeg" in chunk and chunk.endswith(b"\xff\xd9\r\n"), "JPEG")
        sent += 1

    handler.wfile.write.side_effect = send
    web.DashboardHandler.stream_ai_video(handler, name, 36, session_id="test36", cfg=cfg)
    stats = web._stream_snapshot(name, web._player_tab_key("test36"))
    handler.send_response.assert_called_once_with(200)
    check(sent == 240 and not stats["video_error"] and stats["roi_crop_active"], stats)
    check(stats["saved_new_count"] > 0 and not stats["save_error_count"], stats)
    for i in range(1, stats["saved_new_count"]+1):
        check(db.verify_evidence_integrity(i)["valid"], i)
    print("MJPEG", sent, stats["saved_new_count"], flush=True)
    web.EVAL_RUNS = work.relative_to(ROOT) / "evaluation"
    web.EVAL_SNAPSHOT = work / "absent"
    web._eval_worker_func("batch", "")
    check(web._EVAL_STATE["status"] == "completed", web._EVAL_STATE.get("error"))
    res = web.latest_batch_result(cfg=load_settings())
    check(res and res["metadata"]["detector_label"] == "YOLO11n · v15_1_final", "batch")
    counts = res["stability_analysis"]["metric_consistency"]
    check(counts["tp_across_trials"] == [38]*3 and counts["fn_across_trials"] == [5]*3
          and counts["fp_across_trials"] == [0]*3 and counts["tn_across_trials"] == [2]*3, counts)
    proof = dict(work=work.relative_to(ROOT).as_posix(), mjpeg=sent, roi_crop=stats["roi_crop_active"],
                 saved=stats["saved_new_count"], detector=res["metadata"]["detector_label"], batch=counts)
    (HERE / "web.json").write_text(json.dumps(proof, indent=2, ensure_ascii=False), encoding="utf8")
    print("OK", proof)


if __name__ == "__main__":
    main()
