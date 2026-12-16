"""Trang xem cục bộ. Chạy từ gốc dự án sau measure.py."""
from pathlib import Path
import json
import base64

from measure import OUT, allocate, position
from run_ab import cv2, read, digest

q = json.loads(read(OUT/'ket_qua.json'))
summary = json.loads(read(OUT/'run_summary.json'))
titles = ['Ban ngày', 'Mang biển', 'Che khuất', 'Ngoài vùng', 'Ban đêm', 'Nắng gắt', 'Đông xe']
scenes = []
for s in summary['inputs']:
    n = s['scene']
    key = f'{n:02d}'
    assert digest(s['video']) == s['sha'] and digest(s['roi']) == s['roi_sha']
    ts = [t for t in q['targets'] if t['key'].startswith(key+'.')]
    logs = {m:json.loads(read(OUT/'runs'/f'{key}_{m}.json')) for m in 'AB'}
    frames = []
    picks = {1,73,97,169} | {1:{25,94,121,157},2:{49,121},3:{49,133},7:{133}}.get(n,set())
    cap = cv2.VideoCapture(s['video'])
    assert cap.isOpened()
    for i in range(1,max(picks)+1):
        ok, im = cap.read()
        assert ok
        if i not in picks:
            continue
        boxes = {t['key']:position(t,i) for t in ts}
        boxes = {k:v for k,v in boxes.items() if v}
        rec = dict(f=i,sec=(i-1)/s['fps'],boxes=boxes)
        for mode in 'AB':
            obs = next(f for f in logs[mode] if f['f']==i)
            rec[mode] = {}
            for x in obs['tracks']:
                if x['coast'] or x['id']<=0:
                    continue
                k,score=allocate(x['b'],boxes)
                if k and rec[mode].get(k,{}).get('score',0)<score:
                    rec[mode][k] = dict(box=x['b'],id=x['id'],score=score,alert=x['alert'])
        ok, buf = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY,95])
        assert ok
        rec['src']='data:image/jpeg;base64,'+base64.b64encode(buf).decode('ascii')
        frames.append(rec)
    cap.release()
    scenes.append(dict(title=titles[n-1], no=key, ts=ts, frames=frames,
                       roi=json.loads(read(Path(s['roi'])))['polygons'],
                       events=[e for e in q['events'] if e['scene']==key]))
template = read(OUT/'template.html')
html = template.replace('__CONTENT__', json.dumps(scenes,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
(OUT/'Doi_chieu_13_5.html').write_text(html,encoding='utf8')
print(len(scenes),sum(len(s['frames']) for s in scenes),len(html))
