"""Compare source pixels and flipped frames plus perceptual and geometric matches."""
from batch49 import *
import numpy as np
B, W = HERE, WORK
import cv2 as cv
import audit41 as a
from match41 import geometric,feature_search


def main():
    W.mkdir(exist_ok=True,parents=True)
    verify(read(A/'lock43.json'))
    verify(read(A/'lock46.json'))
    check(not (B/'inventory.json').exists(),'use fresh output')
    prev=read(A/'inventory.json')
    inputs=identify(prev,{p:sha(p) for p in (ROOT/'ground truth').glob('*.mp4')})
    check(len(inputs)==5,'expected 5 new videos')
    files=rows(a.HERE/'images.csv')
    m=rows(a.REPORT/'manifest.csv')
    check(len(m)==2069 and {a.image(r) for r in m}==set(a.DATA.rglob('*.jpg')),'manifest')
    for f,r in zip(files,m,strict=False):
        check(f['id']==r['file'] and f['sha']==r['image_sha256']==sha(a.image(r)),f['id'])
    check(len(files)>=len(m),'missing signatures')
    files=files[:len(m)]
    old=rows(a.HERE/'frames.csv')
    known={r['pixels'] for r in files+old}
    hashes=[(int(r['dhash']),int(r['phash'])) for r in files+old]
    names=[r['id'] for r in files]+[r['scene']+'@'+r['frame'] for r in old]
    splits=[r['subset'] for r in files]+['legacy']*len(old)
    ref={}
    for s,c in a.read(a.META)['cases'].items():
        check(sha(ROOT/c['video'])==c['sha'],s)
        for k in [1,c['frames']//2,c['frames']]:
            im=a.decode(a.CACHE/f'{s}_{k}.png')
            check(a.pixels(im)==old[names.index(f'{s}@{k}')-len(files)]['pixels'],s)
            ref[s,k]=a.local(im)
    for s,c in prev.items():
        cap=cv.VideoCapture(str(ROOT/c['path']))
        for k in range(1,241):
            ok,x=cap.read()
            check(ok,s)
            hashes.append(tuple(map(int,a.signatures(x))))
            known.add(a.pixels(x))
            names.append(f'{s}@{k}')
            splits.append('A')
            if k in (1,120,240):
                ref[s,k]=a.local(x)
        cap.release()
    scenes={}
    queries={}
    pairs=[]
    for s,p in inputs.items():
        cap=cv.VideoCapture(str(p))
        check(cap.get(5)==24 and cap.get(7)==240,p)
        q=[]
        pix=set()
        anchors=[]
        for k in range(1,241):
            ok,im=cap.read()
            check(ok and im.shape==(720,1280,3),p)
            if k==1:
                cv.imwrite(str(W/(s+'_full.jpg')),im,[1,98])
            if k in (1,60,120,180,240):
                anchors.append(cv.resize(im,(480,270)))
            for flip,x in enumerate([im,cv.flip(im,1)]):
                q.append(tuple(map(int,a.signatures(x))))
                pix.add(a.pixels(x))
                if k in (1,120,240):
                    queries[s,k,flip]=a.local(x)
                    if not flip:
                        ref[s,k]=queries[s,k,flip]
        check(not cap.read()[0],s)
        cap.release()
        cv.imwrite(str(W/(s+'.jpg')),np.vstack(anchors))
        scenes[s]=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),total_frames=240,
                       duration_sec=10,width=1280,height=720,exact_overlap=len(pix & known))
        known.update(pix)
        scores=closest(q,hashes)
        for sub in sorted(set(splits)):
            ii=sorted((j for j,t in enumerate(splits) if t==sub),key=lambda j:scores[j][0])
            for j in ii[:5]:
                dist,v=scores[j]
                pairs.append(dict(scene=s,subset=sub,reference=names[j],distance=dist,frame=v//2+1,flip=v%2))
        hashes.extend(q[::2])
        names.extend(f'{s}@{i}' for i in range(1,241))
        splits.extend(['new']*240)
        print(s,'decoded',flush=True)
    check(len(scenes)==5,'roster')
    db,_,votes=feature_search(files,queries)
    details=[]
    for i,s in enumerate(scenes):
        candidates={names.index(r['reference']) for r in pairs if r['scene']==s and r['subset'] not in ('new','legacy','A')}
        for v in votes[6*i:6*i+6]:
            candidates.update(np.argsort(-v)[:12].tolist())
            candidates.update(np.where(v>=12)[0].tolist())
        def inspect(name,subset,t):
            n,area,k,flip=max((*(geometric(z,t)[:2]),k,flip) for (h,k,flip),z in queries.items() if h==s)
            details.append(dict(scene=s,reference=name,subset=subset,inliers=n,area=round(area,6),frame=k,flip=flip))
        for j in sorted(candidates):
            inspect(names[j],splits[j],db(j))
        for (other,f),t in ref.items():
            if other!=s:
                inspect(f'{other}@{f}','new' if other in scenes else ('A' if other in prev else 'legacy'),t)
        print(s,len(candidates),flush=True)
    save(B/'neighbors.csv',pairs)
    save(B/'geometry49.csv',sorted(details,key=lambda x:(x['scene'],-x['inliers'],-x['area'])))
    write(B/'inventory.json',scenes)

if __name__=='__main__':
    main()
