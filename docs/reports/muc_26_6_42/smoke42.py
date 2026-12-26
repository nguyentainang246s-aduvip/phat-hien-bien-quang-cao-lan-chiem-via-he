"""Exercise the background CLI on a uniform test signal, never on unreviewed CCTV."""
from audit42 import CACHE, HERE, ROOT, sys, read, json, check
from tempfile import TemporaryDirectory
import subprocess
import cv2
import numpy as np


def main():
    CACHE.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=CACHE) as temp:
        from pathlib import Path
        folder=Path(temp)
        path=folder/'synthetic.mp4'
        out=folder/'result.json'
        meta=folder/'review.json'
        roi=ROOT/'configs/roi_video_test_version_b.json'
        writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),24,(1280,720))
        check(writer.isOpened(),'encoder unavailable')
        frame=np.full((720,1280,3),100,np.uint8)
        try:
            for _ in range(240):
                writer.write(frame)
        finally:
            writer.release()
        def cli(cmd,*args):
            return subprocess.run([sys.executable,'-B',str(HERE/'background42.py'),cmd,str(path),
                                   str(roi),str(meta),*args],capture_output=True,encoding='utf8',errors='replace')
        prep=cli('prepare')
        check(prep.returncode==0,prep.stderr)
        refuse=cli('score','--out',str(out))
        check(refuse.returncode!=0 and 'review required' in refuse.stderr and not out.exists(),refuse.stderr)
        # Construction proves emptiness of this test signal. No human review implied.
        meta.write_text(json.dumps(dict(read(meta),reviewed_empty=True,reviewer='synthetic_fixture')),encoding='utf8')
        result=cli('score','--out',str(out),'--recheck')
        check(result.returncode==0,result.stderr[-1500:])
        data=read(out)
        check(data['metrics']['false_alerts']==0 and data['inference_count']==20 and
              data['metrics']['seconds']==10 and not data['events'],data)
        print('PASS synthetic only: pending review rejected, 240 frames, 20 inferences, 0 events')


if __name__=='__main__':
    main()
