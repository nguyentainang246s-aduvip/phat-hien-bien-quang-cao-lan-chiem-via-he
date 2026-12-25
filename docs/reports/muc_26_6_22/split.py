"""Run from the repository with Python, OpenCV and numpy. No model or scores used."""
from pathlib import Path
from collections import Counter
from decimal import Decimal as D
import csv, hashlib, json
import numpy as np
import cv2

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / 'data/datasets'
BASE = DATA / 'v14_final'
OLD = DATA / 'v13_7/train/images'
META = HERE.parent / 'kiem_toan_v13_7/manifest.csv'
PAIRS = HERE.parent / 'muc_26_6_21/slots.csv'
NAMES = ('train','valid','test')
SEED = 42
RATIOS = [(70,15,15),(70,20,10),(75,15,10),(80,10,10)]
def sha(b):
    return hashlib.sha256(b).hexdigest()

def check(cond, msg):
    if not cond:
        raise ValueError(msg)

def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def save(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def inputs():
    check(sha(META.read_bytes())=='691fb812afabe1cfe465a598bbc09c13ec69085616028166ebce16608f23ce1a', META)
    check(sha(PAIRS.read_bytes())=='cc81d8e59dd563f768e313a2879a9d7fd8527d9c13f60d34412411c6e3165ced', PAIRS)
    rows=readcsv(META)
    a={r['id']:r for r in rows if r['action']=='keep'}
    b={r['a_id']:r for r in readcsv(PAIRS) if r['b']}
    check(len(a)==1320 and len(b)==749 and b.keys()<=a.keys(),'inventory')
    for i,p in b.items():
        r=a[i]
        check((p['a'],p['a_sha'],p['label_sha'],p['source'])==
              (r['filename'],r['image_sha256'],r['new_label_sha256'],r['source_id']),i)
    return a,b

def labelpath(r):
    return BASE / r['split'] / 'labels' / Path(r['filename']).with_suffix('.txt')

def labels(raw):
    for line in raw.decode('utf-8-sig').splitlines():
        if not line.strip():
            continue
        c,x,y,w,h=map(D,line.split())
        check(c==0 and min(w,h)>0 and min(x-w/2,y-h/2,1-x-w/2,1-y-h/2)>=D('-1e-8'),line)
        yield x,y,w,h

def image(path,digest):
    raw=path.read_bytes()
    check(sha(raw)==digest,path)
    im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE)
    check(im is not None,path)
    return im

def inventory():
    a,b=inputs()
    feats=[]
    thumbs=[]
    ids=[]
    seen=set()
    for i,r in a.items():
        im=image(BASE/r['split']/'images'/r['filename'],r['image_sha256'])
        H,W=im.shape
        check((W,H)==(int(r['width']),int(r['height'])),i)
        raw=labelpath(r).read_bytes()
        check(sha(raw)==r['new_label_sha256'],i)
        boxes=list(labels(raw))
        n=len(boxes)
        check(n==int(r['new_n']),i)
        sides=[min(w*W,h*H)*640/max(W,H) for x,y,w,h in boxes]
        lum=float(im.mean())
        p=b.get(i)
        small=sum(t<16 for t in sides)
        feats.append(dict(a_id=i,source=int(r['source_id']),old=r['split'],images=1,
                     negatives=int(n==0),single=int(n==1),crowded=int(n>=5),
                     boxes=n,tiny640=sum(t<8 for t in sides),small640=small,
                     large640=sum(t>=32 for t in sides),dark=int(lum<65),bright=int(lum>=160),
                     paired=int(bool(p)),flipped=int(bool(p) and p['flip']=='1'),
                     b_boxes=n if p else 0,b_negative=int(bool(p) and n==0),b_small=small if p else 0))
        for kind in (['A','B'] if p else ['A']):
            if kind=='B':
                im=image(OLD/p['b'],p['b_sha'])
                check(im.shape==(H,W),i)
            ids.append((i,kind))
            seen.add(p['b_sha'] if kind=='B' else r['image_sha256'])
            thumbs.append(cv2.resize(im,(64,40),interpolation=cv2.INTER_AREA))
    check(len(seen)==len(ids)==2069,'duplicate bytes')
    # Merge any additional cross-source near duplicates before choosing the split.
    parent={f['source']:f['source'] for f in feats}
    def root(g):
        while parent[g]!=g:
            g=parent[g]
        return g
    x=np.array(thumbs,dtype=np.float32)
    x-=x.mean((1,2),keepdims=True)
    x/=np.maximum(np.linalg.norm(x,axis=(1,2),keepdims=True),1e-6)
    flat=x.reshape(len(ids),-1)
    links=[]
    for flip,other in enumerate([flat,x[:,:,::-1].reshape(len(ids),-1)]):
        corr=flat@other.T
        for u,v in zip(*np.where(np.triu(corr>=0.90,1))):
            i,k=ids[u]
            j,l=ids[v]
            g,h=int(a[i]['source_id']),int(a[j]['source_id'])
            if g!=h:
                links.append(dict(left=i+k,right=j+l,flip=flip,ncc=round(float(corr[u,v]),6)))
                lo,hi=sorted([root(g),root(h)])
                parent[hi]=lo
    for f in feats:
        f['group']=root(f['source'])
    (HERE/'extra_links.json').write_text(json.dumps(links,indent=2),encoding='utf-8')
    save(HERE/'features.csv',feats)
    print('links',len(links),'sizes',Counter(Counter(r['group'] for r in feats).values()))
    print({k:sum(r[k] for r in feats) for k in list(feats[0])[3:-1]})
    return feats

