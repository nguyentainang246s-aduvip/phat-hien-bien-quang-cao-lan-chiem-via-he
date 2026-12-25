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
import time,random
root=Path.cwd()
for sp in ['train','valid','test']:
 files=sorted((ds/'v13_clean'/sp/'images').glob('*.jpg'))
 if sp=='train':files=sorted(random.Random(42).sample(files,267))
 assert len(files)==267
 for sub in ['images','labels']:(work/sp/sub).mkdir(exist_ok=True,parents=True)
 for f in files:
  for a in [f, f.parent.parent/'labels'/(f.stem+'.txt')]:
   if a.exists():shutil.copyfile(a,work/sp/a.parent.name/a.name)
 (out/(sp+'_files.txt')).write_text('\n'.join(f.name for f in files),encoding='utf8')
(work/'data.yaml').write_text("path: "+work.as_posix()+"\ntrain: train/images\nval: valid/images\ntest: test/images\nnames: ['bien-quang-cao']\n")
import torch,ultralytics
from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionValidator
torch.set_num_threads(3)
print('python',sys.version,'torch',torch.__version__,'ultralytics',ultralytics.__version__,flush=True)
os.chdir(work)
class Collect(DetectionValidator):
 def get_stats(self):
  s=self.metrics.stats
  arrays={k:np.concatenate(v,axis=0) for k,v in s.items() if len(v)}
  arrays['det_counts']=np.array([len(x) for x in s['conf']])
  arrays['label_counts']=np.array([len(x) for x in s['target_cls']])
  arrays['names']=np.array([Path(x).name for x in self.dataloader.dataset.im_files])
  np.savez_compressed(out/(tag+'.npz'),**arrays)
  return super().get_stats()
for r in runs[::-1]:
 for sp in ['val','train','test']:
  tag=r.name+'_'+sp
  if (out/(tag+'.json')).exists():continue
  print('Start',tag,time.asctime(),flush=True)
  st=time.time()
  model=YOLO(str(root/r/'weights/best.pt'))
  res=model.val(validator=Collect,data=str(work/'data.yaml'),split=sp,imgsz=960,device='cpu',batch=1,workers=0,rect=True,half=False,conf=0.001,iou=0.7,nms=None,plots=False,verbose=False,project=str(work/'runs'),name=tag,save_json=False)
  row=dict(model=r.name,split=sp,seconds=time.time()-st,metrics={k:float(v) for k,v in res.results_dict.items()},instances=int(res.nt_per_class.sum()),sha=sha(root/r/'weights/best.pt'))
  print(row,flush=True)
  (out/(tag+'.json')).write_text(json.dumps(row,indent=2))
  del res,model
  import gc
  gc.collect()
