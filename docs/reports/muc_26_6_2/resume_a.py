"""Recovery for one group A run. Only load checkpoints from the user's own trusted Drive."""
import csv
import io
import math
import os
import shutil
import sys
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

import control as r
from control import read, write, require, sha, torch, YOLO
import random

import numpy as np
from torch.utils.data import DataLoader
from pairdata import (SquareTrainer, SquareData, build_ssd, coco_ssd, transfer, collate,
                      valid_ap, learning_rate, save_checkpoint)


class ResumeTrainer(SquareTrainer):
    def check_resume(self, overrides):
        super().check_resume(overrides)
        require(self.resume, "Không thể khôi phục, đã chặn train mới.")
        self.args.data = overrides["data"]
        self.args.project = overrides["project"]
        self.args.name = overrides["name"]
        self.args.save_dir = str(Path(self.args.project)/self.args.name)


def replace(src, dst):
    if src == dst:
        return
    tmp = dst.with_suffix(".part")
    shutil.copyfile(src,tmp)
    require(sha(src)==sha(tmp), "Sao lưu chưa trọn vẹn")
    tmp.replace(dst)


def snapshot(folder, last, best, rows, stopped):
    store = folder/"resume"
    store.mkdir(exist_ok=True)
    index = len(rows)%2
    prefix = store/f"slot{index}"
    # Commit the manifest last. The previous slot remains readable during a write.
    cp = prefix.with_suffix(".pt")
    backup = store/f"best{index}.pt"
    replace(last, cp)
    best_hash = sha(best)
    if not backup.exists() or sha(backup)!=best_hash:
        replace(best,backup)
    manifest = dict(epoch=len(rows), last_sha=sha(cp), best_sha=best_hash,
                    request_sha=sha(folder/"request.json"), run_sha=sha(folder/"run.json"),
                    history=rows, stopped=bool(stopped),
                    csv=(last.parent.parent/"results.csv").read_text("utf8"))
    write(prefix.with_suffix(".json"),manifest)
    print(f"ĐÃ LƯU EPOCH {len(rows)} • {folder.name} • {prefix.name}",flush=True)


def validate_history(rows, text, total):
    require(0<len(rows)<=total, "Thiếu lịch sử epoch")
    data=list(csv.reader(io.StringIO(text)))
    require(len(data)==len(rows)+1 and data[0][0].strip()=="epoch","CSV không khớp")
    for i,row in enumerate(rows,1):
        require(int(data[i][0])==i==row["epoch"] and len(data[i])==len(data[0])
                and math.isfinite(row["ap_native"]) and row["steps"]>0 and row.get("ema_updates",1)>0,
                "Lịch sử không liên tục")


def pick(folder,key,total):
    store=folder/"resume"
    options=[]
    for i in (0,1):
        idx=store/f"slot{i}.json"
        if not idx.exists():
            continue
        try:
            meta=read(idx)
            cp=store/f"slot{i}.pt"
            best=store/f"best{i}.pt"
            require(meta["run_sha"]==sha(folder/"run.json") and
                    meta["request_sha"]==sha(folder/"request.json"),"Sai nguồn")
            require(meta["last_sha"]==sha(cp) and meta["best_sha"]==sha(best),"Sai SHA-256")
            validate_history(meta["history"],meta["csv"],total)
            require(meta["epoch"]==len(meta["history"]) and meta["epoch"]%2==i,"Sai epoch")
            options.append((meta["epoch"],cp,best,meta))
        except (OSError,ValueError,KeyError,TypeError,IndexError) as error:
            print("Bỏ qua bản lưu lỗi",idx.name,error,flush=True)
    if options:
        return max(options,key=lambda o:o[0])
    require(not store.exists(),"Không có bản lưu hợp lệ. Dừng để bảo vệ dữ liệu.")
    require(key!="A_ssdlite","SSDLite 26.5 thiếu optimizer. Chỉ chọn THU_LAI nếu muốn học lại từ đầu.")
    # The pre-resume cells have a native last.pt and CSV, but no snapshot digests.
    target=folder/key
    rows=read(folder/"epochs.json")
    text=(target/"results.csv").read_text("utf8")
    validate_history(rows,text,total)
    print("Phiên cũ • đối chiếu last.pt, best.pt và nhật ký. Chưa có hash gốc.",flush=True)
    return len(rows), target/"weights/last.pt", target/"weights/best.pt", dict(
        history=rows,csv=text,stopped=False)


