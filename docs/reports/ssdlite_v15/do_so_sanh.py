"""Run frozen detector-only benchmark on the team's Pi, then archive the measurements."""
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

def run():
    root = Path(__file__).resolve().parent
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out = root/("do_anh_"+stamp)
    out_log = root/(out.name+".log")
    command = [sys.executable, "-B", str(root/"bench.py")]
    done = False
    try:
        with out_log.open("x",encoding="utf8") as log:
            for args in (["--require-pi4","--threads","4","--out",str(out)], ["--verify",str(out)]):
                proc = subprocess.Popen(command+args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True,encoding="utf8",errors="replace",cwd=root)
                try:
                    for line in proc.stdout:
                        print(line,end="",flush=True)
                        log.write(line)
                    if proc.wait():
                        raise SystemExit(proc.returncode)
                except BaseException:
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait()
                    raise
        done = True
    finally:
        archive = root/(("OK_" if done else "LOI_")+stamp+".zip")
        with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
            for path in out.glob("*"):
                if path.is_file():
                    z.write(path, out.name+"/"+path.name)
            if out_log.is_file():
                z.write(out_log,out_log.name)
        print("Kết quả:",archive,flush=True)


if __name__ == "__main__":
    run()
