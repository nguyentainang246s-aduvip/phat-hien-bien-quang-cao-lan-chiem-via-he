"""Consume one complete MJPEG pass per mode, with no persistent web records."""
import json
from unittest.mock import Mock
import numpy as np
from monitor39 import HERE, check, cv2, torch, load_settings
from dashboard import web_app as web


def stream(enabled):
    name = "video test.mp4"
    cfg = web.player_settings(load_settings(), {"roi_crop":["0"],"roi_recheck":[str(int(enabled))],"skip":["11"]})
    handler = Mock()
    frames = 0

    def receive(chunk):
        nonlocal frames
        if frames >= 240:
            raise BrokenPipeError("one video cycle complete")
        header, content = chunk.split(b"\r\n\r\n",1)
        check(b"image/jpeg" in header and content.endswith(b"\r\n"),"MJPEG")
        image = cv2.imdecode(np.frombuffer(content[:-2],dtype=np.uint8),cv2.IMREAD_COLOR)
        check(image is not None and image.shape[:2]==(540,960),"JPEG")
        frames += 1

    handler.wfile.write.side_effect = receive
    sid = "test39"+str(int(enabled))
    web.DashboardHandler.stream_ai_video(handler,name,1,session_id=sid,cfg=cfg,
                                        overlay=True,save_evidence=False)
    handler.send_response.assert_called_once_with(200)
    handler.send_error.assert_not_called()
    info = web._stream_snapshot(name,web._player_tab_key(sid))
    check(frames==240 and not info["video_error"] and not info["roi_recheck_failed"],info)
    check(info["roi_recheck_active"]==enabled and info["saved_new_count"]==0,info)
    check(info["violations_count"]==(5 if enabled else 4) and info["roi_recheck_calls"]==(2 if enabled else 0),info)
    return dict(video=name, jpeg=frames, enabled=enabled, calls=info["roi_recheck_calls"],
                alerts=info["violations_count"], saved=info["saved_new_count"])


if __name__=="__main__":
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    result = [stream(True),stream(False)]
    (HERE/"dashboard.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result)