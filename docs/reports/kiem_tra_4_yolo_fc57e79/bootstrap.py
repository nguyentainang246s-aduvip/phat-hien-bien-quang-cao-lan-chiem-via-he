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

# Cluster resampling by Roboflow base name; metric from saved per-image TP and confidence arrays
def boot(z,reps=500):
 names=z['names'].tolist()
 keys,g=np.unique([s.split('.rf.')[0]for s in names],return_inverse=True)
 counts=np.bincount(g,weights=z['label_counts'])
 # remove confidence ties by using the same ordering as the validation run
 ix=np.argsort(-z['conf'])
 tp=z['tp'][ix].astype(np.int32)
 ids=np.repeat(g,z['det_counts'])[ix]
 rp=[]
 for rep in range(reps+1):
  if rep: w=rng.multinomial(len(keys),np.full(len(keys),1/len(keys)))
  else:w=np.ones(len(keys),int)
  nt=counts@w
  valid=w[ids]>0;z1=w[ids][valid]
  sel=np.repeat(tp[valid],z1,axis=0)
  summ=sel.cumsum(0)
  p=summ/np.arange(1,len(summ)+1)[:,None]
  rc=summ/nt
  pr=np.maximum.accumulate(p[::-1],axis=0)[::-1]
  rp.append(np.mean([np.trapezoid(np.interp(grid,np.r_[0.,r,r[-1],1.],np.r_[1.,p,0.,0.]),grid)for r,p in zip(rc.T,pr.T)]))
 return np.array(rp)
grid=np.linspace(0,1,101)
records={}
for r in runs[::-1]:
 results={}
 for sp in ('train','val','test'):
  rng=np.random.default_rng(4200+['train','val','test'].index(sp))
  name=r.name+'_'+sp
  if not (out/(name+'.npz')).exists():continue
  dst=out/(name+'_resamples.npy')
  if not dst.exists():np.save(dst,boot(np.load(out/(name+'.npz'))))
  b=np.load(dst)
  m0=json.loads((out/(name+'.json')).read_text())['metrics']['metrics/mAP50-95(B)']
  assert abs(b[0]-m0)<.00001
  results[sp]=b
 if len(results)==3:
  records[r.name]={}
  for key,a,b in [('train_val','train','val'),('train_test','train','test')]:
   gaps=(results[a]-results[b])*100
   records[r.name][key]=[float(gaps[0]),*np.percentile(gaps[1:],[2.5,97.5]).tolist()]
  print(r.name,records[r.name],flush=True)
(out/'gaps.json').write_text(json.dumps(records,indent=2))
