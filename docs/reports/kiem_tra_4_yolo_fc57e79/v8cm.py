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
import torch,ultralytics
from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionValidator
from ultralytics.utils.metrics import ConfusionMatrix
torch.set_num_threads(3)
root=Path.cwd()
os.chdir(work)
class CM(DetectionValidator):
 def init_metrics(self,model):
  super().init_metrics(model)
  self.cc={v:ConfusionMatrix(names=self.names,task='detect') for v in (0.001,0.01,0.05,0.1,0.2,0.25,0.4)}
 def update_metrics(self,preds,batch):
  super().update_metrics(preds,batch)
  for k,pred in enumerate(preds):
   pb=self._prepare_batch(k,batch)
   pn=self._prepare_pred(pred)
   for v,m in self.cc.items():m.process_batch(pn,pb,conf=v,iou_thres=.45)
 def get_stats(self):
  q={k:c.matrix.tolist() for k,c in self.cc.items()}
  print(q,flush=True);(out/'v8matrix.json').write_text(json.dumps(q,indent=2))
  return super().get_stats()
model=YOLO(str(root/runs[0]/'weights/best.pt'))
model.val(validator=CM,data=str(work/'data.yaml'),split='val',imgsz=960,device='cpu',batch=1,workers=0,rect=True,half=False,conf=.001,iou=.7,nms=None,plots=False,verbose=False,project=str(work/'runs'),name='cm_v8n')
