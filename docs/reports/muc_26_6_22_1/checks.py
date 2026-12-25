"""Audit the frozen edition in place. Reuse the checks without writing into 26.6.22."""
from scenes import *
import sys,os,random
import runpy
from unittest.mock import patch
def run_checks():
    sys.path.insert(0,str(PREV))
    libs=ROOT/'artifacts/runs/verify_26_4_local'
    if libs.exists():sys.path.insert(0,str(libs))
    write=Path.write_text
    def redirect(path,*args,**kwargs):
        if path.parent==PREV and path.name in ('verification.json','loader_check.json'):
            path=HERE/path.name
        return write(path,*args,**kwargs)
    with patch.object(Path,'write_text',redirect):
        for name in ['verify.py','smoke.py']:
            runpy.run_path(str(PREV/name),run_name='__main__')
    print('integrity and loaders OK')
def measure():
    items=[]
    for r in ALL:
        if r['subset'].startswith('reserve/'):continue
        g=gray(r)
        h,w=g.shape
        boxes=labels(r)
        assert len(set(boxes))==len(boxes)==int(r['boxes'])
        sides=[min(b*w,c*h)/max(h,w) for _,_,b,c in boxes]
        items.append(dict(file=r['file'],subset=r['subset'],kind=r['kind'],a_id=r['a_id'],group=r['group'],
            dark=int(g.mean()<65),neg=int(not boxes),boxes=len(boxes),
            small640=sum(s*640<16 for s in sides),small960=sum(s*960<16 for s in sides),
            under8at320=sum(s*320<8 for s in sides)))
    save(HERE/'samples.csv',items)
    tr=[r for r in items if r['subset']=='train']
    a=[r for r in tr if r['kind']=='A']
    b={r['a_id']:r for r in tr if r['kind']=='B'}
    assert len(a)==924 and len(b)==524
    pair=sorted(b)
    random.Random(42).shuffle(pair)
    phases=[set(pair[:262]),set(pair[262:])]
    t=[]
    def summary(name,s):
        n=len(s)
        g=Counter(r['group'] for r in s)
        res=dict(plan=name,images=n,batches8=(n+7)//8,groups=len(g),max_per_group=max(g.values()),
                 paired_images=sum(r['a_id'] in b for r in s))
        for k in ('neg','dark','boxes','small640','small960'):
            res[k]=sum(r[k] for r in s)
        t.append(res)
    summary('A',a)
    summary('direct',tr)
    for j,idx in enumerate(phases):
        summary(f'rotate_{j}',[b[r['a_id']] if r['a_id'] in idx else r for r in a])
    for subset in ('valid','test'):summary(subset,[r for r in items if r['subset']==subset])
    save(HERE/'sampling.csv',t)
    print(t,flush=True)
    assert sum(r['boxes'] for r in tr)==4435
    assert sum(r['neg'] for r in tr)==124
    # Check that every variant corresponds to the stated flip with normalized pixel correlation.
    base={r['a_id']:r for r in A}
    directions=[]
    def norm(g):
        x=cv.resize(g,(160,100),interpolation=cv.INTER_AREA).astype(np.float32)
        x-=x.mean()
        return x/max(np.linalg.norm(x),1e-8)
    for r in ALL:
        if r['kind']!='B':continue
        x=norm(gray(base[r['a_id']]))
        y=norm(gray(r))
        if r['flip']=='1':y=y[:,::-1]
        directions.append(dict(file=r['file'],subset=r['subset'],flip=r['flip'],
            planned=round(float((x*y).sum()),6),other=round(float((x*y[:,::-1]).sum()),6)))
    save(HERE/'direction.csv',directions)
    print('direction',len(directions),min(r['planned'] for r in directions),sum(r['planned']<=r['other'] for r in directions),flush=True)
if __name__=='__main__':
    measure()
    run_checks()
