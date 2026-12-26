"""Một tiến trình 300 s, sau đó hai tiến trình tách biệt cùng 60 s. Đầu ra mới."""
import os,sys,time,subprocess,platform,json
from pathlib import Path
from datetime import datetime,timezone
import csv
base=Path(__file__).resolve().parent
def single(path,n):
    from video import verify,load_settings,with_overrides,E,read,sha
    from deploy.pi4.benchmark_pi4 import benchmark_profile
    from importlib.metadata import version
    verify()
    cfg=with_overrides(load_settings(),**read(E/'khoa.json')['options'])
    vid,roi=('videotesst2','videotesst2') if n==2 else ('video test','video_test_version_b')
    v='data/videos/'+vid+'.mp4';r='configs/roi_'+roi+'.json';model='models/best.onnx'
    assert Path(v).is_file() and Path(r).is_file()
    (path/f'ready{n}').touch(exist_ok=False)
    until=time.time()+120
    while n and not (path/'start').is_file():
        if time.time()>until:raise RuntimeError('Thiếu tiến trình thứ hai')
        time.sleep(.025)
    start=time.time()
    trace=[]
    p=benchmark_profile(v,r,model,cfg,'PC'+str(n),640,11,duration=300 if not n else 60,trace=trace)
    end=time.time()
    meta=dict(video=v,roi=r,start_utc=datetime.fromtimestamp(start,timezone.utc).isoformat(),end_utc=datetime.fromtimestamp(end,timezone.utc).isoformat(),start=start,end=end,system=platform.platform(),cpu=platform.processor(),python=platform.python_version(),libraries={x:version(x) for x in ('ultralytics','onnxruntime','torch','opencv-python','psutil')},hashes={f:sha(f) for f in (v,r,model)})
    with (path/f'pc{n}.json').open('x',encoding='utf8') as f:json.dump(dict(meta=meta,profile=p,trace=trace),f,ensure_ascii=False,indent=1)
    assert p['save_failures']==0 and p['verified_records']*3==p['decoded_images']
    assert len(trace)==p['inference_count']
def main(path):
    path.mkdir(parents=True,exist_ok=False)
    def start(n):
        return subprocess.Popen([sys.executable,'-B','-u',str(Path(__file__).resolve()),str(path),str(n)])
    if start(0).wait():raise RuntimeError('Lượt đơn bị lỗi')
    ps=[start(i) for i in (1,2)]
    until=time.time()+110
    while not all((path/f'ready{n}').exists() for n in (1,2)):
        if time.time()>until or any(p.poll()!=None for p in ps):raise RuntimeError('Lỗi khởi tạo')
        time.sleep(.1)
    (path/'start').touch(exist_ok=False)
    if any([p.wait() for p in ps]):raise RuntimeError('Lượt đồng thời bị lỗi')
    data=[json.loads((path/f'pc{i}.json').read_text('utf8')) for i in range(3)]
    meta=[s['meta'] for s in data[1:]]
    duration=min(s['end'] for s in meta)-max(s['start'] for s in meta)
    assert duration>59
    with (path/'phong_thi.csv').open('x',newline='',encoding='utf-8-sig') as f:
        rows=[dict(video=d['meta']['video'],concurrent=1 if not n else 2,common_sec='' if not n else round(duration,2),**{k:v for k,v in d['profile'].items() if not isinstance(v,(list,dict))}) for n,d in enumerate(data)]
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    if len(sys.argv)==2:main(path)
    else:single(path,int(sys.argv[2]))