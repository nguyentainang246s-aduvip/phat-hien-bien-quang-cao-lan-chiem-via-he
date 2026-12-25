"""Scene screening using only image content. No training, inference or selection on test."""
from pathlib import Path
import csv,json,hashlib,itertools
from collections import Counter,defaultdict
import cv2 as cv
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=ROOT/'data/datasets/v15_grouped'
PREV=HERE.parent/'muc_26_6_22'
REPORT=ROOT/'artifacts/runs/accept_26_6_22_1'
REPORT.mkdir(exist_ok=True,parents=True)
def rows(file):
    with file.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def save(file,records,keys=None):
    with file.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,keys or records[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(records)
def dump(file,obj):
    file.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def image(r):
    return DATA/r['subset']/'images'/r['file']
def labels(r):
    p=DATA/r['subset']/'labels'/Path(r['file']).with_suffix('.txt')
    return [tuple(map(float,s.split()[1:])) for s in p.read_text().splitlines() if s.strip()]
ALL=rows(PREV/'manifest_v15.csv')
A=[r for r in ALL if r['kind']=='A']
def gray(r):
    g=cv.imread(str(image(r)),cv.IMREAD_GRAYSCALE)
    assert g.shape==(int(r['height']),int(r['width']))
    return g
def features(g):
    h,w=g.shape
    sm=cv.resize(g,(round(544*w/max(w,h)),round(544*h/max(w,h))),interpolation=cv.INTER_AREA)
    k,d=cv.SIFT_create(nfeatures=350).detectAndCompute(sm,None)
    assert d is not None
    pts=np.array([p.pt for p in k],np.float32)/[sm.shape[1],sm.shape[0]]
    d=np.sqrt(d/np.maximum(d.sum(1,keepdims=True),1))
    return np.float32(pts),d
def reverse(d):
    return np.ascontiguousarray(d.reshape(-1,4,4,8)[:,::-1,:,[0,7,6,5,4,3,2,1]].reshape(-1,128))
def work():
    cv.setRNGSeed(42)
    cv.setNumThreads(3)
    pts=[];desc=[];thumbs=[]
    for r in A:
        g=gray(r)
        p,d=features(g)
        pts.append(p);desc.append(d)
        thumbs.append(cv.resize(g,(48,32),interpolation=cv.INTER_AREA))
    print('features',len(A),sum(map(len,pts)),flush=True)
    # Query local descriptors over all representatives, including horizontal reflections.
    ids=np.repeat(np.arange(len(A)),list(map(len,desc)))
    x=np.vstack(desc)
    index=cv.flann_Index(x,dict(algorithm=1,trees=3))
    v=np.zeros((2,len(A),len(A)),np.int32)
    for f in [0,1]:
        for start in range(0,len(x),5000):
            block=x[start:start+5000]
            nn,dist=index.knnSearch(reverse(block) if f else block,4,params=dict(checks=24))
            src=ids[start:start+len(block),None]
            dst=ids[nn]
            ok=(src!=dst)&(dist<0.22)
            np.add.at(v[f],(np.broadcast_to(src,dst.shape)[ok],dst[ok]),1)
        print('local retrieval',f,flush=True)
    del index
    v=v+v.transpose(0,2,1)
    y=np.float32(thumbs)
    y-=y.mean((1,2),keepdims=True)
    y/=np.maximum(np.linalg.norm(y,axis=(1,2),keepdims=True),1e-8)
    z=y.reshape(len(A),-1)
    ncc=np.array([z@z.T,z@y[:,:,::-1].reshape(len(A),-1).T])
    candidates=set()
    for f in [0,1]:
        for m,k,threshold in [(v[f],4,40),(ncc[f],3,0.76)]:
            for i,row in enumerate(m):
                for j in set(np.argsort(-row)[:k+1].tolist()+np.flatnonzero(row>=threshold).tolist()):
                    if i!=j:
                        candidates.add((min(i,j),max(i,j),f))
    print('candidates',len(candidates),flush=True)
    matcher=cv.BFMatcher(cv.NORM_L2)
    found=[]
    mirrored=list(map(reverse,desc))
    for i,j,f in sorted(candidates):
        b=mirrored[j] if f else desc[j]
        good=[m for m,n in matcher.knnMatch(desc[i],b,k=2) if m.distance<0.76*n.distance]
        if len(good)<8: continue
        p=pts[i][[m.queryIdx for m in good]]
        q=pts[j][[m.trainIdx for m in good]].copy()
        if f: q[:,0]=1-q[:,0]
        H,idx=cv.findHomography(p,q,cv.RANSAC,0.008,maxIters=400)
        if H is None or idx.sum()<8:continue
        mask=idx.ravel()>0
        spread=min(cv.contourArea(cv.convexHull(t[mask])) for t in (p,q))
        a,b=A[i],A[j]
        found.append(dict(left=a['file'],right=b['file'],s1=a['subset'],s2=b['subset'],
            g1=a['group'],g2=b['group'],cross=int(a['subset']!=b['subset']),flip=f,
            ncc=round(float(ncc[f,i,j]),4),inliers=int(idx.sum()),matches=len(good),spread=round(spread,4)))
    found.sort(key=lambda a:-a['inliers']*a['spread'])
    save(HERE/'geometry.csv',found)
    cross=[r for r in found if r['cross']]
    dump(HERE/'geometry.json',dict(representatives=len(A),candidates=len(candidates),hits=len(found),
        cross=len(cross),wide_cross=sum(r['inliers']>=12 and r['spread']>=.08 for r in cross)))
    print('matches',len(found),len(cross),cross[:3])
if __name__=='__main__': work()
