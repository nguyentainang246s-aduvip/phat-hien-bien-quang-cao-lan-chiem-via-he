"""One image transform for both detectors. Torchvision class 1 is YOLO class 0."""
from pathlib import Path
from urllib.parse import urlparse

import cv2
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision.models.detection import (ssdlite320_mobilenet_v3_large,
                                           SSDLite320_MobileNet_V3_Large_Weights)
from ultralytics.data.dataset import YOLODataset
from scoring26 import letterbox, decode, ap, require, write
import hashlib


class SquareData(Dataset):
    collate_fn = staticmethod(YOLODataset.collate_fn)
    rect = False

    def __init__(self, images, flip=0., ssd=False):
        self.paths = sorted(Path(images).iterdir())
        self.flip, self.ssd = flip, ssd
        self.labels = []
        for path in self.paths:
            label = (path.parent.parent/"labels"/path.name).with_suffix(".txt")
            rows = np.array([line.split() for line in label.read_text().splitlines()],
                            dtype=np.float32).reshape(-1,5)
            require(np.isfinite(rows).all() and (rows[:,0]==0).all() and (rows[:,3:]>0).all(), label)
            self.labels.append(dict(cls=rows[:,:1],bboxes=rows[:,1:],im_file=str(path)))

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        path = self.paths[i]
        im = cv2.imread(str(path))
        require(im is not None, path)
        h,w = im.shape[:2]
        arr,(g,l,t) = letterbox(im,320,114)
        x = torch.from_numpy(arr[0])
        boxes = torch.from_numpy(self.labels[i]["bboxes"])*torch.tensor([w,h,w,h])*g
        boxes[:,:2] += torch.tensor([l,t])
        if self.flip and torch.rand(()).item() < self.flip:
            x = x.flip(2)
            boxes[:,0] = 320-boxes[:,0]
        if self.ssd:
            center,half = boxes[:,:2],boxes[:,2:]/2
            xyxy = torch.cat([center-half,center+half],dim=1).clamp_(0,320)
            require((xyxy[:,2:]>xyxy[:,:2]).all(),path)
            return x,dict(boxes=xyxy,labels=torch.ones(len(boxes),dtype=torch.int64))
        return dict(img=(x*255).round().byte(),im_file=str(path),ori_shape=(h,w),
                    ratio_pad=((g,g),(l,t)),resized_shape=(320,320),cls=torch.zeros(len(boxes),1),
                    bboxes=boxes/320,batch_idx=torch.zeros(len(boxes)))


def build_ssd(p):
    s,m = p["ssdlite"],p["metrics"]
    model = ssdlite320_mobilenet_v3_large(weights=None,weights_backbone=None,
            num_classes=s["num_classes"], topk_candidates=s["topk_candidates"],
            detections_per_img=m["max_predictions"], score_thresh=m["ap_min_score"],
            nms_thresh=m["nms_iou"])
    require(all(t.requires_grad for t in model.backbone.parameters()),"Frozen SSD backbone")
    return model


def coco_ssd():
    weights=SSDLite320_MobileNet_V3_Large_Weights.COCO_V1
    state=weights.get_state_dict(progress=True,check_hash=True,weights_only=True)
    path=Path(torch.hub.get_dir())/"checkpoints"/Path(urlparse(weights.url).path).name
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    require(digest=="a79551df90c79834bcd3bb3845ef9d966b5449a3a9b2833ae8404778ca5d65d2",
            "Sai SHA-256 SSDLite COCO_V1")
    print("COCO SSD",digest)
    return state,path


def transfer(model,state):
    prefix = "head.classification_head."
    own = model.state_dict()
    keep = {k:v for k,v in state.items() if not k.startswith(prefix)}
    require(set(keep)=={k for k in own if not k.startswith(prefix)},"Unexpected COCO state")
    missing,extra = model.load_state_dict(keep,strict=False)
    expected = {k for k in own if k.startswith(prefix) and not k.endswith("num_batches_tracked")}
    require(set(missing)==expected and not extra,"Unexpected missing SSD keys")
    return len(keep)


class SSDOutput(torch.nn.Module):
    """Fixed batch of one. Torchvision already applied NMS. Convert foreground 1 to 0."""
    def __init__(self,model):
        super().__init__()
        self.detector=model

    def forward(self,x):
        y=self.detector([x[0]])[0]
        return torch.cat((y["boxes"],y["scores"][:,None],(y["labels"][:,None]-1).float()),1)[None]


def export_ssd(model, path):
    import onnx
    import onnxruntime as ort
    wrapper=SSDOutput(model.cpu().float()).eval()
    example=torch.rand(1,3,320,320)
    with torch.no_grad():
        torch.onnx.export(wrapper,example,str(path),opset_version=18,dynamo=False,
                          input_names=["images"],output_names=["detections"],
                          dynamic_axes={"detections":{1:"detections_count"}})
    onnx.checker.check_model(str(path))
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    sess=ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])
    inp=sess.get_inputs()[0]
    require(inp.type=="tensor(float)" and inp.shape==[1,3,320,320],"SSD input")
    for x in (example,torch.zeros_like(example)):
        y=sess.run(None,{"images":x.numpy()})[0]
        require(y.ndim==3 and y.shape[0]==1 and y.shape[2]==6 and np.isfinite(y).all()
                and (y[:,:,5]==0).all(),"SSD output")
    return wrapper,sess


def collate(batch):
    images,targets=zip(*batch)
    return list(images),list(targets)


@torch.inference_mode()
def valid_ap(model,gt,data,metrics,device):
    model.eval()
    rows=[]
    for im in gt["images"]:
        arr,meta=letterbox(cv2.imread(str(data/"valid/images"/im["file_name"])),320,114)
        d=model([torch.from_numpy(arr[0]).to(device)])[0]
        out=torch.cat([d["boxes"],d["scores"][:,None],(d["labels"][:,None]-1).float()],1)
        rows.extend(decode(out[None].cpu(),True,meta,im,metrics))
    return ap(gt,rows,metrics)[0]


def learning_rate(t, step, batches):
    warm=round(t["warmup_epochs"]*batches)
    if step<warm:
        return t["lr0"]*step/warm
    progress=(step-warm)/max(1,t["epochs"]*batches-warm-1)
    return t["lr0"]*(1+(t["lrf"]-1)*progress)


def save_checkpoint(path,model,epoch,score):
    temp=path.with_suffix(".partial")
    torch.save(dict(state_dict=model.state_dict(),epoch=epoch,ap=score),temp)
    temp.replace(path)