def apply_snapshot(folder,target,cp,best,meta,stopped):
    rows=meta["history"]
    n=len(rows)
    replace(cp,target/"weights/last.pt")
    replace(best,target/"weights/best.pt")
    (target/"results.csv").write_bytes(meta["csv"].encode())
    write(folder/"epochs.json",rows)
    ledger=folder/"resume_log.json"
    events=read(ledger) if ledger.exists() else []
    events.append(dict(time=datetime.now(timezone.utc).isoformat(),source=cp.name,
                  checkpoint_sha256=sha(cp),last_epoch=n,next_epoch=None if stopped else n+1,
                  gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None))
    write(ledger,events)


def finish(folder,key,history):
    target=folder/key
    best=max(history,key=lambda a:(a["ap_native"],a["epoch"]))
    write(folder/"trained.json",dict(best=best,epochs=len(history),steps=history[-1]["steps"],
          elapsed_gpu_session_s=history[-1]["elapsed_s"],peak_cuda_bytes=max(
              a.get("peak_cuda_bytes",0) for a in history),
          best_sha256=sha(target/"weights/best.pt"),last_sha256=sha(target/"weights/last.pt"),
          results_sha256=sha(target/"results.csv")))


def train(model, initial, p, spec, data, folder, batch, history=None):
    args=r.arguments(p,spec,data,folder,batch)
    resume=history is not None
    if resume:
        # Explicit path avoids a silent restart when the checkpoint has been stripped.
        args["resume"]=str(initial)
    else:
        history=[]
        shutil.copyfile(__file__,folder/"resume_a.py")
        write(folder/"request.json",dict(args=args,weights=spec["weights"],sha256=sha(initial)))
    previous=len(history)
    steps=[history[-1]["steps"] if history else 0]
    elapsed=history[-1]["elapsed_s"] if history else 0.
    started=time.monotonic()

    def step(*unused):
        steps[0]+=1

    def start(t):
        require(t.start_epoch==previous and t.batch_size==batch and t.args.nbs==batch
                and bool(t.amp)==args["amp"] and t.args.imgsz==spec["size"]
                and t.args.nms is spec["nms"] and t.epochs==args["epochs"],"Sai cấu hình thực")
        require(t.save_dir.resolve()==(folder/spec["id"]).resolve(),"Sai thư mục huấn luyện")
        require(len(t.train_loader.dataset)==p["dataset"]["counts"]["train"][0] and
                len(t.test_loader.dataset)==p["dataset"]["counts"]["valid"][0],"Loader bỏ ảnh")
        if resume:
            require(t.optimizer.state and t.ema.updates==history[-1]["ema_updates"]
                    and t.scheduler.last_epoch==previous-1,"Thiếu optimizer, EMA hoặc scheduler")
            for row in history:
                require(not t.stopper(row["epoch"],row["ap_native"]),"Đã dừng sớm")
            print("RESUME",spec["id"],"• tiếp tục epoch",previous+1,"/",t.epochs,flush=True)
        t.optimizer.register_step_post_hook(step)

    batch_index=[0]
    def progress(t):
        size=len(t.train_loader)
        i=batch_index[0]%size
        batch_index[0]+=1
        if i%25==0 or i+1==size:
            print(f'{spec["id"]} epoch {t.epoch+1}/{t.epochs} • batch {i+1}/{size}',flush=True)

    model.add_callback("on_train_batch_end",progress)

    def saved(t):
        require(t.epoch==len(history) and t.ema and math.isfinite(t.fitness),"Sai thứ tự lưu")
        history.append(dict(epoch=t.epoch+1,ap_native=float(t.fitness),steps=steps[0],
                       ema_updates=t.ema.updates,elapsed_s=elapsed+time.monotonic()-started,
                       peak_cuda_bytes=torch.cuda.max_memory_allocated()))
        write(folder/"epochs.json",history)
        snapshot(folder,t.last,t.best,history,t.stop)

    model.add_callback("on_train_start",start)
    model.add_callback("on_train_epoch_start",r.guard)
    model.add_callback("on_model_save",saved)
    model.train(trainer=ResumeTrainer if resume else SquareTrainer,**args)
    require(len(history)==model.trainer.epoch+1 and steps[0]>0,"Thiếu nhật ký epoch")
    finish(folder,spec["id"],history)


