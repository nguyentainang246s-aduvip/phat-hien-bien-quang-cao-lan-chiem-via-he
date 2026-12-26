"""Retrieve nearest full scenes and sign-level matches, independently of SIFT."""
from match41 import *
from functools import lru_cache

manifest={r['file']:r for r in rows(REPORT/'manifest.csv')}


@lru_cache(10)
def get(p):
    return decode(p)


def pair(r):
    frame=int(r['frame'])
    a=get(CACHE/f"{r['scene']}_{frame}.png")
    meta=manifest[r['id']]
    b=get(image(meta))
    if r['object']!='scene':
        x,y,u,v=dict(refs(r['scene'],frame))[r['object']]
        a=a[y:v,x:u]
        x,y,u,v=labels(meta)[int(r['box'])-1]
        b=b[y:v,x:u]
    return cv.flip(a,1) if int(r['flip']) else a,b


def sim(a,b):
    def gray(z):
        return cv.resize(cv.cvtColor(z,cv.COLOR_BGR2GRAY),(96,96),interpolation=cv.INTER_AREA)
    return round(ssim(gray(a),gray(b)),5)


def main():
    raw=np.load(CACHE/'embeddings.npz')
    keys=raw['keys'].tolist()
    x=raw['x']
    groups=defaultdict(list)
    db=defaultdict(list)
    for i,k in enumerate(keys):
        fields=k.split(':')
        if len(fields)<3:
            db[len(fields),partition(manifest[fields[0]])].append(i)
        else:
            groups[fields[0],fields[3] if len(fields)==4 else 'scene'].append(i)
    result=[]
    for (kind,split),pool in db.items():
        queries=[i for (s,obj),ii in groups.items() if (obj=='scene')==(kind==1) for i in ii]
        scores=x[queries]@x[pool].T
        indices={v:i for i,v in enumerate(queries)}
        for (scene,obj),ii in groups.items():
            if ii[0] not in indices:
                continue
            ranks=scores[[indices[i] for i in ii]]
            for rank,j in enumerate(np.argsort(-ranks.max(axis=0),kind='stable')[:3],1):
                q=int(np.argmax(ranks[:,j]))
                frame,flip=keys[ii[q]].split(':')[1:3]
                name,_,box=keys[pool[j]].partition(':')
                r=dict(scene=scene,object=obj,subset=split,rank=rank,frame=frame,flip=flip,
                       id=name,box=box,cosine=round(float(ranks[q,j]),6))
                result.append(r)
    for r in sorted(result,key=lambda t:t['id']):
        a,b=pair(r)
        r['ssim']=sim(a,b)
        r['short_px']=min(a.shape[:2])
    save(HERE/'regions.csv',result)
    print(len(result),'ranks',len(groups),'groups',flush=True)


if __name__=='__main__':
    main()
