"""Second look in higher resolution. Blank the upper/lower OSD bands for feature extraction."""
from review41 import *


def detailed(a):
    h,w=a.shape[:2]
    g=cv.resize(cv.cvtColor(a,cv.COLOR_BGR2GRAY),(1024,round(1024*h/w)),interpolation=cv.INTER_AREA)
    mask=np.zeros_like(g)
    mask[int(len(g)*.12):int(len(g)*.92),:]=255
    kp,d=cv.SIFT_create(nfeatures=1600).detectAndCompute(g,mask)
    return np.float32([k.pt for k in kp])/np.float32([g.shape[1],g.shape[0]]),d


def selected():
    focus={}
    for f in ['geometry','still_pairs']:
        for r in rows(HERE/(f+'.csv')):
            if r['subset']!='candidate' and int(r['inliers'])>=7:
                focus[r['scene'],r['id']]='screen'
    for r in rows(HERE/'regions.csv'):
        if float(r['cosine'])>=.90 and r['object']!='scene':
            focus[r['scene'],r['id']]='region'
    for s,g in [('video_test','2445'),('videotesst2','324'),('video_test3','1936')]:
        for r in manifest.values():
            if r['group']==g:
                focus[s,r['file']]='group'
    return sorted(focus.items())


@lru_cache(26)
def query(s,f):
    a=get(CACHE/f'{s}_1.png')
    return detailed(cv.flip(a,1) if f else a)


def inspect_one(item):
    (s,key),reason=item
    db=detailed(get(image(manifest[key])))
    trials=[(*geometric(query(s,f),db),f) for f in (0,1)]
    n,area,h,flip=max(trials,key=lambda t:t[0]*np.sqrt(t[1]))
    return dict(scene=s,id=key,subset=partition(manifest[key]),group=manifest[key]['group'],
                reason=reason,mirror=flip,inliers=n,spread=round(area,6))


def main():
    with ThreadPoolExecutor(3) as pool:
        data=list(pool.map(inspect_one,selected()))
    save(HERE/'detail.csv',data)
    for name,keep in [('related',True),('borderline',False)]:
        pairs=[]
        for r in data:
            if (r['reason']=='group')!=keep:
                continue
            s,k=r['scene'],r['id']
            a=get(CACHE/f'{s}_1.png')
            title=f"{s} frame 1 / {r['subset']} {k} / {r['inliers']} inliers"
            pairs.append((title,cv.flip(a,1) if r['mirror'] else a,get(image(manifest[k]))))
        panel(name,pairs,(310,175) if keep else (182,103),2 if keep else 3)
    print(len(data),'detailed pairs')


if __name__=='__main__':
    main()
