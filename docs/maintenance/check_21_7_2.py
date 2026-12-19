"""Chạy ROI Studio và luồng ONNX trong bản sao tạm, quan sát đầu vào thật của AI."""
import argparse
from contextlib import chdir
from copy import deepcopy
import json
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reports/muc_21_3"))
from check_modes import stage, sha, VIDEO, ROI


def run(work, out):
    sys.path.insert(0, str(work / "src"))
    from dashboard import web_app as web
    from roi.source import FileROI
    from tracking.tracker import ObjectTracker
    from tracking.verifier import TemporalVerifier

    web.DB_PATH = "data/trial.db"
    web.db = web.ViolationDatabase(web.DB_PATH)
    web._dashboard_cfg = web.with_overrides(web.load_settings(), db=web.DB_PATH, evidence_dir="ev",
                                           skip_frames=11, roi_crop=True)
    assert web.resolve_model_path(web._dashboard_cfg).endswith(".onnx")
    password = secrets.token_urlsafe(24)
    assert web.db.create_user("thu_roi", "Quản trị thử", "admin", password)[0]
    reference = sha(work / ROI)
    detected, verified = [], []
    track, verify = ObjectTracker.track, TemporalVerifier.process_frame

    def observe_track(self, frame, *args, **kwargs):
        polygons = deepcopy(kwargs["roi_polygons"])
        result = track(self, frame, *args, **kwargs)
        detected.append((polygons, self.last_roi_crop))
        return result

    def observe_verify(self, objects, checker, polygons, *args, **kwargs):
        verified.append(deepcopy(polygons))
        return verify(self, objects, checker, polygons, *args, **kwargs)

    with web.ThreadingHTTPServer(("127.0.0.1", 0), web.DashboardHandler) as server, \
            patch.object(ObjectTracker, "track", observe_track), \
            patch.object(TemporalVerifier, "process_frame", observe_verify):
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run(["node", str(HERE / "check_21_7_2.cjs"), str(server.server_port),
                            str(out), Path(VIDEO).name], input=password, text=True, check=True, timeout=150)
        finally:
            server.shutdown()
            thread.join()
            for _ in range(200):
                with web._STREAM_LOCK:
                    if not web._ACTIVE_STREAM_TOKENS:
                        break
                time.sleep(.05)
            else:
                raise RuntimeError("Luồng chưa dừng")

    report = json.loads((out / "browser.json").read_text(encoding="utf8"))
    source = FileROI.open(VIDEO)
    saved = source.load()
    assert sha(source.local) == report["revision"]
    assert saved.polygons == report["polygons"] and sha(work / ROI) == reference
    assert detected and len(detected) == len(verified)
    for (regions, crop), checked in zip(detected, verified):
        assert regions == checked == saved.polygons
        assert crop and all(crop[0] <= x < crop[2] and crop[1] <= y < crop[3]
                            for polygon in regions for x, y in polygon)
    logs = [entry for entry in web.db.get_audit_logs() if entry["action"] == "ROI_SAVE"]
    assert len(logs) == 1
    report.update(onnx_sha256=sha(work / "models/best.onnx"), reference_sha256_unchanged=reference,
                  verified_inferences=len(verified), crop_xyxy=detected[0][1], roi_save_logs=len(logs))
    (out / "result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("ROI khớp qua", len(verified), "lần suy luận, crop", detected[0][1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    output = parser.parse_args().out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        stage(directory)
        with chdir(directory):
            run(directory, output)
