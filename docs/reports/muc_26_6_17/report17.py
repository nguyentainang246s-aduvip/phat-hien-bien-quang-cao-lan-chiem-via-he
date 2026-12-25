"""Create a local viewer from actual inference records. Only sampled video frames are decoded."""
from pathlib import Path
import json
import os
import shutil
from collections import defaultdict
import cv2


def read(path):
    return json.loads(Path(path).read_bytes())


def render(out,gt,strict):
    from images import sc
    meta=read(out/'inputs.json')
    keys=list(meta['models'])
    result=read(out/'results.json')
    labels=read('configs/ground_truth/v1.1/labels.json')['ground_truth_items']
    panels=[]
    for im in gt['images']:
        name=im['file_name']
        anns=[t for t in gt['annotations'] if t['image_id']==im['id']]
        panels.append(dict(name=name,strict=name in strict,small=any(t['small'] for t in anns),
                           gt=[t['bbox'] for t in anns],pred={}))
    for size in (640,960):
        for k in keys:
            det=defaultdict(list)
            for p in read(out/f'{k}_{size}.json'):
                if p['score']>=.25:
                    det[p['image_id']].append(p)
            for panel,im in zip(panels,gt['images']):
                unused=list(enumerate(panel['gt']))
                boxes=[]
                for p in sorted(det[im['id']],key=lambda t:-t['score'])[:300]:
                    ov=[sc.iou(p['bbox'],b) for _,b in unused]
                    hit=unused.pop(ov.index(max(ov)))[0] if ov and max(ov)>=.5 else -1
                    boxes.append([*p['bbox'],p['score'],hit])
                panel['pred'][k+str(size)]=boxes
            for group in ('strict101','valid137'):
                ref=next(r for r in result['images'] if r['model']==k and r['size']==size and r['group']==group)
                subset=[p for p in panels if group=='valid137' or p['strict']]
                hits=[b[-1] for p in subset for b in p['pred'][k+str(size)]]
                if (len(hits)-hits.count(-1),hits.count(-1))!=(ref['tp'],ref['fp']):
                    raise ValueError('Viewer/score mismatch')
    clips={}
    for v,c in meta['cases'].items():
        if c['role']!='gt' and v!='S03':
            continue
        traces={k:read(out/k/(v+'.json'))['trace'] for k in keys}
        frames=[r['f'] for r in traces[keys[0]]]
        if not all([r['f'] for r in t]==frames for t in traces.values()):
            raise ValueError(v)
        clips[v]=dict(name=Path(c['video']).name,roi=read(c['roi'])['polygons'],traces=traces,
                      gt=[g for g in labels if g['video_id']==v])
        folder=out/'frames'/v
        folder.mkdir(parents=True,exist_ok=True)
        cap=cv2.VideoCapture(c['video'])
        try:
            for n in range(1,c['frames']+1):
                if not cap.grab():
                    raise ValueError((v,n))
                if n in frames:
                    ok,img=cap.retrieve()
                    if not ok or not cv2.imwrite(str(folder/f'{n}.jpg'),img,[cv2.IMWRITE_JPEG_QUALITY,94]):
                        raise ValueError((v,n))
        finally:
            cap.release()
    archive=read(out/'intake.json') if (out/'intake.json').exists() else None
    content=dict(keys=keys,result=result,images=panels,clips=clips,
                 training=archive['training'] if archive else None,
                 path=Path(os.path.relpath('data/datasets/v14_final/valid/images',out)).as_posix()+'/')
    (out/'data.js').write_text('const bench='+json.dumps(content,allow_nan=False,separators=(',',':'))+';\n',encoding='utf8')
    shutil.copyfile(Path(__file__).with_name('viewer.html'),out/'index.html')
