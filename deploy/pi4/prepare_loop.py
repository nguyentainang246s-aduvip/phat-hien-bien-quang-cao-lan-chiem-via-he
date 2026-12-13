"""Ghép lặp bằng FFmpeg, giữ luồng video gốc và để tệp ngoài danh mục đánh giá."""
import argparse
import math
from pathlib import Path
import subprocess
import tempfile

import cv2


def video_info(path, decode=False):
    cap = cv2.VideoCapture(str(path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"Không đọc được FPS của {path}")
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if decode:
            frames = 0
            while cap.read()[0]:
                frames += 1
        if frames <= 0:
            raise ValueError(f"Video không có khung hình: {path}")
        return fps, frames
    finally:
        cap.release()


def prepare(source, output, minutes, ffmpeg):
    if output.exists():
        raise FileExistsError(f"Đã có {output}. Hãy dùng tên mới.")
    fps, frames = video_info(source)
    total = round(minutes * 60 * fps)
    repeats = math.ceil(total / frames)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        temp = Path(tmp) / "loop.mp4"
        subprocess.run([
            ffmpeg, "-loglevel", "error", "-nostdin", "-stream_loop", str(repeats - 1),
            "-i", str(source), "-map", "0:v:0", "-c:v", "copy", "-frames:v", str(total),
            "-an", str(temp)
        ], check=True)
        measured_fps, decoded = video_info(temp, decode=True)
        if decoded != total or abs(decoded / measured_fps - minutes * 60) > 1 / fps:
            raise RuntimeError("Số khung hoặc thời lượng sau khi ghép không khớp")
        output.hardlink_to(temp)
    print(f"{output} | {decoded} khung | {measured_fps:g} FPS | {decoded/measured_fps:.2f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/videos/videotesst2.mp4"))
    parser.add_argument("--minutes", type=int, choices=range(5, 11), default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    dest = args.output or Path(f"artifacts/pi4/08_mo_phong_{args.minutes}min.mp4")
    prepare(args.source, dest, args.minutes, args.ffmpeg)
