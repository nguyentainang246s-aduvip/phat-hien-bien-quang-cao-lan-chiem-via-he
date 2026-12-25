"""Data-only smoke test. No weights, training or inference."""
from pathlib import Path
import os, sys, json
here=Path(__file__).resolve().parent
root=here.parents[2]
os.environ['YOLO_CONFIG_DIR']=str(root/'artifacts/runs/v15_loader_check')
os.environ['YOLO_OFFLINE']='true'
sys.path[:0]=[str(here.parent/'muc_26_5'),str(here.parent/'muc_26_4')]
sys.path.append(str(root/"artifacts/runs/verify_26_4_local"))
import torch, torchvision, ultralytics
from ultralytics.data.utils import check_det_dataset
from pairdata import SquareData

torch.set_num_threads(1)
base=root/'data/datasets/v15_1_final'
config=check_det_dataset(str(base/'data.yaml'),autodownload=False)
report=dict(torch=torch.__version__,torchvision=torchvision.__version__,ultralytics=ultralytics.__version__)
for part,n,b in [('train',1448,4403),('val',198,598)]:
    images=Path(config[part])
    s=SquareData(images,ssd=True)
    y=SquareData(images,ssd=False)
    if len(s)!=n or s.paths!=y.paths:
        raise ValueError(part)
    total=0
    for i in range(n):
        image,label=s[i]
        rec=y[i]
        if not (image.shape==rec['img'].shape==(3,320,320) and
                torch.all(label['labels']==1) and torch.all(rec['cls']==0) and
                len(label['labels'])==len(rec['bboxes'])):
            raise ValueError(s.paths[i])
        xy=rec['bboxes']*320
        xyxy=torch.cat((xy[:,:2]-xy[:,2:]/2,xy[:,:2]+xy[:,2:]/2),1).clamp(0,320)
        if not torch.allclose(label['boxes'],xyxy,atol=0.0001):
            raise ValueError(s.paths[i])
        total+=len(label['labels'])
    if total!=b:
        raise ValueError(total)
    report[part]=dict(images=n,boxes=total)
print(report)
(here/'loader_check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
