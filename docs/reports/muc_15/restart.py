"""Khởi động lại bộ giám sát. Dùng bản sao DB đang chờ duyệt, chỉ đọc ảnh của lượt gốc."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import patch

from prepare import VIDEO, check, cv2, read, save, sha
from soak import ANCHORS, EvidenceRecorder, ObjectTracker, TemporalVerifier, app, compute_box_iou


def records(path):
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        return db.execute("SELECT * FROM violations ORDER BY id").fetchall()


def main(out,skip,crop_probe=False,diagnostic=False):
    fresh=crop_probe or diagnostic
    limit=14400 if diagnostic else 720
    folder = out/f"skip{skip}"
    result = json.loads(read(folder/"run.json"))
    check(sha(out/VIDEO)==result["source_sha"],"Video đổi")
    check(all(sha(f)==h for f,h in result["sha256"].items()),"Mã nguồn hoặc cấu hình đổi")
    db_path = folder/"events.db"
    original = records(db_path)
    anchors = json.loads(read(ANCHORS))["01"]
    cv2.setNumThreads(1)
    events,trace = [],[]
    frame=0
    process,record=TemporalVerifier.process_frame,EvidenceRecorder.record
    track=ObjectTracker.track
    observed_crop=None

    def track_frame(tracker,*args,**kwargs):
        nonlocal observed_crop
        result=track(tracker,*args,**kwargs)
        observed_crop=list(tracker.last_roi_crop) if tracker.last_roi_crop else None
        check(bool(observed_crop)==crop_probe,"Sai chế độ cắt ROI")
        return result

    def match(t):
        iou,index = max((compute_box_iou(t["box"],box),n) for n,(_,box) in enumerate(anchors,1))
        return index if iou>=0.30 else 0

    def inspect(v,*args,**kwargs):
        nonlocal frame
        verified = process(v,*args,**kwargs)
        frame=round(kwargs["current_timestamp"]*24)
        for t in verified:
            if match(t)!=7 or t["track_id"]<=0:
                continue
            r=v.track_records.get(t["track_id"],{})
            confs=[float(value) for _,value in r.get("viol_confs",[])]
            trace.append(dict(frame=frame,cycle=(frame-1)//240+1,track=int(t["track_id"]),
                              state=t["temporal_status"],coasted=int(t.get("is_coasted",False)),
                              moving=int(t["is_moving"]),reason=t["suspect_reason"],
                              seconds=t["violation_seconds"],confidence=round(float(t["conf"]),5),
                              rolling_conf=round(sum(confs)/len(confs),5) if confs else None,
                              spatial=int(t["spatial_res"]["is_violation"])))
        return verified

    def deliver(recorder,item,*args,**kwargs):
        before=recorder.saved_count,recorder.duplicate_count,recorder.failed_count
        ok=record(recorder,item,*args,**kwargs)
        events.append(dict(index=match(item),frame=frame,box=list(map(int,item["box"])),track=int(item["track_id"]),ok=bool(ok),
                           new=recorder.saved_count-before[0],duplicate=recorder.duplicate_count-before[1],
                           errors=recorder.failed_count-before[2]))
        return ok

    with TemporaryDirectory(dir=out,prefix="restart") as tmp:
        clone = Path(tmp)/"copy.db"
        if not fresh:
            with closing(sqlite3.connect(db_path.as_uri()+"?mode=ro",uri=True)) as src, \
                 closing(sqlite3.connect(clone)) as dest:
                src.backup(dest)
        args = ["--mode","monitor","--source",str(out/VIDEO),"--config",json.loads(read(out/"input.json"))["source"]["roi"],
                "--onnx","--headless","--roi-crop" if crop_probe else "--no-roi-crop","--no-sync","--max-frames",str(limit),"--skip-frames",str(skip),
                "--db",str(clone),"--evidence-dir",str(Path(tmp)/"ev")]
        with patch.object(TemporalVerifier,"process_frame",inspect),patch.object(EvidenceRecorder,"record",deliver), \
             patch.object(ObjectTracker,"track",track_frame):
            app.main(args)
        extra_files=len(list((Path(tmp)/"ev").rglob("*.jpg")))
        count=len(records(clone))
        unchanged=records(clone)==original if not fresh else None
        check(frame==limit-(skip+1)+1,"Thiếu lượt AI cuối")
    check(records(db_path)==original,"Hồ sơ gốc thay đổi")
    check(trace,"Không thấy biển 01.7")
    prefix="diag_crop" if crop_probe else "diag_full"
    trace_path=folder/(prefix+".csv" if diagnostic else ("detail_7_crop.csv" if crop_probe else "detail_7.csv"))
    with trace_path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(trace[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(trace)
    cycles=[]
    for i in range(1,limit//240+1):
        active=[t for t in trace if t["cycle"]==i and not t["coasted"]]
        cycles.append(dict(cycle=i,live=len(active),states=Counter(t["state"] for t in active),
                           reasons=Counter(t["reason"].split(" ")[0] or "-" for t in active),
                           ids=sorted({t["track"] for t in active}),
                           spatial=sum(t["spatial"] for t in active)))
    report=dict(frames=limit,skip=skip,crop_probe=crop_probe,original_rows=0 if fresh else len(original),
                final_rows=count,events=events,crop_box=observed_crop,
                unchanged=unchanged,extra_jpg=extra_files,red_sign=cycles,trace_sha=sha(trace_path))
    save(folder/(prefix+".json" if diagnostic else ("crop_probe.json" if crop_probe else "restart.json")),report)
    print("CROP PROBE" if crop_probe else "RESTART",skip,events)
    print("RED SIGN",cycles[-1])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--skip",required=True,type=int,choices=[2,11])
    parser.add_argument("--probe-crop",action="store_true",help="Thử riêng 30 s với cắt ROI trên DB mới")
    parser.add_argument("--diagnostic",action="store_true",help="Đối chiếu toàn bộ 60 vòng, DB mới, không khóa FPS")
    args=parser.parse_args()
    main(args.out.resolve(),args.skip,args.probe_crop,args.diagnostic)