def restore(p,spec,data,folder,batch,gt=None,device="cuda:0"):
    key=spec["id"]
    stamp=read(folder/"run.json")
    require(stamp["files"]==r.code_id() and stamp["dataset"]==p["dataset"]["sha256"]
            and stamp["batch"]==batch and stamp["run"]==key and stamp["split"]=="valid",
            "Sai mô hình, batch, dataset hoặc phiên bản")
    worker=folder/"resume_a.py"
    if (folder/"resume").exists():
        require(worker.exists() and sha(worker)==sha(Path(__file__)),"Khác phiên bản mã khôi phục")
    else:
        require(key!="A_ssdlite","SSDLite cũ thiếu optimizer. THU_LAI sẽ học lại từ đầu.")
        shutil.copyfile(__file__,worker)
    if key=="A_ssdlite":
        return train_ssd(data,folder,p,spec,batch,gt,device=device,resume=True)
    req=read(folder/"request.json")
    args=r.arguments(p,spec,data,folder,batch)
    require(req["weights"]==spec["weights"] and all(req["args"].get(k)==value
            for k,value in args.items() if k not in ("project","data")),"Sai cấu hình cũ")
    n,cp,best,meta=pick(folder,key,args["epochs"])
    target=folder/key
    rows=meta["history"]
    model=YOLO(str(cp))
    ck=model.ckpt
    old=ck["train_args"]
    require(ck.get("epoch")==n-1 and ck.get("optimizer") and ck["optimizer"].get("state")
            and ck.get("ema") is not None and ck.get("updates")==rows[-1]["ema_updates"]
            and (not args["amp"] or ck.get("scaler")), "Checkpoint thiếu epoch, optimizer, scaler hoặc EMA")
    require(ck["version"]==r.ultralytics.__version__ and all(old.get(k)==args[k] for k in
            ("batch","nbs","epochs","imgsz","name","optimizer","seed","nms","lr0","patience","amp"))
            and model.names=={0:p["dataset"]["names"][0]},"Sai tham số checkpoint")
    winner=max(rows,key=lambda a:(a["ap_native"],a["epoch"]))
    best_ck=YOLO(str(best)).ckpt
    require(best_ck["epoch"]==winner["epoch"]-1 and best_ck["train_args"]["name"]==key
            and ck["best_fitness"]==best_ck["best_fitness"]==winner["ap_native"],"Sai best.pt")
    del best_ck
    stopped=meta["stopped"] or n==args["epochs"]
    if cp.name=="last.pt":
        from ultralytics.utils.torch_utils import EarlyStopping
        stopper=EarlyStopping(patience=args["patience"])
        for row in rows:
            stopped=stopper(row["epoch"],row["ap_native"]) or stopped
        snapshot(folder,cp,best,rows,stopped)
    apply_snapshot(folder,target,cp,best,meta,stopped)
    if stopped:
        print("Đã đủ epoch hoặc dừng sớm. Chuyển sang đánh giá.")
        finish(folder,key,rows)
    else:
        train(model,cp,p,spec,data,folder,batch,rows)


