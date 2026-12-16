"""Đo main.main trên cùng video 10 phút. Một tiến trình và DB mới cho mỗi cấu hình."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter
from unittest.mock import patch

import psutil
from prepare import HERE, ROOT, VIDEO, check, cv2, read, save, sha, source

os.environ.setdefault("YOLO_AUTOINSTALL","false")
os.environ.setdefault("YOLO_OFFLINE","true")
sys.path[:0] = [str(ROOT),str(ROOT/"src")]
import main as app
from camera import StreamReader
from tracking import ObjectTracker, TemporalVerifier, TrackState
from evidence.recorder import EvidenceRecorder
from utils import load_settings
from evaluation.scoring import compute_box_iou

ANCHORS = "docs/reports/muc_13_4/anchors.json"
FILES = [ANCHORS,"models/best.onnx","configs/settings.yaml","configs/bytetrack_custom.yaml",
         "main.py","src/camera/stream_reader.py","src/database/db.py","src/evidence/recorder.py",
         "src/evidence/saver.py","src/utils/config_loader.py","src/violation/checker.py",
         "src/tracking/motion_filter.py","src/tracking/tracker.py","src/tracking/verifier.py",
         "src/tracking/session_bytetrack.py","src/roi/roi_manager.py","src/evaluation/scoring.py"]


def snapshot(proc):
    cpu = proc.cpu_times()
    mem = proc.memory_info()
    return dict(seconds=cpu.user+cpu.system,rss=mem.rss,private=getattr(mem,"private",None),
                handles=proc.num_handles() if os.name=="nt" else proc.num_fds(),threads=proc.num_threads())


def run(out,skip,*,expected_crop=None,source_dir=None,edge_profile=False):
    check(Path.cwd().resolve()==ROOT,"Chạy từ thư mục gốc dự án")
    c = source()
    origin = source_dir or out
    meta = json.loads(read(origin/"input.json"))
    check(meta["source"]==c and meta["sha256"]==sha(origin/VIDEO) and meta["bgr_sha256_matches"]==14400,"Sai video")
    cfg = load_settings()
    check(cfg["performance"]["target_fps"]==24 and not cfg["enhancements"]["roi_crop"]["enabled"],"Cấu hình đổi")
    check(skip in (cfg["performance"]["frame_skip"],cfg["performance"]["pi4_frame_skip"]),"Sai skip")
    folder = out/f"skip{skip}"
    folder.mkdir()
    cv2.setNumThreads(1)
    anchors = json.loads(read(ANCHORS))["01"]
    proc = psutil.Process()
    cpus = psutil.cpu_count()
    if edge_profile:
        check(expected_crop and skip == cfg["performance"]["pi4_frame_skip"], "Sai cấu hình --edge-roi")
        flags = ["--edge-roi", "--headless"]
    else:
        flags = ["--onnx","--headless","--roi-crop" if expected_crop else "--no-roi-crop",
                 "--sync-fps","--target-fps","24","--skip-frames",str(skip)]
    cli = ["--mode","monitor","--source",str(origin/VIDEO),"--config",c["roi"],*flags,
           "--db",str(folder/"events.db"),"--evidence-dir",str(folder/"ev")]
    hashes = {k:sha(k) for k in FILES}
    details = dict(skip=skip,logical_cpus=cpus,pid=proc.pid,python=platform.python_version(),
                   opencv=cv2.__version__,psutil=psutil.__version__,source_sha=meta["sha256"],
                   camera=c["camera"],sha256=hashes,start=datetime.now().astimezone().isoformat(),
                   args=[s.replace(str(out),"<OUT>").replace(str(origin),"<INPUT>") for s in cli])
    if expected_crop:
        details["crop_box"]=expected_crop
    save(folder/"start.json",details)
    read_frame, track, process = StreamReader.read,ObjectTracker.track,TemporalVerifier.process_frame
    record = EvidenceRecorder.record
    times, counters, sizes, live, confirmed = {}, Counter(), {}, Counter(), Counter()
    total, steps, submitted = 0,0,0
    orig = None
    sample_writer = None

    def observe(reader):
        nonlocal total, orig, sample_writer
        now = perf_counter()
        if total==0:
            orig = snapshot(proc)
            times.update(start=now,prev=now)
        elif total%240==0:
            snap = snapshot(proc)
            interval = now-times["prev"]
            delta = snap["seconds"]-orig["seconds"]
            check(counters["steps"]==240//(skip+1),"Nhịp AI sai")
            row = dict(cycle=total//240,frames=total,media_s=total/24,elapsed_s=now-times["start"],
                       interval_s=interval,fps=240/interval,steps=counters["steps"],at960=counters["at960"],
                       track_ms=counters["track_ms"]/counters["steps"],max_track_ms=counters["max_track_ms"],
                       cpu_s=delta,cpu_machine_pct=100*delta/interval/cpus,rss_mib=snap["rss"]/2**20,
                       private_mib=snap["private"]/2**20 if snap["private"] is not None else "",
                       handles=snap["handles"],threads=snap["threads"],**sizes,
                       new=counters["new"],duplicate=counters["duplicate"],failed=counters["failed"])
            for i in range(4,8):
                row[f"live_{i}"]=live[i]
                row[f"confirmed_{i}"]=confirmed[i]
            if sample_writer is None:
                sample_writer=csv.DictWriter(sample,fieldnames=list(row),lineterminator="\n")
                sample_writer.writeheader()
            sample_writer.writerow(row)
            sample.flush()
            if total%1440==0 or total==240:
                print("CYCLE",row["cycle"],"FPS",round(row["fps"],2),"MiB",round(row["rss_mib"],1),flush=True)
            counters.clear()
            live.clear()
            confirmed.clear()
            orig=snap
            times["prev"]=now
        ok,frame = read_frame(reader)
        if ok:
            total+=1
            check(not reader.looped and not reader.discontinuity and frame.shape==(720,1280,3),"Mất liên tục")
        else:
            check(reader.status=="eof" and total==14400,"Không đọc trọn video")
            times["eof"]=now
        return ok,frame

    def tracked(tracker,*args,**kwargs):
        nonlocal steps
        check(total==steps*(skip+1)+1,"Sai khung suy luận")
        start=perf_counter()
        result=track(tracker,*args,**kwargs)
        elapsed=(perf_counter()-start)*1000
        actual_crop=list(tracker.last_roi_crop) if tracker.last_roi_crop else None
        check(actual_crop==expected_crop and tracker.device=="cpu","Sai chế độ")
        if steps==0:
            check(Path(tracker.model_path).resolve()==(ROOT/"models/best.onnx"),"Sai trọng số")
        counters["steps"]+=1
        steps+=1
        counters["at960"]+=int(tracker.last_infer_imgsz==960)
        if edge_profile and tracker.last_lowlight_applied:
            details["clahe_steps"] = details.get("clahe_steps", 0) + 1
        counters["track_ms"]+=elapsed
        counters["max_track_ms"]=max(elapsed,counters["max_track_ms"])
        sizes.update(track_memory=len(tracker.track_memory),id_mapping=len(tracker.id_mapping))
        return result

    def verified(verifier,*args,**kwargs):
        nonlocal submitted
        result=process(verifier,*args,**kwargs)
        check(abs(kwargs["current_timestamp"]-total/24)<1e-6 and kwargs["defer_alerts"],"Sai thời gian")
        sizes.update(track_records=len(verifier.track_records),locations=len(verifier.confirmed_locations))
        seen,valid=set(),set()
        for t in result:
            submitted+=int(bool(t.get("is_new_alert")))
            if t.get("is_coasted") or t["track_id"]<=0:
                continue
            score,index=max((compute_box_iou(t["box"],box),i) for i,(_,box) in enumerate(anchors,1))
            if score>=0.30:
                seen.add(index)
                if t["temporal_status"]==TrackState.CONFIRMED:
                    valid.add(index)
        live.update(seen)
        confirmed.update(valid)
        return result

    def recorded(recorder,item,*args,**kwargs):
        check(not recorder.force_save and recorder.camera_id==c["camera"],"Sai chế độ ghi")
        a,b,d=recorder.saved_count,recorder.duplicate_count,recorder.failed_count
        ok=record(recorder,item,*args,**kwargs)
        added,dup,failed=recorder.saved_count-a,recorder.duplicate_count-b,recorder.failed_count-d
        counters.update(new=added,duplicate=dup,failed=failed)
        event=dict(frame=total,track=int(item["track_id"]),box=list(map(int,item["box"])),
                   observed=float(item["violation_seconds"]),delivered=bool(ok),new=added,duplicate=dup,failed=failed)
        events.write(json.dumps(event)+"\n")
        events.flush()
        return ok

    with (folder/"samples.csv").open("x",encoding="utf8",newline="") as sample, \
         (folder/"events.jsonl").open("x",encoding="utf8") as events, \
         patch.object(StreamReader,"read",observe), patch.object(ObjectTracker,"track",tracked), \
         patch.object(TemporalVerifier,"process_frame",verified), patch.object(EvidenceRecorder,"record",recorded):
        app.main(cli)
    elapsed=times["eof"]-times["start"]
    check(steps==14400//(skip+1) and total==14400,"Thiếu lượt")
    check(len(read(folder/"events.jsonl").splitlines())==submitted,"Số lần giao hồ sơ sai")
    check(all(sha(k)==s for k,s in hashes.items()),"Nguồn đổi khi chạy")
    if edge_profile:
        details.setdefault("clahe_steps", 0)
    details.update(finish=datetime.now().astimezone().isoformat(),frames=total,steps=steps,submitted=submitted,
                   elapsed_s=elapsed,mean_fps=total/elapsed,ai_steps_s=steps/elapsed,
                   samples_sha256=sha(folder/"samples.csv"),events_sha256=sha(folder/"events.jsonl"))
    save(folder/"run.json",details)
    print("DONE",skip,total,steps,round(elapsed,2),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--skip",required=True,type=int,choices=[2,11])
    args=parser.parse_args()
    run(args.out.resolve(),args.skip)
