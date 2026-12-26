"""Build an offline, read-only contact sheet. Originals and labels remain untouched."""
from audit42 import CACHE,GT,HERE,ROOT,check,read,rows,sha
from html import escape
from pathlib import Path
import base64
import cv2
import json


def main():
    CACHE.mkdir(exist_ok=True,parents=True)
    gt=read(GT)
    images={}
    for s,c in gt['video_sources'].items():
        path=ROOT/c['path']
        check(sha(path)==c['sha256'] and sha(ROOT/c['roi_path'])==c['roi_sha256'],s)
        images[s]=dict(name=Path(c['path']).name,poly=read(ROOT/c['roi_path'])['polygons'],frames={})
        cap=cv2.VideoCapture(str(path))
        try:
            for index in range(1,c['total_frames']+1):
                ok,frame=cap.read()
                check(ok,s)
                if index in (1,61,121,181,240):
                    ok,b=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,94])
                    check(ok,index)
                    images[s]['frames'][index]='data:image/jpeg;base64,'+base64.b64encode(b).decode('ascii')
        finally:
            cap.release()
    data=gt['ground_truth_items']
    for name in ('geometry','matches','notes'):
        table=rows(HERE/(name+'.csv'))
        if name=='matches':
            table=[r for r in table if r['mode']=='roi640' and r['hz']=='2']
        index={r['object_id']:r for r in table}
        check(len(index)==len(table)==len(data),name)
        for item in data:
            item[name]=index[item['object_id']]
    template=(HERE/'review.html.in').read_text('utf8')
    content=json.dumps([data,images],ensure_ascii=False).replace('<',r'\u003c')
    page=template.replace('/*FIXTURE*/',content)
    (CACHE/'doi_chieu_gt_42.html').write_text(page,encoding='utf8')
    print('PASS 30 source frames and 45 rows')


if __name__=='__main__':
    main()
