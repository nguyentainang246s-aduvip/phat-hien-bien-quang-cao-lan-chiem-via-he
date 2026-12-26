"""Read-only inputs. Run from project root, outputs in this report and artifacts/runs."""
import csv
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT/'artifacts/runs/audit_26_6_41'
DATA = ROOT/'data/datasets/v15_1_final'
REPORT = HERE.parent/'muc_26_6_22_2'
META = HERE.parent/'muc_26_6_37/inputs.json'
GT = ROOT/'configs/ground_truth/v1.1/labels.json'
ANCHOR = HERE.parent/'muc_13_4/anchors.json'
EXTRA = HERE.parent/'muc_13_5/references.json'
cv.setNumThreads(1)
cv.setRNGSeed(41)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(path, data):
    with path.open('w', encoding='utf8', newline='') as f:
        out = csv.DictWriter(f, list(data[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(data)


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def image(r):
    return DATA/r['subset']/'images'/r['file']


def decode(p):
    return cv.imdecode(np.frombuffer(p.read_bytes(),dtype=np.uint8),cv.IMREAD_COLOR)


def partition(r):
    return r['subset'].split('/')[0]


def sources():
    # Optional, locally available candidate source stills. No directory recursion.
    pools = [ROOT/'data/images', ROOT.parent/'anhtest', ROOT.parent/'anhtest2',
             ROOT.parent, ROOT.parent/'anhchuacat', ROOT.parent/'data']
    for folder in pools:
        if not folder.exists():
            continue
        for p in sorted(folder.iterdir()):
            if folder == ROOT.parent and not p.name.startswith(('Gemini_Generated_Image_', 'ChatGPT Image Sep 30,')):
                continue
            if p.is_file() and p.suffix.lower() in {'.png','.jpg','.jpeg','.webp'}:
                yield p


def signatures(a):
    g = cv.cvtColor(a, cv.COLOR_BGR2GRAY)
    s = cv.resize(g, (9,8), interpolation=cv.INTER_AREA)
    d = cv.dct(cv.resize(g,(32,32),interpolation=cv.INTER_AREA).astype(np.float32))[:8,:8]
    return np.packbits([s[:,1:]>s[:,:-1],d>np.median(d)]).view(np.uint64)


def pixels(a):
    return hashlib.sha256(str(a.shape).encode()+a.tobytes()).hexdigest()


def labels(r):
    p = DATA/r['subset']/'labels'/Path(r['file']).with_suffix('.txt')
    check(sha(p)==r['label_sha256'],p)
    w,h = int(r['width']),int(r['height'])
    boxes = []
    for line in p.read_text().splitlines():
        if not line.strip():
            continue
        c,x,y,b,d = map(float,line.split())
        check(c==0 and 0<=x<=1 and 0<=y<=1 and 0<b<=1 and 0<d<=1,p)
        boxes.append([max(0,int((x-b/2)*w)),max(0,int((y-d/2)*h)),
                      min(w,int(np.ceil((x+b/2)*w))),min(h,int(np.ceil((y+d/2)*h)))])
    check(len(boxes)==int(r['boxes']),r)
    return boxes


def refs(scene, frame):
    if not scene.startswith('S'):
        for r in read(GT)['ground_truth_items']:
            if r['video_id']==scene:
                yield r['object_id'],r['approx_box_xyxy']
        return
    s = scene[1:]
    for i,(_,b) in enumerate(read(ANCHOR)[s],1):
        yield f'{s}.{i}',b
    e = read(EXTRA)
    for i,t in enumerate([t for t in e['extra'] if t[0]==s],1):
        yield f'{s}.X{i}',t[3]
    if s==e['moving']['scene']:
        path=np.array(e['moving']['frames_xyxy'])
        if frame<=path[-1,0]:
            yield s+'.M',[round(float(np.interp(frame,path[:,0],v))) for v in path.T[1:]]


def local(a):
    g = cv.cvtColor(a,cv.COLOR_BGR2GRAY)
    scale = 544/max(g.shape)
    g = cv.resize(g,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA)
    kp,ds = cv.SIFT_create(nfeatures=360).detectAndCompute(g,None)
    if not kp:
        return np.empty((0,2),np.float32),np.empty((0,128),np.uint8)
    xy=np.float32([k.pt for k in kp])/np.float32([g.shape[1],g.shape[0]])
    return xy,ds.astype(np.uint8)


def prepare():
    CACHE.mkdir(exist_ok=True,parents=True)
    m = rows(REPORT/'manifest.csv')
    cases = read(META)['cases']
    check(len(m)==2069 and len(cases)==13, 'unexpected corpus')
    check({image(r) for r in m}==set(DATA.rglob('*.jpg')), 'different file list')
    check(len(set(r['image_sha256'] for r in m))==len(m),'identical v15 files')
    pics,seen=[],{}
    for p in sources():
        digest=sha(p)
        pics.append(dict(alias=seen.setdefault(digest,f'P{len(seen):04}'),path=str(p),sha=digest))
    save(CACHE/'paths.csv',pics)
    files, descriptors, points, lengths = [],[],[],[]
    # Keep optional candidate paths out of the published tables.
    unique={p['alias']:p for p in pics}
    def extract(pair):
        i,r=pair
        direct=i<len(m)
        p=image(r) if direct else Path(r['path'])
        a=decode(p)
        check(a is not None,p)
        if direct:
            check(sha(p)==r['image_sha256'] and a.shape[:2]==(int(r['height']),int(r['width'])),p)
            labels(r)
        key=r['file'] if direct else r['alias']
        pt,ds=local(a)
        d,h=signatures(a)
        return pt,ds,dict(id=key,subset=r['subset'] if direct else 'candidate',sha=r.get('image_sha256',r.get('sha')),
                          pixels=pixels(a),dhash=int(d),phash=int(h),features=len(pt))
    with ThreadPoolExecutor(4) as pool:
      for i,(pt,ds,item) in enumerate(pool.map(extract,enumerate(m+list(unique.values())))):
        descriptors.append(ds)
        points.append(pt)
        lengths.append(len(pt))
        files.append(item)
        if i%400==0:
            print('Images',i,flush=True)
    save(HERE/'images.csv',files)
    np.savez(CACHE/'features.npz',xy=np.vstack(points),ds=np.vstack(descriptors),n=lengths)
    frames=[]
    for scene,c in cases.items():
        p=ROOT/c['video']
        check(sha(p)==c['sha'],scene)
        cap=cv.VideoCapture(str(p))
        check(cap.get(cv.CAP_PROP_FPS)==c['fps'],scene)
        for f in range(1,c['frames']+1):
            ok,a=cap.read()
            check(ok and a.shape[:2]==(c['height'],c['width']),scene)
            if f in (1,c['frames']//2,c['frames']):
                cv.imwrite(str(CACHE/f'{scene}_{f}.png'),a)
            x,y=signatures(a)
            b=cv.flip(a,1)
            u,v=signatures(b)
            frames.append(dict(scene=scene,frame=f,pixels=pixels(a),mirror=pixels(b),
                               dhash=int(x),phash=int(y),dh_flip=int(u),ph_flip=int(v)))
        check(not cap.read()[0],scene)
        cap.release()
        print(scene,flush=True)
    save(HERE/'frames.csv',frames)
    print('Files',len(files),len(pics),'Frames',len(frames),flush=True)


if __name__=='__main__':
    prepare()
