"""Independent screen on frozen A pixels with camera borders masked before retrieval."""
import sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'muc_26_6_22_1'))
from scenes import A,features,reverse,gray,rows,save,dump,cv,np,Counter,HERE
def scan():
    cv.setRNGSeed(126)
    cv.setNumThreads(3)
    pts=[]; ds=[]
    for r in A:
        p,d=features(gray(r))
        use=(p[:,0]>.035)&(p[:,0]<.965)&(p[:,1]>.14)&(p[:,1]<.86)
        pts.append(p[use]);ds.append(d[use])
    ids=np.repeat(np.arange(len(A)),list(map(len,ds)))
    x=np.vstack(ds)
    print(len(x),'keypoints',flush=True)
    index=cv.flann_Index(x,dict(algorithm=1,trees=4))
    count=np.zeros((2,len(A),len(A)),np.int32)
    for f in (0,1):
        for i in range(0,len(x),5000):
            q=x[i:i+5000]
            n,d=index.knnSearch(reverse(q) if f else q,6,params=dict(checks=48))
            a,b=ids[i:i+len(q),None],ids[n]
            ok=(a!=b)&(d<.21)
            np.add.at(count[f],(np.broadcast_to(a,b.shape)[ok],b[ok]),1)
    candidates=set()
    for f,mat in enumerate(count+count.transpose(0,2,1)):
        for i,v in enumerate(mat):
            for j in np.argsort(-v)[:12]:
                j=int(j)
                if i!=j and A[i]['group']!=A[j]['group'] and v[j]>=12:
                    candidates.add((min(i,j),max(i,j),f))
    print(len(candidates),'candidates',flush=True)
    matcher=cv.BFMatcher(cv.NORM_L2)
    out=[]
    for i,j,f in sorted(candidates):
        a,b=ds[i],reverse(ds[j]) if f else ds[j]
        if min(len(a),len(b))<10:continue
        good=[m for m,n in matcher.knnMatch(a,b,k=2) if m.distance<.80*n.distance]
        if len(good)<10:continue
        back={m.queryIdx:m.trainIdx for m in matcher.match(b,a)}
        ab=[(m.queryIdx,m.trainIdx) for m in good if back[m.trainIdx]==m.queryIdx]
        if len(ab)<10:continue
        u=pts[i][[s for s,t in ab]]
        v=pts[j][[t for s,t in ab]].copy()
        if f:v[:,0]=1-v[:,0]
        h,mask=cv.findHomography(u,v,cv.RANSAC,.012,maxIters=800)
        if h is None or mask.sum()<10:continue
        ix=mask.ravel()>0
        spread=min(cv.contourArea(cv.convexHull(t[ix])) for t in (u,v))
        cells=min(len(np.unique(np.floor(t[ix]*5),axis=0)) for t in (u,v))
        if spread>=.009 and cells>=3:
            out.append(dict(left=A[i]['a_id'],right=A[j]['a_id'],flip=f,points=int(ix.sum()),area=round(spread,6)))
    out.sort(key=lambda r:-r['points']*r['area']**.5)
    save(OUT/'rescan.csv',out)
    dump(OUT/'screen.json',dict(A=len(A),features=len(x),candidates=len(candidates),hits=len(out)))
    print(len(out),'hits')
if __name__=='__main__':scan()
