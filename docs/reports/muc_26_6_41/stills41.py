"""Retrieval using the closest available stills rather than decoded video frames."""
from match41 import *
import re


def main():
    dataset=rows(REPORT/'manifest.csv')
    all_files=rows(HERE/'images.csv')
    db=all_files[:len(dataset)]
    extra=all_files[len(dataset):]
    paths={r['alias']:Path(r['path']) for r in rows(CACHE/'paths.csv')}
    hashes=lambda files: np.array([[int(r['dhash']),int(r['phash'])] for r in files],np.uint64)
    candidates=hashes(extra)
    ds=hashes(db)
    queries={}
    source=[]
    for scene in read(META)['cases']:
        a=decode(CACHE/f'{scene}_1.png')
        dist=np.bitwise_count(signatures(a)^candidates).sum(axis=1)
        for i in np.where(dist<=max(22,dist.min()))[0]:
            uid=extra[i]['id']
            b=decode(paths[uid])
            n,area,H=geometric(local(a),local(b))
            score,coverage=aligned(a,b,H if n>=6 and area>=.001 else None)
            row=dict(scene=scene,alias=uid,filename=paths[uid].name,dh_ph=int(dist[i]),inliers=n,
                     spread=round(area,5),ssim=round(score,5),coverage=round(coverage,5))
            source.append(row)
            for flip in (0,1):
                queries[uid,flip]=local(cv.flip(b,1) if flip else b)
    save(HERE/'stills.csv',source)
    print('Stills',len(source),flush=True)
    cv.setRNGSeed(41)
    features,_,votes=feature_search(db,queries)
    out=[]
    for row in source:
        uid=row['alias']
        a=decode(paths[uid])
        dist=np.bitwise_count(np.stack([signatures(a),signatures(cv.flip(a,1))])[:,None]^ds).sum(axis=2).min(axis=0)
        v=votes[[i for i,k in enumerate(queries) if k[0]==uid]].max(axis=0)
        norm=lambda s: re.sub('[^a-z0-9]','',s.lower())
        stem=norm(paths[uid].stem)
        token=re.search(r'Generated_Image_(\w{16})',paths[uid].name)
        for split in ['train','valid','test','reserve']:
            ids=[i for i,r in enumerate(dataset) if partition(r)==split]
            names=[i for i in ids if stem in norm(dataset[i]['source_file']) or
                   (token and token[1] in dataset[i]['source_file'])]
            pool=set(sorted(ids,key=lambda i:dist[i])[:4]+sorted(ids,key=lambda i:-v[i])[:4]+names)
            pool.update(i for i in ids if dist[i]<=22 or v[i]>=12)
            for i in sorted(pool):
                trials=[(*geometric(queries[uid,f],features(i)),f) for f in (0,1)]
                n,area,h,flip=max(trials,key=lambda t:t[0]*np.sqrt(t[1]))
                out.append(dict(scene=row['scene'],alias=uid,subset=split,id=db[i]['id'],
                                filename_match=int(i in names),dh_ph=int(dist[i]),sift_votes=int(v[i]),
                                inliers=n,spread=round(area,5),mirror=flip))
    save(HERE/'still_pairs.csv',out)
    print('Checked',len(out))


if __name__=='__main__':
    main()