def train_ssd(data,folder,p,r,batch,gt,device="cuda:0",initial=None,resume=False):
    import matplotlib.pyplot as plt
    t=p["train"]
    seed=t["seed"]
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True,warn_only=True)
    torch.backends.cudnn.benchmark=False
    model=build_ssd(p)
    if not resume:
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
    weights_dir.mkdir(parents=True,exist_ok=resume)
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
    best=-1.
    best_epoch=0
    history=[]
    stopped=False
    request=dict(weights=r["weights"],batch=batch,seed=seed,ema=False,amp=amp,
                 device=device,optimizer="AdamW",batches=len(loader),epochs=t["epochs"])
    if resume:
        saved=read(folder/"request.json")
        require(all(saved[k]==v for k,v in request.items()),"Sai cấu hình SSDLite")
        n,cp,best_file,meta=pick(folder,r["id"],t["epochs"])
        history=meta["history"]
        winner=max(history,key=lambda row:row["ap_native"])
        best=winner["ap_native"]
        best_epoch=winner["epoch"]
        ck=torch.load(cp,map_location="cpu",weights_only=True)
        best_ck=torch.load(best_file,map_location="cpu",weights_only=True)
        require(ck["epoch"]==n and ck["steps"]==history[-1]["steps"] and
                ck["best_epoch"]==best_epoch==best_ck["epoch"] and best_ck["ap"]==best
                and ck["ap"]==history[-1]["ap_native"] and ck["optimizer"]["state"]
                and (not amp or ck["scaler"]),"Checkpoint SSDLite không khớp")
        model.load_state_dict(ck["state_dict"],strict=True)
        opt.load_state_dict(ck["optimizer"])
        scaler.load_state_dict(ck["scaler"])
        steps[0]=ck["steps"]
        stopped=n>=t["epochs"] or n-best_epoch>=t["patience"]
        require(meta["stopped"]==stopped,"Sai trạng thái dừng sớm SSDLite")
        apply_snapshot(folder,target,cp,best_file,meta,stopped)
        random.setstate(ck["python_rng"])
        torch.set_rng_state(ck["torch_rng"])
        loader.generator.set_state(ck["loader_rng"])
        if device.startswith("cuda"):
            torch.cuda.set_rng_state(ck["cuda_rng"])
        del ck,best_ck
        print("SSDLite đã khôi phục epoch",n,"• bước AdamW",steps[0],flush=True)
    else:
        shutil.copyfile(__file__,folder/"resume_a.py")
        write(folder/"request.json",dict(request,sha256=sha(initial),transferred_keys=transferred))
    elapsed=history[-1]["elapsed_s"] if history else 0.
    start=time.monotonic()
    for epoch in range(len(history)+1,t["epochs"]+1):
        if stopped:
            break
        model.train()
        total=0.
        for i,(images,targets) in enumerate(loader):
            if i%25==0 or i+1==len(loader):
                print(f'A_ssdlite epoch {epoch}/{t["epochs"]} • batch {i+1}/{len(loader)}',flush=True)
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
                 elapsed_s=elapsed+time.monotonic()-start,
                 peak_cuda_bytes=torch.cuda.max_memory_allocated() if amp else 0)
        history.append(row)
        print(row,flush=True)
        with (target/"results.csv").open("a",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=list(row))
            if epoch==1:
                writer.writeheader()
            writer.writerow(row)
        write(folder/"epochs.json",history)
        if score>best:
            best,best_epoch=score,epoch
            save_checkpoint(weights_dir/"best.pt",model,epoch,score)
        stopped=epoch==t["epochs"] or epoch-best_epoch>=t["patience"]
        last=weights_dir/"last.pt"
        tmp=last.with_suffix(".partial")
        torch.save(dict(state_dict=model.state_dict(),epoch=epoch,ap=score,
                        optimizer=opt.state_dict(),scaler=scaler.state_dict(),steps=steps[0],
                        best_epoch=best_epoch,loader_rng=loader.generator.get_state(),
                        torch_rng=torch.get_rng_state(),python_rng=random.getstate(),
                        cuda_rng=torch.cuda.get_rng_state() if device.startswith("cuda") else None),tmp)
        tmp.replace(last)
        snapshot(folder,last,weights_dir/"best.pt",history,stopped)
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    for axis,key in zip(axes,["loss","ap_native"]):
        axis.plot([a["epoch"] for a in history],[a[key] for a in history],marker=".")
        axis.set(xlabel="Epoch",ylabel=key)
    fig.tight_layout()
    fig.savefig(target/"results.png")
    plt.close(fig)
    write(folder/"trained.json",dict(epochs=len(history),best=history[best_epoch-1],steps=steps[0],
          elapsed_session_s=history[-1]["elapsed_s"],
          peak_cuda_bytes=max(h["peak_cuda_bytes"] for h in history) if amp else None,
          best_sha256=sha(weights_dir/"best.pt"),last_sha256=sha(weights_dir/"last.pt"),
          results_sha256=sha(target/"results.csv")))


def main(action,key,work,root):
    if action!="resume":
        # Reuse 26.5's original run metadata, OOM handling and evaluator in this subprocess.
        r.fit_yolo_model=train
        r.train_ssd=train_ssd
        return r.main(action,key,work,root)
    r.settings.update({k:False for k in ("wandb","comet","mlflow","clearml","hub","neptune","raytune","dvc")
                       if k in r.settings})
    meta,p,runs=r.load()
    batch=r.batch_for(root)
    group=root/f"batch{batch}"
    folder=group/key
    require(torch.cuda.is_available() and folder.is_dir() and not (folder/"trained.json").exists()
            and not (folder/"complete.json").exists(),"Không có lượt dở hoặc thiếu CUDA")
    try:
        data=work/"dataset"
        gt=r.truth(data,meta["sources"],p) if key=="A_ssdlite" else None
        restore(p,runs[key],data,folder,batch,gt)
    except BaseException as e:
        record=dict(run=key,batch=batch,action="resume",reason=traceback.format_exc())
        write(folder/("failure_"+uuid.uuid4().hex[:10]+".json"),record)
        if isinstance(e,torch.cuda.OutOfMemoryError) or any(s in str(e).lower() for s in
                ("out of memory","cublas_status_alloc_failed")):
            write(group/"OOM.json",record)
        raise


if __name__=="__main__":
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))

