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

table=[];gaps=[]
pairs=list(csv.DictReader((out/'near_pairs.csv').open(encoding='utf-8-sig')))
rows=list(csv.DictReader((out/'split_manifest.csv').open(encoding='utf-8-sig')))
g={row['filename']:row for row in rows}
def ap(t,total):
 if total==0 or not len(t):return 0.
 cum=np.cumsum(t,axis=0);rc=cum/total;pr=cum/np.arange(1,len(t)+1)[:,None]
 pr=np.maximum.accumulate(pr[::-1],axis=0)[::-1]
 grid=np.linspace(0,1,101)
 return float(np.mean([np.trapezoid(np.interp(grid,np.r_[0.,r,r[-1],1.],np.r_[1.,p,0.,0.]),grid)for r,p in zip(rc.T,pr.T)]))
for r in runs:
 for split in ['val','train','test']:
  tag=r.name+'_'+split
  if not (out/(tag+'.json')).exists():continue
  meta=json.loads((out/(tag+'.json')).read_text());z=np.load(out/(tag+'.npz'))
  names=z['names'].tolist()
  assert len(names)==267 and len(set(names))==267 and all(int(g[n]['num_boxes'])==l for n,l in zip(names,z['label_counts']))
  assert set(names)==set((out/(('valid' if split=='val' else split)+'_files.txt')).read_text().splitlines())
  co=z['conf'];ix=np.argsort(-co);tp=z['tp'][ix];nlabels=z['label_counts'];ids=np.repeat(np.arange(len(names)),z['det_counts'])[ix]
  assert np.isfinite(co).all() and np.all((co>=0)&(co<=1))
  target=meta['metrics']['metrics/mAP50-95(B)']
  assert abs(ap(tp,nlabels.sum())-target)<.00001,(tag,ap(tp,nlabels.sum()),target)
  def filtered(keep):
   w=np.array([i in keep for i in names]);new=ap(tp[w[ids]],nlabels[w].sum())
   return [int(w.sum()),new]
  keep=[n for n in names if n not in {p['imageB'] for p in pairs}]
  removed=filtered(set(keep));basis={};seen=set()
  for n in sorted(names):
   h=g[n]['sha256']
   if h in seen:continue
   seen.add(h)
   if n in keep:basis.setdefault(g[n]['base'],n)
  one=filtered(set(basis.values()))
  vals={}; 
  for t in [.001,.25,.5]:
   mask=co[ix]>=t;true=int(tp[mask,0].sum());vals[str(t)]=[true,int(mask.sum()-true),int(nlabels.sum()-true)]
  table.append({'model':r.name,'split':split,'total':len(names),'labels':int(nlabels.sum()),'map':target,'map50':meta['metrics']['metrics/mAP50(B)'],'fixed':vals,'remove_flagged':removed,'one_per_base':one})
  print(tag,round(100*target,2),vals['0.25'],removed[0],round(100*removed[1],2),one[0],round(100*one[1],2),flush=True)
(out/'comparison.json').write_text(json.dumps(table,indent=2))
