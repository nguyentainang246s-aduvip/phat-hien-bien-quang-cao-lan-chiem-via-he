"""One image transform for both detectors. Torchvision class 1 is YOLO class 0."""
import csv
import math
import random
import time
from pathlib import Path
from urllib.parse import urlparse

import cv2
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision.models.detection import (ssdlite320_mobilenet_v3_large,
                                           SSDLite320_MobileNet_V3_Large_Weights)
from ultralytics.data.dataset import YOLODataset
from ultralytics.models.yolo.detect import DetectionTrainer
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


class SquareTrainer(DetectionTrainer):
    def build_dataset(self,img_path,mode="train",batch=None):
        require(self.args.imgsz==320 and not self.args.mosaic and not self.args.multi_scale,"Control only")
        return SquareData(img_path,self.args.fliplr if mode=="train" else 0.)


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


def train_ssd(data,folder,p,r,batch,gt,device="cuda:0",initial=None):
    import matplotlib.pyplot as plt
    t=p["train"]
    seed=t["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True,warn_only=True)
    torch.backends.cudnn.benchmark=False
    model=build_ssd(p)
    if initial is None:
        state,initial=coco_ssd()
    else:
        require(device=="cpu","Local fixture only")
        state=torch.load(initial,map_location="cpu",weights_only=True)
    transferred=transfer(model,state)
    del state
    model.to(device)
    target=folder/r["id"]
    weights_dir=target/"weights"
    weights_dir.mkdir(parents=True)
    loader=DataLoader(SquareData(data/"train/images",t["fliplr"],True),batch_size=batch,
            shuffle=True,drop_last=p["ssdlite"]["drop_last"],num_workers=t["workers"],
            generator=torch.Generator().manual_seed(seed),collate_fn=collate)
    require(len(loader.dataset)==p["dataset"]["counts"]["train"][0],"SSD train count")
    opt=torch.optim.AdamW(model.parameters(),lr=t["lr0"],weight_decay=t["weight_decay"],
                          betas=(t["momentum"],p["ssdlite"]["beta2"]))
    amp=bool(t["amp"] and device.startswith("cuda"))
    scaler=torch.amp.GradScaler("cuda",enabled=amp)
    steps=[0]
    def count(*args):
        steps[0]+=1
    opt.register_step_post_hook(count)
    write(folder/"request.json",dict(weights=r["weights"],sha256=hashlib.sha256(initial.read_bytes()).hexdigest(),batch=batch,
          transferred_keys=transferred,seed=seed,ema=False,amp=amp,device=device,optimizer="AdamW"))
    best=-1.
    best_epoch=0
    history=[]
    start=time.monotonic()
    for epoch in range(1,t["epochs"]+1):
        model.train()
        total=0.
        for i,(images,targets) in enumerate(loader):
            lr=learning_rate(t,(epoch-1)*len(loader)+i,len(loader))
            opt.param_groups[0]["lr"]=lr
            images=[im.to(device) for im in images]
            targets=[{k:v.to(device) for k,v in row.items()} for row in targets]
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type="cuda",enabled=amp):
                loss=sum(model(images,targets).values())
            require(math.isfinite(loss.item()),f"SSD non-finite loss {epoch}/{i}")
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            total+=loss.item()
        score=valid_ap(model,gt,data,p["metrics"],device)
        require(0<=score<=1 and steps[0]>0,"SSD invalid AP or no optimizer step")
        row=dict(epoch=epoch,loss=total/len(loader),ap_native=score,lr=lr,steps=steps[0],
                 elapsed_s=time.monotonic()-start)
        history.append(row)
        print(row,flush=True)
        with (target/"results.csv").open("a",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(row))
            if epoch==1:
                writer.writeheader()
            writer.writerow(row)
        write(folder/"epochs.json",history)
        save_checkpoint(weights_dir/"last.pt",model,epoch,score)
        if score>best:
            best,best_epoch=score,epoch
            save_checkpoint(weights_dir/"best.pt",model,epoch,score)
        elif epoch-best_epoch>=t["patience"]:
            break
    elapsed=time.monotonic()-start
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    for axis,key in zip(axes,["loss","ap_native"]):
        axis.plot([a["epoch"] for a in history],[a[key] for a in history],marker=".")
        axis.set(xlabel="Epoch",ylabel=key)
    fig.tight_layout()
    fig.savefig(target/"results.png")
    plt.close(fig)
    write(folder/"trained.json",dict(epochs=epoch,best=history[best_epoch-1],steps=steps[0],
          elapsed_session_s=elapsed,peak_cuda_bytes=torch.cuda.max_memory_allocated() if amp else None,
          best_sha256=hashlib.sha256((weights_dir/"best.pt").read_bytes()).hexdigest(),last_sha256=hashlib.sha256((weights_dir/"last.pt").read_bytes()).hexdigest(),
          results_sha256=hashlib.sha256((target/"results.csv").read_bytes()).hexdigest()))

