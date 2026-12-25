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
import pickletools
from PIL import Image
cfg=[];allresults=[];lr=[];proof=[]
for r in runs:
 keys,x=info(r);bp=int(x[:,8].argmax());e=bp+1;n=len(x)
 p=dict(l.split(': ',1)for l in (r/'args.yaml').read_text().splitlines() if ': ' in l);cfg.append(p)
 org=Path('..')/(r.name+'_artifacts.zip')
 z=zipfile.ZipFile(org)
 lr.append(x[:,12:])
 i={'model':r.name,'epochs':n,'best':e,'delta':round(100*(x[-1,8]-x[bp,8]),4),'cols':keys,'first':x[0].tolist(),'peak':x[bp].tolist(),'last':x[-1].tolist(),'prev10':x[bp-9:e].mean(0).tolist(),'last10':x[-10:].mean(0).tolist(),'best_smooth10':float(np.convolve(x[:,8],np.ones(10)*.1,'valid').max()),'smooth_epoch_end':int(np.convolve(x[:,8],np.ones(10)*.1,'valid').argmax()+10),'lr_max':x[:,12:].max(0).tolist(),'epoch_ok':bool(np.array_equal(x[:,0],np.arange(1,n+1))),'finite':bool(np.isfinite(x).all()),'time_ok':bool(np.all(np.diff(x[:,1])>0)),'datapoints':int(x.size),'near_tail':[round(100*x[j:j+5,8].mean(),2)for j in range(n-25,n,5)],'params':p}
 i['archive_verified']={k:z.read(k)==(r/k).read_bytes()for k in ['results.csv','args.yaml','weights/best.pt','weights/last.pt']}
 for key in ['best','last']:
  path=r/'weights'/(key+'.pt')
  zz=zipfile.ZipFile(path);assert zz.testzip() is None
  b=zz.read(next(k for k in zz.namelist() if k.endswith('data.pkl')))
  st=[a for op,a,j in pickletools.genops(b) if b.find(b'train_metrics')<j<b.find(b'train_results') and op.name in ['BINUNICODE','BINFLOAT','BININT','BININT1','BININT2']]
  metric=dict(zip(st[::2],st[1::2]))
  ver=re.findall(rb'8\.4\.\d+',b)[0].decode()
  q=bp if key=='best' else n-1
  i[key+'_pt']={'sha256':sha(path),'version':ver,'metrics':metric,'match_csv':bool(np.allclose(x[q,5:12],[metric[a] for a in keys[5:12]],atol=.00001))}
  print(r.name,key,ver,metric['fitness'],i[key+'_pt']['match_csv'])
 print('smooth best/last10',i['smooth_epoch_end'],round(i['best_smooth10'],4),round(i['last10'][8],4),i['near_tail'],'archives',i['archive_verified'])
 allresults.append(i)
print('model deployed',sha(Path('models/best.pt'))==sha(runs[-1]/'weights/best.pt'))
print('different lr',[(lr[0][:len(a)]!=a).sum() for a in lr])
print('diff config',{k:[p.get(k)for p in cfg] for k in set.union(*[set(p) for p in cfg]) if len(set(p.get(k)for p in cfg))>1 and k not in ['save_dir','name','model','device','project']})
(out/'epoch_audit.json').write_text(json.dumps(allresults,indent=2))
# No model loading or unpickling required. 
sheet=Image.new('RGB',(950,1100),'white')
for k,r in enumerate(runs):
 for j,n in enumerate(['train_batch0.jpg','confusion_matrix.png']):
  im=Image.open(r/n);im.thumbnail((470,270));sheet.paste(im,(j*475,k*275))
sheet.save(out/'training_samples.jpg',quality=92)
