"""Ghép 60 bản sao không mã hóa lại, so từng khung BGR với clip 01."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import cv2

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
VIDEO = "08_thu_ben_cpu_10_phut.mp4"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n",encoding="utf8")


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def source():
    ref = json.loads(read(HERE.parent/"muc_14/monitor.json"))
    c = ref["inputs"][0]
    check(ref["source_type"]=="AI_GENERATED" and c["scene"]==1, "Cần clip 01 mô phỏng")
    check(sha(c["video"])==c["sha"] and sha(c["roi"])==c["roi_sha"], "Video hoặc ROI đã đổi")
    check((c["frames"],c["fps"],c["width"],c["height"])==(240,24,1280,720),"Thông số nguồn đã đổi")
    return c


def decoded(path, reference=None):
    cap = cv2.VideoCapture(str(path))
    hashes = []
    count = 0
    try:
        check(cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-24)<1e-5,"Sai FPS")
        while True:
            ok,frame = cap.read()
            if not ok:
                break
            check(frame.shape==(720,1280,3),"Sai độ phân giải")
            check(abs(cap.get(cv2.CAP_PROP_POS_MSEC)-count*1000/24)<0.1, f"Sai thời gian ở khung {count+1}")
            code = hashlib.sha256(frame).digest()
            if reference is not None:
                check(code==reference[count%240],f"Sai khung {count+1}")
            else:
                hashes.append(code)
            count += 1
    finally:
        cap.release()
    check(count == (14400 if reference is not None else 240),f"Số khung {count}")
    return hashes


def main(out):
    check(Path.cwd().resolve()==ROOT,"Chạy từ gốc dự án")
    c = source()
    out.mkdir(parents=True,exist_ok=True)
    path = out/VIDEO
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    version = subprocess.check_output([exe,"-version"],text=True).splitlines()[0]
    # Gán rõ 10 s cho từng đoạn, tránh trùng timestamp cuối/đầu đoạn H.264.
    manifest = out/"segments.ffconcat"
    manifest.write_text("ffconcat version 1.0\n"+("file '"+Path(c["video"]).resolve().as_posix().replace(
        "'", "'\\''")+"'\nduration 10.000\n")*60, encoding="utf8")
    args = ["-nostdin","-hide_banner","-loglevel","error","-n","-f","concat","-safe","0",
            "-i",manifest.name,"-map","0:v:0","-an","-c:v","copy","-frames:v","14400"]
    subprocess.run([exe,*args,path.name],cwd=out,check=True)
    print("Đã ghép",path.name,path.stat().st_size,flush=True)
    reference = decoded(c["video"])
    decoded(path,reference)
    meta = dict(source=c,source_type="AI_GENERATED_LOOP",ffmpeg=version,args=args+[path.name],
                file=path.name,bytes=path.stat().st_size,sha256=sha(path),copies=60,fps=24,
                frames=14400,duration_s=600,bgr_sha256_matches=14400,
                original_frame_hashes_sha256=hashlib.sha256(b"".join(reference)).hexdigest())
    save(out/"input.json",meta)
    print("OK 14400/14400", meta["sha256"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    main(parser.parse_args().out.resolve())
