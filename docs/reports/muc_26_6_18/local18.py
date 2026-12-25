"""Screen for recurrent patches even when full-frame composition changes."""
from audit18 import cv2,np,DATA,D,REF,ROOT,check,load,records,write,sha
cv2.setNumThreads(1)
cv2.setRNGSeed(260618)
extract=cv2.SIFT_create(nfeatures=650)


def features(img):
    scale=720/max(img.shape)
    resized=cv2.resize(img,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    k,d=extract.detectAndCompute(resized,None)
    return np.array([i.pt for i in k],np.float32),d


def run():
    refs=[]
    points=[]
    for key,c in load(REF/'inputs.json')['cases'].items():
        if c['role']!='gt':
            continue
        check(sha(ROOT/c['video'])==c['sha'],key)
        cap=cv2.VideoCapture(str(ROOT/c['video']))
        ok,im=cap.read()
        cap.release()
        check(ok,key)
        gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
        for flip in (0,1):
            p,d=features(gray[:,::-1] if flip else gray)
            idx=cv2.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=32))
            idx.add([d])
            idx.train()
            refs.append((key,flip,p,idx))
    output=[]
    for i,r in enumerate(records(D/'scenes.csv')):
        if r['split']=='video':
            continue
        im=cv2.imread(str(DATA/r['split']/'images'/r['name']),cv2.IMREAD_GRAYSCALE)
        pts,desc=features(im)
        check(desc is not None,r['name'])
        for key,flip,p,idx in refs:
            matched=idx.knnMatch(desc,k=2)
            good=sorted([a for a,b in matched if a.distance<.75*b.distance],key=lambda a:a.distance)
            # At most one match per video keypoint.
            lookup={m.trainIdx:m.queryIdx for m in reversed(good)}
            n=len(lookup)
            support=0
            area=0.
            if n>=6:
                x=pts[list(lookup.values())]
                y=p[list(lookup.keys())]
                transform,mask=cv2.estimateAffinePartial2D(x,y,method=cv2.RANSAC,ransacReprojThreshold=4)
                if transform is not None:
                    inliers=y[mask.ravel()>0]
                    support=len(inliers)
                    if support>=5:
                        for (px,py),(qx,qy) in zip(x[mask.ravel()>0],inliers):
                            points.append(dict(video=key,split=r['split'],index=r['index'],flip=flip,
                                               u=round(float(px)/720,6),v=round(float(py)/720,6),
                                               vx=round((719-float(qx) if flip else float(qx))/720,6),
                                               vy=round(float(qy)/405,6)))
                    area=cv2.contourArea(cv2.convexHull(inliers))/(720*405)
            output.append(dict(video=key,split=r['split'],index=r['index'],name=r['name'],flip=flip,
                               matches=n,inliers=support,area=round(area,6)))
        if not i%200:
            print(i,flush=True)
    write('local_pairs.csv',output)
    write('points.csv',points)
    print('OK',len(output))


if __name__=='__main__':
    run()
