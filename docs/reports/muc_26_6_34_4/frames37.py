"""Extract unannotated evidence frames. Display boxes separately in the report."""
from pathlib import Path
import cv2
HERE=Path(__file__).resolve().parent
cap=cv2.VideoCapture(str(HERE.parents[2]/"data/videos/videotesst2.mp4"))
try:
    for n in range(1,62):
        ok,frame=cap.read()
        if not ok or frame.shape[:2]!=(720,1280):
            raise ValueError("Source frame unavailable")
        if n in (49,61):
            ok,data=cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,94])
            if not ok:
                raise ValueError("JPEG encoding error")
            (HERE/f"frame_{n}.jpg").write_bytes(data.tobytes())
finally:
    cap.release()