def optimize(feats,ratio):
    groups=sorted(set(r['group'] for r in feats))
    keys=list(feats[0])[3:-1]
    idx={g:j for j,g in enumerate(groups)}
    z=np.zeros((len(groups),len(keys)),dtype=np.int64)
    for r in feats:
        z[idx[r['group']]]+=[r[k] for k in keys]
    total=z.sum(axis=0)
    target=np.outer(ratio,total)/100
    # Fixed counts for representatives, soft balance for the other columns.
    # Paired count carries extra weight so the expanded dataset follows the same ratio.
    weights=1/np.maximum(total,20)
    weights[keys.index('paired')]=2
    objective=weights/np.mean(weights)
    bright=keys.index('bright')
    def missing(t):
        return 1000*(t<0.5).astype(float)
    desired=target[:,0].astype(int)
    rng=np.random.default_rng(SEED)
    best=float('inf')
    for restart in range(8):
        assignment=np.full(len(groups),-1,dtype=int)
        remaining=desired.copy()
        for size in sorted(set(z[:,0]),reverse=True):
            ids=rng.permutation(np.flatnonzero(z[:,0]==size))
            count=np.array(ratio)*len(ids)/100
            take=np.floor(count).astype(int)
            if size==1:
                take=remaining
            else:
                order=np.argsort(-(count-take+rng.random(3)*0.01))
                take[order[:len(ids)-sum(take)]]+=1
            check(min(take)>=0 and sum(take)==len(ids),'allocation')
            assignment[ids]=np.repeat(np.arange(3),take)
            remaining-=take*size
        err=np.array([z[assignment==s].sum(0) for s in range(3)])-target
        # Swap entire groups of equal size. No random image-level mixing.
        for _ in range(55):
            i,j=rng.integers(0,len(groups),size=(2,6000))
            ok=(assignment[i]!=assignment[j]) & (z[i,0]==z[j,0])
            i,j=i[ok],j[ok]
            a,b=assignment[i],assignment[j]
            d=z[j]-z[i]
            gains=((2*d*(err[a]-err[b]+d))*objective).sum(1)
            before_a=err[a,bright]+target[a,bright]
            before_b=err[b,bright]+target[b,bright]
            gains+=missing(before_a+d[:,bright])+missing(before_b-d[:,bright])-missing(before_a)-missing(before_b)
            k=np.argmin(gains)
            if gains[k]>=-1e-9:
                continue
            err[a[k]]+=d[k]
            err[b[k]]-=d[k]
            assignment[i[k]],assignment[j[k]]=b[k],a[k]
        score=float((err**2*objective).sum())
        score+=missing(err[:,bright]+target[:,bright]).sum()
        if score<best:
            best=score
            winner=assignment.copy()
    result={g:NAMES[s] for g,s in zip(groups,winner)}
    stats=[]
    for s,name in enumerate(NAMES):
        mask=winner==s
        tmp=dict(zip(keys,z[mask].sum(0).tolist()))
        check(tmp['images']==desired[s],'ratio')
        check(tmp['bright']>=1,'bright coverage')
        stats.append(dict(ratio='/'.join(map(str,ratio)),split=name,groups=int(mask.sum()),
                          **tmp,all_images=tmp['images']+tmp['paired']))
    return result,stats

def run(feats):
    rows=[]
    for ratio in RATIOS:
        assigned,t=optimize(feats,ratio)
        rows.extend(t)
        if ratio==max(RATIOS,key=lambda r:min(r[1:]) if r[0]>=70 else -1):
            plan=[dict(a_id=r['a_id'],source=r['source'],group=r['group'],old=r['old'],
                       split=assigned[r['group']],paired=r['paired']) for r in feats]
            save(HERE/'assignment.csv',plan)
            print('migration',Counter((r['old'],r['split']) for r in plan))
            print(*t,sep='\n')
    save(HERE/'ratios.csv',rows)

if __name__=='__main__':
    run(inventory())
