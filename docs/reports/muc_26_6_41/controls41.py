"""Pairwise sensitivity controls. All transforms in memory only."""
from match41 import *


def main():
    first={s:decode(CACHE/f'{s}_1.png') for s in read(META)['cases']}
    results=[]
    for i,(s,a) in enumerate(first.items()):
        h,w=a.shape[:2]
        # Known correspondence, unrelated scene sanity check, no saved derived image.
        for kind,b in [('other',list(first.values())[(i+1)%len(first)]),
                       ('jpeg',a),('crop',a[h//9:-h//9,w//9:-w//9])]:
            if kind!='other':
                b=cv.resize(b,(832,468),interpolation=cv.INTER_AREA)
                b=cv.GaussianBlur(cv.convertScaleAbs(cv.flip(b,1),alpha=.86),(5,5),1.1)
                ok,buf=cv.imencode('.jpg',b,[cv.IMWRITE_JPEG_QUALITY,68])
                check(ok,kind)
                b=cv.imdecode(buf,cv.IMREAD_COLOR)
            trials=[]
            for flip in (0,1):
                z=cv.flip(b,1) if flip else b
                d,p=np.bitwise_count(signatures(a)^signatures(z))
                n,area,H=geometric(local(a),local(z))
                score,coverage=aligned(a,z,H if n>=6 and area>=.001 else None)
                trials.append(dict(scene=s,control=kind,flip=flip,dh=int(d),ph=int(p),inliers=n,
                                   spread=round(area,5),ssim=round(score,5),coverage=round(coverage,4)))
            results.append(max(trials,key=lambda r:r['inliers']*np.sqrt(r['spread'])))
    save(HERE/'controls.csv',results)
    print('Controls',len(results))


if __name__=='__main__':
    main()
