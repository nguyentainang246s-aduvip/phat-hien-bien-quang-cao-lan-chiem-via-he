"""Second pass. Reject matches supported only by the camera text border."""
from scenes import *
def work():
    cv.setRNGSeed(42)
    cv.setNumThreads(3)
    by={r['file']:r for r in A}
    todo=[r for r in rows(HERE/'geometry.csv') if r['g1']!=r['g2']]
    keys={r[k] for r in todo for k in ('left','right')}
    desc={}
    for k in sorted(keys):
        p,d=features(gray(by[k]))
        keep=(p[:,1]>.125)&(p[:,1]<.875)&(p[:,0]>.04)&(p[:,0]<.96)
        desc[k]=p[keep],d[keep],reverse(d)[keep]
    print('features',len(desc),len(todo),flush=True)
    matcher=cv.BFMatcher(cv.NORM_L2)
    out=[]
    for r in todo:
        a,b,f=r['left'],r['right'],int(r['flip'])
        p,x,_=desc[a]
        q,y,z=desc[b]
        y=z if f else y
        if min(len(x),len(y))<9: continue
        matches=[m for m,n in matcher.knnMatch(x,y,k=2) if m.distance<.78*n.distance]
        if len(matches)<9:continue
        rev={m.queryIdx:m.trainIdx for m in matcher.match(y,x)}
        ij=[(m.queryIdx,m.trainIdx) for m in matches if rev[m.trainIdx]==m.queryIdx]
        if len(ij)<9:continue
        u=p[[i for i,j in ij]]
        w=q[[j for i,j in ij]].copy()
        if f:w[:,0]=1-w[:,0]
        H,idx=cv.findHomography(u,w,cv.RANSAC,.009,maxIters=700)
        if H is None or idx.sum()<9:continue
        mask=idx.ravel()>0
        spread=min(cv.contourArea(cv.convexHull(t[mask])) for t in (u,w))
        cells=min(len(np.unique(np.floor(t[mask]*5),axis=0)) for t in (u,w))
        if spread>=.012 and cells>=3:
            out.append(dict(**r,inner=int(idx.sum()),cells=cells,area=round(spread,5)))
    out.sort(key=lambda r:-(r['inner']*np.sqrt(r['area'])))
    save(HERE/'inner.csv',out)
    print('inner',len(out),'cross',sum(int(r['cross']) for r in out))
    print(Counter((r['s1'],r['s2']) for r in out))
if __name__=='__main__':work()
