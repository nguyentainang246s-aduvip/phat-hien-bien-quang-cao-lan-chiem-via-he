"""Frozen v15 experiment. Run commands from the project root."""
import json
import os
import sys
from pathlib import Path
import numpy as np

B = Path(__file__).resolve().parent
ROOT = B.parents[2]
W = ROOT/'artifacts/runs/holdout_26_6_43_48'
sys.path[:0] = [str(ROOT/'src'), str(B.parent/'muc_26_6_41'), str(B.parent/'muc_26_6_42')]
from audit41 import sha, check, read, save, rows
from protocol42 import alert_check, replay

def settings():
    from utils.config_loader import load_settings, with_overrides
    return with_overrides(load_settings(), **read(B/'preset.json')['options'])

def verify(pins):
    check(pins, 'Missing pins')
    for path,digest in pins.items():
        check(sha(ROOT/path)==digest,path)

def pin(paths):
    return {p.resolve().relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}

def write(p, data):
    with p.open('x', encoding='utf8',newline='') as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False,default=lambda x:x.item())
        f.write('\n')

def tally(items,tracks,events,times,empty,gate=None):
    check(bool(items)!=empty,'empty status')
    alert_check(tracks,events)
    if empty:
        return [0,len({e['track_id'] for e in events}),0,0]
    return list(replay(items,tracks,times,gate)['counts'])

def metrics(tp,fp,fn,tn):
    return [round(a/b,6) if b else None for a,b in
            ((tp,tp+fp),(tp,tp+fn),(2*tp,2*tp+fp+fn))]

def closest(q, db):
    """Minimum dHash + pHash distance per database entry (batched)."""
    q=np.asarray(q,dtype=np.uint64)
    db=np.asarray(db,dtype=np.uint64)
    result=[]
    for pos in range(0,len(db),512):
        dist=np.bitwise_count(q[:,None]^db[None,pos:pos+512]).sum(axis=2,dtype='int16')
        idx=dist.argmin(axis=0)
        result.extend(zip(dist.min(axis=0).tolist(),idx.tolist()))
    return result

if __name__=='__main__':
    import subprocess
    check(Path.cwd()==ROOT,'run at project root')
    verify(read(B/'lock43.json'))
    preset=read(B/'preset.json')
    opt=preset['options']
    flags=['--model',preset['weights'],'--onnx','--imgsz',str(opt['imgsz']),
           '--skip-frames',str(opt['skip_frames']),'--roi-recheck','--no-roi-crop']
    check(sys.argv[1:]==['dashboard'] or (len(sys.argv)==4 and sys.argv[1]=='monitor'),
          'dashboard | monitor VIDEO ROI')
    mode=['--mode',sys.argv[1]]
    if sys.argv[1]=='monitor':
        mode+=['--source',sys.argv[2],'--config',sys.argv[3],'--headless']
    subprocess.run([sys.executable,'main.py',*mode,*flags],check=True)
