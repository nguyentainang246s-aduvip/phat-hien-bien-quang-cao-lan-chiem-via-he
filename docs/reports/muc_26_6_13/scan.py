"""Recompute data lineage and distributions without using test images for analysis."""
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib, csv, json, re, math
import cv2
import numpy as np
import yaml

D = Path(__file__).resolve().parent
R = D.parent
BASE = D.parents[2]/'data/datasets'
OLD, MID, NEW = 'v13_clean', 'v13_7', 'v14_final'
MF = R/'kiem_toan_v13_7/manifest.csv'


def check(ok, info):
    if not ok:
        raise ValueError(info)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def rows(file):
    with file.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(name, values):
    (D/name).write_text(json.dumps(values, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def table(name, values):
    with (D/name).open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.DictWriter(f, fieldnames=list(values[0]))
        out.writeheader()
        out.writerows(values)


def label(version,split,name):
    return BASE/version/split/'labels'/(Path(name).stem+'.txt')


def boxes(file):
    data = []
    for line in file.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        cls, x,y,w,h = map(float,line.split())
        check(cls==0 and all(0<=a<=1 for a in (x,y,w,h)) and min(w,h)>0, file)
        data.append((x,y,w,h))
    return data


def sizes(data,w,h):
    return [min(b[2]*w,b[3]*h)*640/max(w,h) for b in data]


def inspect(arg):
    v,s,name = arg
    file = BASE/v/s/'images'/name
    txt = label(v,s,name)
    data = boxes(txt)
    buf = file.read_bytes()
    im = cv2.imdecode(np.frombuffer(buf,np.uint8),cv2.IMREAD_COLOR)
    h,w = im.shape[:2]
    side = sizes(data,w,h)
    border = [min(x-a/2,y-b/2,1-x-a/2,1-y-b/2) for x,y,a,b in data]
    rec = dict(version=v, split=s, name=name, sha=hashlib.sha256(buf).hexdigest(),
               label=sha(txt), width=w, height=h, boxes=len(data), negative=int(not data),
               multi=int(len(data)>=2), repeats=len(data)-len(set(data)),
               overflow=sum(x < -1e-6 for x in border), worst=max([0]+[-x for x in border]),
               lt8=sum(x<8 for x in side), lt16=sum(x<16 for x in side),
               lt32=sum(x<32 for x in side), lt16_at960=sum(1.5*x<16 for x in side))
    gray = None
    if v==OLD:
        gray=cv2.resize(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(256,160),interpolation=cv2.INTER_AREA)
    return rec,gray


# Filename family rules from ../kiem_toan_v13_7/groups.py. Applied also to the 108 earlier removals.
def family(name):
    n=name.split('.rf.')[0]
    if n.startswith('Gemini_Generated_Image_'):
        return n[:len('Gemini_Generated_Image_')+16]
    if n.startswith(('ChatGPT-Image-','0c65dbaf-')):
        return re.sub(r'_\d+_(png|jpg|jpeg)$','',n)
    if n.startswith(('Bon-','Canh-','Man-','Can-canh-')):
        return re.sub(r'\d?_png$','',n)
    if n.startswith('cctv_'):
        return n.split('angle_')[0]
    if n.startswith('Duck-ai-'):
        return re.sub(r'-\d+-_jpeg$','_jpeg',n)
    return ''


def norm(g):
    v=g.astype('float32').reshape(len(g),-1)
    v-=v.mean(axis=1,keepdims=True)
    return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-6)


def link(old,grays):
    parents=list(range(len(old)))
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    def join(i,j):
        a,b=sorted([root(i),root(j)])
        parents[b]=a
    seen={}
    for i,r in enumerate(old):
        for field,key in [('hash',r['sha']),('family',family(r['name'])),('manifest',r['source'])]:
            if key:
                join(i,seen.setdefault((field,key),i))
    small=np.array([cv2.resize(g,(48,32),interpolation=cv2.INTER_AREA) for g in grays])
    normalized=norm(small)
    full=norm(grays)
    pairs=[]
    for flip in (0,1):
        score=normalized@(norm(small[:,:,::-1]) if flip else normalized).T
        other=norm(grays[:,:,::-1]) if flip else full
        for i,j in zip(*np.where(np.triu(score>=.72,k=1))):
            ncc=round(float(full[i]@other[j]),6)
            if ncc>=.85:
                join(int(i),int(j))
                if old[i]['split']!=old[j]['split']:
                    pairs.append(dict(train=old[i]['name'],valid=old[j]['name'],flip=flip,ncc=ncc,
                                      train_kept=int(old[i]['action']=='keep'),valid_kept=int(old[j]['action']=='keep')))
    for i,r in enumerate(old):
        r['extended_group']=root(i)
    return pairs


def stats(rs):
    out={k:sum(r[k] for r in rs) for k in ('boxes','negative','multi','repeats','overflow','lt8','lt16','lt32','lt16_at960')}
    for k in ('sha','source','twin','extended_group'):
        out[k]=len({r[k] for r in rs if r[k]!=''})
    return dict(images=len(rs), **out, images_small=sum(r['lt16']>0 for r in rs),
                groups_small=len({r['extended_group'] for r in rs if r['lt16']}),
                worst=max([0]+[r['worst'] for r in rs]))


def main():
    cv2.setNumThreads(1)
    p=yaml.safe_load((R/'muc_26_3/protocol.yaml').read_bytes())['dataset']
    check(sha(MF)==p['manifest_sha256'],'manifest')
    manifest={(r['split'],r['filename']):r for r in rows(MF)}
    jobs=[]
    test={}
    for v in (OLD,MID,NEW):
        cfg=yaml.safe_load((BASE/v/'data.yaml').read_bytes())
        check(cfg['nc']==1 and cfg['names']=={0:'bien-quang-cao'},v)
        for s in ('train','valid','test'):
            folder=BASE/v/s
            check(cfg['val' if s=='valid' else s]==s+'/images',s)
            names=sorted(f.name for f in (folder/'images').iterdir())
            check(all(n.endswith('.jpg') for n in names) and len(set(names))==len(names),v)
            check({Path(n).stem+'.txt' for n in names}=={f.name for f in (folder/'labels').iterdir()},s)
            if v!=OLD:
                check(set(names)=={n for (split,n),m in manifest.items() if split==s and
                                  (v==MID or m['action']=='keep')},(v,s))
            if s=='test':
                test[v]=set(names)
            else:
                jobs.extend((v,s,n) for n in names)
    check(test[NEW]<=test[MID]==test[OLD], 'test lineage')
    bykey={}
    gray=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r,g in pool.map(inspect,jobs):
            key=r['split'],r['name']
            m=manifest.get(key,{})
            r.update(action=m.get('action','before_v13_7'),source=m.get('source_id',''),twin=m.get('twin_id',''))
            if m:
                check(m['image_sha256']==r['sha'] and (int(m['width']),int(m['height']))==(r['width'],r['height']),key)
            if r['version']!=OLD:
                target='new' if r['version']==NEW else 'old'
                check(r['label']==m[target+'_label_sha256'] and r['boxes']==int(m[target+'_n']),key)
                check((OLD,*key) in bykey, key)
            else:
                gray.append(g)
            bykey[(r['version'],*key)]=r
    old=[r for r in bykey.values() if r['version']==OLD]
    print('Decoded',len(bykey),flush=True)
    pairs=link(old,np.array(gray))
    for (v,s,n),r in bykey.items():
        r['extended_group']=bykey[OLD,s,n]['extended_group']
    summary=[]
    for v in (OLD,MID,NEW):
        for s in ('train','valid'):
            rs=[r for (a,b,n),r in bykey.items() if (a,b)==(v,s)]
            summary.append(dict(version=v,split=s,**stats(rs)))
            if v==NEW:
                t=summary[-1]
                check([t[k] for k in ('images','boxes','negative','source','lt16')]==p['counts'][s],s)
    actions=[]
    for s in ('train','valid'):
        for k in sorted({r['action'] for r in old if r['split']==s}):
            actions.append(dict(split=s,action=k,**stats([r for r in old if r['split']==s and r['action']==k])))
    table('inventory.csv',list(bykey.values()))
    table('split_stats.csv',summary)
    table('removed.csv',actions)
    if pairs:
        table('cross_pairs.csv',pairs)
    print('Cross pairs',len(pairs),'test names only',list(map(len,test.values())))
    print(*summary,sep='\n')


if __name__=='__main__':
    main()
