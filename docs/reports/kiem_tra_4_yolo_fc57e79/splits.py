from pathlib import Path
import json,csv,hashlib,math,statistics,zipfile,re,collections,sys
import numpy as np
m=Path('artifacts/experiments/model_comparison')
ds=Path('data/datasets')
runs=[m/'results'/n for n in ['yolov8n_retrain_960','yolo11n_960','yolo12n_960','yolo26n_960']]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def info(r):
 with (r/'results.csv').open(encoding='utf-8-sig') as file:
  rr=csv.reader(file);keys=[k.strip() for k in next(rr)];x=np.array([[float(k) for k in row] for row in rr if row])
 return keys,x
import os,tempfile,shutil
out=Path(__file__).resolve().parent
work=Path(tempfile.gettempdir())/'audit4yolodatn_fc57e79_9121'
work.mkdir(exist_ok=True)
os.environ.update(YOLO_CONFIG_DIR=str(work/'yolo'),YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',OMP_NUM_THREADS='3',MKL_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MPLCONFIGDIR=str(work/'mpl'),YOLO_VERBOSE='False')

import cv2,itertools
cv2.setNumThreads(1)
data=ds/'v13_clean'
sp=['train','valid','test']
hashes={};images={};stems={};families={};records=[];feats={};cats=[]
def stem(fn):return fn.split('.rf.')[0]
def fam(fn):return re.sub(r'_[1-9]\d?_(jpg|png|jpeg)$',r'_\1',stem(fn),flags=re.I)
def read(p):return cv2.imdecode(np.fromfile(p,dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
with zipfile.ZipFile(ds/'v13_clean.zip') as archive:
 for s in sp:
  ps=sorted((data/s/'images').glob('*.jpg'));images[s]=ps;hashes[s]=[];stems[s]=[];families[s]=[];feats[s]=[]
  fail=collections.Counter();nf=0;ng=0;err=0;boxes=0;tiny=0
  for p in ps:
   raw=p.read_bytes();a=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
   if a is None:fail['decode']+=1;continue
   b=cv2.resize(a,(48,48),interpolation=cv2.INTER_AREA).astype('f')
   b=(b-b.mean())/(np.linalg.norm(b-b.mean())+1e-9)
   feats[s].append(b)
   label=data/s/'labels'/(p.stem+'.txt')
   lines=label.read_text(encoding='utf8').strip().splitlines() if label.exists() else []
   if not label.exists():fail['missing']+=1
   for e in (p,label):
    if e.exists() and archive.read(e.relative_to(data).as_posix())!=e.read_bytes():fail['zipdiff']+=1
   if not lines:nf+=1
   if len(set(lines))!=len(lines):fail['dup_label']+=1
   bx=[]
   for l in lines:
    try:
     c,x,y,w,h=map(float,l.split())
     assert c==0 and w>0 and h>0 and min(x,y,w,h)>=0 and max(x,y,w,h)<=1
    except Exception:fail['bad']+=1;continue
    boxes+=1
    if min(x-w/2,y-h/2,1-x-w/2,1-y-h/2)<-0.001:fail['outside']+=1
    if w*h*a.size*(960/max(a.shape))**2<32**2:tiny+=1
    for xx,yy,ww,hh in bx:
     ov=max(0,min(xx+ww/2,x+w/2)-max(xx-ww/2,x-w/2))*max(0,min(yy+hh/2,y+h/2)-max(yy-hh/2,y-h/2))
     if ov/(w*h+ww*hh-ov)>.95:fail['iou>.95']+=1
    bx.append((x,y,w,h))
   hsh=hashlib.sha256(raw).hexdigest()
   hashes[s].append(hsh);stems[s].append(stem(p.name));families[s].append(fam(p.name))
   records.append([s,p.name,stem(p.name),fam(p.name),hsh,len(lines),a.shape[1],a.shape[0]])
  feats[s]=np.stack(feats[s]);print(s,len(ps),len(set(hashes[s])),len(set(stems[s])),len(set(families[s])),nf,boxes,tiny,fail,'orphan',len(set(p.stem for p in (data/s/'labels').glob('*.txt'))-set(p.stem for p in ps)))
with open(out/'split_manifest.csv','w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows([['split','filename','base','family_heuristic','sha256','num_boxes','width','height']]+records)
for s,t in itertools.combinations(sp,2):
 f=feats[s].reshape(len(images[s]),-1);g=feats[t]
 sim=np.maximum(f@g.reshape(len(g),-1).T,f@g[:,:,::-1].reshape(len(g),-1).T)
 fam_common=set(families[s])&set(families[t])
 print(s,t,'exact',len(set(hashes[s])&set(hashes[t])),'stem',len(set(stems[s])&set(stems[t])),'family',len(fam_common),'overlap images',sum(k in fam_common for k in families[t]),'sim peaks',np.sort(sim.max(0))[-8:])
 for j in range(len(g)):
  k=families[t][j];which=[i for i,v in enumerate(families[s]) if k==v]
  for i in set(np.argsort(sim[:,j])[-3:])|set(which):
   cats.append([s,images[s][i].name,t,images[t][j].name,round(float(sim[i,j]),5),families[s][i]==k])
cats.sort(key=lambda x:-x[4])
with open(out/'candidates.csv','w',newline='',encoding='utf-8-sig') as f:csv.writer(f).writerows([['s1','img1','s2','img2','ncc','name_hint']]+cats)
for s,t in itertools.combinations(sp,2):
 seen=set();picked=[]
 for a,b,c,d,v,h in cats:
  if a!=s or c!=t or stem(d) in seen:continue
  seen.add(stem(d));picked.append([a,b,c,d,v,h])
  if len(picked)==8:break
 sheet=np.zeros((8*146,540,3),np.uint8)
 for k,(a,b,c,d,v,h) in enumerate(picked):
  for jj,(q,n) in enumerate([(a,b),(c,d)]):
   im=cv2.imdecode(np.fromfile(data/q/'images'/n,dtype=np.uint8),1)
   sheet[k*146:k*146+124,jj*270:jj*270+268]=cv2.resize(im,(268,124))
   cv2.putText(sheet,(q+' '+str(k+1)+' '+(str(v) if jj else n[:19])),(3+jj*270,k*146+141),0,.46,(255,255,255),1,cv2.LINE_AA)
 cv2.imwrite(str(out/(s+'_'+t+'.jpg')),sheet)
