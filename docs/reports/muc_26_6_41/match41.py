"""Full-frame hash distances and local geometric verification of retrieved pairs."""
from audit41 import *
from collections import defaultdict


def keyframes(scene):
    n=read(META)['cases'][scene]['frames']
    return (1,n//2,n)


def ssim(a,b,mask=None):
    # Grayscale local SSIM, 11x11 Gaussian, C1/C2 for 8-bit range.
    x,y=a.astype(np.float32),b.astype(np.float32)
    def blur(t):
        return cv.GaussianBlur(t,(11,11),1.5)
    u,v=blur(x),blur(y)
    c1,c2=2.55**2,7.65**2
    s=(2*u*v+c1)*(2*(blur(x*y)-u*v)+c2)/((u*u+v*v+c1)*(blur(x*x)+blur(y*y)-u*u-v*v+c2))
    if mask is None:
        return float(s.mean())
    keep=cv.erode(mask,np.ones((11,11),np.uint8))>0
    return float(s[keep].mean()) if keep.any() else 0.


def geometric(q,t):
    x,d=q
    y,e=t
    fail=(0,0.,None)
    if min(len(d),len(e))<6:
        return fail
    bf=cv.BFMatcher(cv.NORM_L2)
    d,e=d.astype('f'),e.astype('f')
    good=[a for a,b in bf.knnMatch(d,e,k=2) if a.distance<.8*b.distance]
    if len(good)<6:
        return fail
    back={a.queryIdx:a.trainIdx for a in bf.match(e,d)}
    pair=[(a.queryIdx,a.trainIdx) for a in good if back[a.trainIdx]==a.queryIdx]
    if len(pair)<6:
        return fail
    i,j=np.array(pair).T
    u,v=x[i],y[j]
    h,m=cv.findHomography(u,v,cv.RANSAC,.012,maxIters=700)
    if h is None or m is None or m.sum()<4 or not np.isfinite(h).all():
        return fail
    keep=m.ravel()>0
    area=min(cv.contourArea(cv.convexHull(z[keep])) for z in (u,v))
    return int(keep.sum()),area,h


def aligned(a,b,h):
    size=(384,216)
    g=lambda z: cv.resize(cv.cvtColor(z,cv.COLOR_BGR2GRAY),size,interpolation=cv.INTER_AREA)
    x,y=g(a),g(b)
    if h is None:
        return ssim(x,y),1.
    scale=np.diag([*size,1.])
    mat=scale@h@np.linalg.inv(scale)
    mask=cv.warpPerspective(np.ones_like(x),mat,size)
    return ssim(cv.warpPerspective(x,mat,size),y,mask),float(mask.mean())


def hash_scan(files,frames):
    db=np.array([[int(r['dhash']),int(r['phash'])] for r in files],np.uint64)
    result=[]
    for scene in read(META)['cases']:
        indices=[r for r in frames if r['scene']==scene]
        q=np.array([[[int(r[a]),int(r[b])] for a,b in [('dhash','phash'),('dh_flip','ph_flip')]]
                    for r in indices],np.uint64).reshape(-1,2)
        dist=np.bitwise_count(q[:,None]^db[None])
        score=dist.sum(axis=2,dtype='int16')
        k=score.argmin(axis=0)
        for i,r in enumerate(files):
            j=int(k[i])
            result.append(dict(scene=scene,id=r['id'],subset=r['subset'],frame=j//2+1,flip=j%2,
                               dh=int(dist[j,i,0]),ph=int(dist[j,i,1]),best=int(score[j,i]),
                               min_dh=int(dist[:,i,0].min()),min_ph=int(dist[:,i,1].min())))
    return result


def feature_search(files,queries=None):
    db=np.load(CACHE/'features.npz')
    pt,ds,n=db['xy'],db['ds'],db['n']
    ends=np.r_[0,n.cumsum()]
    def features(i):
        sl=slice(ends[i],ends[i+1])
        return pt[sl],ds[sl]
    if queries is None:
        queries={}
        for scene in read(META)['cases']:
            for f in keyframes(scene):
                a=cv.imread(str(CACHE/f'{scene}_{f}.png'))
                queries[scene,f,0]=local(a)
                queries[scene,f,1]=local(cv.flip(a,1))
    # Chunking bounds memory. Retain the global top 12 nearest among retrieved neighbors.
    q=np.vstack([v[1] for v in queries.values()]).astype('f')
    qid=np.repeat(np.arange(len(queries)),[len(v[1]) for v in queries.values()])
    owner=np.repeat(np.arange(len(files)),n[:len(files)])
    best=np.full((len(q),12),np.inf,'f')
    ids=np.zeros_like(best,dtype=np.int32)
    ds=ds[:ends[len(files)]]
    for lo in range(0,len(ds),90000):
        data=ds[lo:lo+90000].astype('f')
        index=cv.flann_Index(data,dict(algorithm=1,trees=3))
        idx,dist=index.knnSearch(q,12,params=dict(checks=64))
        del index
        all_d=np.hstack([best,dist])
        keep=np.argpartition(all_d,11,axis=1)[:,:12]
        best=np.take_along_axis(all_d,keep,axis=1)
        ids=np.take_along_axis(np.hstack([ids,owner[idx+lo]]),keep,axis=1)
    # Each query keypoint votes once per image.
    ids.sort(axis=1)
    unique=np.column_stack([np.ones(len(ids),bool),np.diff(ids,axis=1)!=0])
    votes=np.zeros((len(queries),len(files)),np.int32)
    np.add.at(votes,(np.broadcast_to(qid[:,None],ids.shape)[unique],ids[unique]),1)
    return features,queries,votes


def main():
    files=rows(HERE/'images.csv')
    frames=rows(HERE/'frames.csv')
    matches=hash_scan(files,frames)
    print('hash scan done',flush=True)
    db,queries,votes=feature_search(files)
    for i,r in enumerate(matches):
        k=i//len(files)
        r['sift_votes']=int(votes[k*6:k*6+6,i%len(files)].max())
    save(HERE/'nearest.csv',matches)
    print('local search done',flush=True)
    meta=read(META)['cases']
    output=[]
    sources_by_id={r['alias']:Path(r['path']) for r in rows(CACHE/'paths.csv')}
    paths={r['file']:image(r) for r in rows(REPORT/'manifest.csv')}
    paths.update(sources_by_id)
    for scene in meta:
        local_rows=[r for r in matches if r['scene']==scene]
        keys=[k for k in queries if k[0]==scene]
        shortlist=defaultdict(set)
        for split in sorted(set(r['subset'] for r in files)):
            ii=[i for i,r in enumerate(files) if r['subset']==split]
            for field in ('best','min_ph','min_dh','sift_votes'):
                for i in sorted(ii,key=lambda i: local_rows[i][field]*(-1 if field=='sift_votes' else 1))[:4]:
                    shortlist[i].add(field)
        for i,r in enumerate(local_rows):
            if r['best']<=22 or r['min_ph']<=6 or r['min_dh']<=6 or r['sift_votes']>=12:
                shortlist[i].add('threshold')
        anchors={f:decode(CACHE/f'{scene}_{f}.png') for f in keyframes(scene)}
        def assess(item):
            i,why=item
            r=local_rows[i]
            # Check all three temporal anchors and both orientations, even for hash hits.
            trials=[(*geometric(queries[k],db(i)),k) for k in keys]
            count,area,h,k=max(trials,key=lambda t:t[0]*np.sqrt(t[1]))
            if count<6 or area<.001:
                k=min(keys,key=lambda x:(x[2]!=r['flip'],abs(x[1]-r['frame'])))
                h=None
            _,f,flip=k
            a=anchors[f]
            b=decode(paths[r['id']])
            score,overlap=aligned(cv.flip(a,1) if flip else a,b,h)
            return dict(scene=scene,id=r['id'],subset=r['subset'],keyframe=f,mirror=flip,
                               retrieval='+'.join(sorted(why)),inliers=count,spread=round(area,5),
                               aligned=int(h is not None),coverage=round(overlap,4),ssim=round(score,5))
        with ThreadPoolExecutor(4) as pool:
            output.extend(pool.map(assess,shortlist.items()))
        print(scene,len(shortlist),flush=True)
    save(HERE/'geometry.csv',output)


if __name__=='__main__':
    main()
