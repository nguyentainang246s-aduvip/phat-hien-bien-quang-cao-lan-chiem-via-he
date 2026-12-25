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

import cv2
cv2.setNumThreads(1)
data=ds/'v13_clean'
rows=list(csv.DictReader((out/'candidates.csv').open(encoding='utf-8-sig')))
def getim(s,n):
 return cv2.imdecode(np.fromfile(data/s/'images'/n,dtype=np.uint8),1)
def label(s,n):
 return [tuple(map(float,x.split()[1:])) for x in (data/s/'labels'/(n[:-4]+'.txt')).read_text().splitlines() if x.strip()]
def draw(s,n):
 im=getim(s,n); hh,ww=im.shape[:2]
 for x,y,w,h in label(s,n):
  cv2.rectangle(im,(int((x-w/2)*ww),int((y-h/2)*hh)),(int((x+w/2)*ww),int((y+h/2)*hh)),(0,210,255),max(2,ww//300))
 im=cv2.resize(im,(460,238))
 return im
sel=[];chosen=set()
for row in rows:
 s,n,t,l,v=row['s1'],row['img1'],row['s2'],row['img2'],float(row['ncc'])
 if s!='train' or v<.98 or l in chosen:continue
 a,b=[cv2.resize(cv2.cvtColor(getim(u,f),cv2.COLOR_BGR2GRAY),(384,256),interpolation=cv2.INTER_AREA) for u,f in [(s,n),(t,l)]]
 vec=[np.corrcoef(a.ravel(),i.ravel())[0,1] for i in (b,b[:,::-1])]
 chosen.add(l)
 sel.append([s,n,t,l,v,round(max(vec),6),int(np.argmax(vec)),len(label(s,n)),len(label(t,l))])
print('flagged',[(v[2],v[4:])for v in sel])
with (out/'near_pairs.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows([['splitA','imageA','splitB','imageB','NCC48','NCC384','flip','boxesA','boxesB']]+sel)
can=np.full((len(sel)*270,932,3),249,np.uint8)
for k,(s,n,t,l,v,v2,fl,_,__) in enumerate(sel):
 for j,(a,b) in enumerate([(s,n),(t,l)]):
  img=draw(a,b);x=466*j;y=270*k
  can[y+27:y+265,x:x+460]=img
  cv2.putText(can,f'{k+1}. {a} | '+b.split('.rf.')[0][:47],(x+2,y+19),0,.44,(10,10,10),1,cv2.LINE_AA)
cv2.imwrite(str(out/'near.jpg'),can,[cv2.IMWRITE_JPEG_QUALITY,93])
H=collections.defaultdict(list);flags=[]
for row in csv.DictReader((out/'split_manifest.csv').open(encoding='utf-8-sig')):
 s,n=row['split'],row['filename'];b=label(s,n)
 H[row['sha256']].append((s,n,b))
 for i,(x,y,w,h) in enumerate(b):
  for j,(xx,yy,ww,hh) in enumerate(b[:i]):
   ov=max(0,min(xx+ww/2,x+w/2)-max(xx-ww/2,x-w/2))*max(0,min(yy+hh/2,y+h/2)-max(yy-hh/2,y-h/2))
   ratio=ov/(w*h+ww*hh-ov)
   if ratio>.95:flags.append([s,n,i+1,j+1,ratio,b[i],b[j]])
print('suspicious labels',flags);print('exact duplicates with different labels',sum(len(set(str(x[2]) for x in v))>1 for v in H.values()))
with (out/'anomalies.json').open('w') as f:json.dump({'iou_above_95':flags,'exact_repeats':[[x[:2]for x in v] for v in H.values() if len(v)>1]},f,indent=2)
if flags:cv2.imwrite(str(out/'high_iou.jpg'),np.vstack([draw(q[0],q[1]) for q in flags]))
