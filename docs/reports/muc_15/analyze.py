"""Tính số đo theo thời gian thực và đối chiếu bản ghi của từng cấu hình."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from statistics import mean, median

from prepare import HERE, VIDEO, check, cv2, read, save, sha, source


def samples(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return [{k:float(v) if v else None for k,v in r.items()} for r in csv.DictReader(f)]


def slope(times, values):
    """Hệ số góc OLS theo phút đồng hồ, dùng để mô tả, không suy ra nguyên nhân."""
    x0,y0 = mean(times),mean(values)
    return 60*sum((x-x0)*(y-y0) for x,y in zip(times,values,strict=True))/sum((x-x0)**2 for x in times)


def memory(rows, field):
    series=[r[field] for r in rows]
    if any(v is None for v in series):
        return None
    early,late=median(series[6:12]),median(series[-6:])
    return dict(first=series[0],last=series[-1],minimum=min(series),sample_max=max(series),
                minute_2=early,minute_10=late,delta=late-early,
                slope_mib_per_wall_minute=slope([r["elapsed_s"] for r in rows[6:]],series[6:]))


def interval(rows,cores):
    elapsed=sum(r["interval_s"] for r in rows)
    steps=int(sum(r["steps"] for r in rows))
    frames=len(rows)*240
    return dict(frames=frames,steps=steps,elapsed_s=elapsed,fps=frames/elapsed,ai_hz=steps/elapsed,
                cpu_pct=100*sum(r["cpu_s"] for r in rows)/(elapsed*cores),
                rss_median=median(r["rss_mib"] for r in rows),
                track_mean_ms=sum(r["track_ms"]*r["steps"] for r in rows)/steps,
                track_max_ms=max(r["max_track_ms"] for r in rows),
                new=int(sum(r["new"] for r in rows)),duplicate=int(sum(r["duplicate"] for r in rows)),
                failed=int(sum(r["failed"] for r in rows)))


def profile(rows,info):
    check(len(rows)==60,"Cần đủ 60 khoảng đo")
    cores,skip=info["logical_cpus"],info["skip"]
    elapsed=0
    for n,r in enumerate(rows,1):
        check((r["cycle"],r["media_s"],r["frames"],r["steps"])==(n,n*10,n*240,240//(skip+1)),
              f"Sai nhịp ở mẫu {n}")
        elapsed+=r["interval_s"]
        check(r["interval_s"]>0 and math.isclose(elapsed,r["elapsed_s"]) and
              math.isclose(r["fps"]*r["interval_s"],240),"Sai đồng hồ")
        check(math.isclose(r["cpu_machine_pct"]*r["interval_s"]*cores,r["cpu_s"]*100,abs_tol=1e-6),
              "Sai chuẩn hóa CPU")
        check(all(0<=r[f"confirmed_{i}"]<=r[f"live_{i}"]<=r["steps"] for i in range(4,8)),"Sai số quan sát")
    result=interval(rows,cores)
    check((result["frames"],result["steps"])==(info["frames"],info["steps"]) and
          math.isclose(result["elapsed_s"],info["elapsed_s"]),"Sai tổng hợp")
    series={k:dict(low=min(r[k] for r in rows),high=max(r[k] for r in rows),last=rows[-1][k])
            for k in ("fps","cpu_machine_pct","threads","handles","track_memory","id_mapping","track_records","locations")}
    result.update(skip=skip,seconds_over_target=elapsed-600,at960=int(sum(r["at960"] for r in rows)),
                  rss=memory(rows,"rss_mib"),private=memory(rows,"private_mib"),ranges=series,
                  minutes=[interval(rows[j:j+6],cores) for j in range(0,60,6)],
                  signs={str(i):dict(live=int(sum(r[f"live_{i}"] for r in rows)),
                                     confirmed=int(sum(r[f"confirmed_{i}"] for r in rows)),
                                     cycles_confirmed=sum(r[f"confirmed_{i}"]>0 for r in rows))
                         for i in range(4,8)})
    return result


def iou(a,b):
    def area(t):
        return max(0,t[2]-t[0])*max(0,t[3]-t[1])
    common=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])
    return common/(area(a)+area(b)-common)


def reference(box,anchors):
    scores=sorted(((iou(box,b),i) for i,(_,b) in enumerate(anchors,1)),reverse=True)
    score,index=scores[0]
    check(score>=0.50 and scores[1][0]<0.50,"Cần rà lại hộp "+str(box))
    return index,score


def jpeg_hash(frame):
    ok,encoded=cv2.imencode(".jpg",frame)
    check(ok,"Không tái tạo được JPEG")
    return hashlib.sha256(encoded).hexdigest()


def audit(folder,case,events):
    anchors=json.loads(read(HERE.parent/"muc_13_4/anchors.json"))["01"]
    with closing(sqlite3.connect((folder/"events.db").as_uri()+"?mode=ro",uri=True)) as con:
        con.row_factory=sqlite3.Row
        check(con.execute("PRAGMA integrity_check").fetchone()[0]=="ok","SQLite lỗi")
        check(con.execute("PRAGMA journal_mode").fetchone()[0]=="wal","Sai journal_mode")
        records=list(con.execute("SELECT * FROM violations ORDER BY id"))
    result=[]
    files=set()
    for e in events:
        index,score=reference(e["box"],anchors)
        entry=dict(ref="01."+str(index),frame=e["frame"],time_s=(e["frame"]-1)/24,observed=e["observed"],delivered=e["delivered"],
                   track=e["track"],iou=score,box=e["box"],new=e["new"],duplicate=e["duplicate"],failed=e["failed"])
        result.append(entry)
        check(e["new"]+e["duplicate"]+e["failed"]==1 and e["delivered"]==bool(e["new"]+e["duplicate"]),
              "Kết quả giao hồ sơ không khớp")
        if not e["new"]:
            continue
        matched=[r for r in records if r["camera_id"]==case["camera"] and r["track_id"]==e["track"]
                 and [r["bbox_"+k] for k in ("x1","y1","x2","y2")]==e["box"]]
        check(len(matched)==1 and matched[0]["status"]=="pending","Hồ sơ không duy nhất")
        row=matched[0]
        records.remove(row)
        entry.update(db_id=row["id"],images={})
        cap=cv2.VideoCapture(case["video"])
        try:
            for _ in range((e["frame"]-1)%240+1):
                ok,image=cap.read()
                check(ok,"Lỗi đọc khung gốc")
        finally:
            cap.release()
        x1,y1,x2,y2=e["box"]
        crop=image[max(0,y1):y2,max(0,x1):x2]
        for field,layer,expected,shape in (("raw","raw",jpeg_hash(image),image.shape),
                                           ("crop","crops",jpeg_hash(crop),crop.shape),
                                           ("full","records",row["evidence_sha256"],image.shape)):
            p=Path(row[field+"_image_path"]).resolve()
            check(p.is_relative_to(folder/"ev"/layer/case["camera"]) and p not in files,"Ảnh sai thư mục hoặc trùng tên")
            check(sha(p)==expected and cv2.imread(str(p)).shape==shape,"Ảnh không khớp nguồn hoặc DB")
            entry["images"][layer]=dict(path=p.relative_to(folder.parent).as_posix(),sha256=expected)
            files.add(p)
    check(not records and files=={p.resolve() for p in (folder/"ev").rglob("*") if p.is_file()},
          "Thừa hồ sơ hoặc ảnh mồ côi")
    counts=Counter(r["ref"] for r in result if r["new"])
    return dict(events=result,images=len(files),pending=sum(counts.values()),wal_integrity="ok",
                expected_once=counts==Counter(f"01.{i}" for i in range(4,8)))


def criteria(audit,restart):
    expected={f"01.{i}" for i in range(4,8)}
    stored=[e["ref"] for e in audit["events"] if e["new"]]
    replay=restart["events"]
    replayed={f"01.{e['index']}" for e in replay if e["duplicate"]}
    return dict(expected=sorted(expected),stored=stored,missing=sorted(expected-set(stored)),
                unexpected=sorted(set(stored)-expected),repeated_rows=len(stored)-len(set(stored)),
                coverage_pass=set(stored)==expected,
                write_pass=all(e["delivered"] and not e["failed"] for e in audit["events"]),
                no_duplicate_pass=bool(stored) and len(set(stored))==len(stored),
                restart_pass=bool(stored and restart["unchanged"] and not restart["extra_jpg"]
                    and all(e["ok"] and e["duplicate"]==1 and not e["new"] and not e["errors"] for e in replay)
                    and replayed==set(stored)))


def analyze(out,skip):
    folder=out/f"skip{skip}"
    info=json.loads(read(folder/"run.json"))
    check(info["skip"]==skip and info["source_sha"]==sha(out/VIDEO),"Sai nguồn")
    check(all(sha(path)==digest for path,digest in info["sha256"].items()),"Nguồn đã đổi")
    check(info["samples_sha256"]==sha(folder/"samples.csv") and
          info["events_sha256"]==sha(folder/"events.jsonl"),"Tệp quan sát đã đổi")
    rows=samples(folder/"samples.csv")
    p=profile(rows,info)
    events=[json.loads(s) for s in read(folder/"events.jsonl").splitlines()]
    check(len(events)==info["submitted"]==p["new"]+p["duplicate"]+p["failed"],"Tổng sự kiện sai")
    for cycle,r in enumerate(rows):
        selected=[e for e in events if (e["frame"]-1)//240==cycle]
        check(all(sum(e[k] for e in selected)==r[k] for k in ("new","duplicate","failed")),"Sai khoảng ghi hồ sơ")
    p["audit"]=audit(folder,source(),events)
    restart=json.loads(read(folder/"restart.json"))
    check(sha(folder/"detail_7.csv")==restart["trace_sha"],"Tệp quan sát phiên mới đã đổi")
    p["criteria"]=criteria(p["audit"],restart)
    save(folder/"summary.json",p)
    print(skip,{k:p[k] for k in ("frames","steps","elapsed_s","fps","ai_hz","cpu_pct","new","duplicate","failed",
                                 "rss","private","signs","criteria")})
    print("Hồ sơ và ảnh",p["audit"]["expected_once"],p["audit"]["images"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--skip",type=int,choices=[2,11])
    args=parser.parse_args()
    for skip in ([args.skip] if args.skip else [2,11]):
        analyze(args.out.resolve(),skip)
