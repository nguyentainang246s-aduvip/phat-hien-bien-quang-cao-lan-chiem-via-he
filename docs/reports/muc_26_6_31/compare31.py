"""Rebuild 26.6.31 offline from immutable CPU runs and separately sourced video scores."""
import argparse
import csv
import hashlib
import io
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
ROOT = HERE.parents[2]
CPU = REPORTS/"muc_26_6_25"
AUDIT = REPORTS/"muc_26_6_29/group_b/audit.json"
VIDEO = REPORTS/"muc_26_6_30/group_b"
OLD_VIDEO = REPORTS/"muc_26_6_26/trial_local"
sys.path.insert(0,str(CPU))
import bench
import prepare
from verify_report import table, verify
from bench import sha, read, check

NEW = {"B_v8n":"YOLOv8n","B_11n":"YOLO11n","B_12n":"YOLO12n","B_26n":"YOLO26n mới"}
OLD = {"B_26n":"YOLO26n cũ"}
CONFIG = dict(threads=4,require_pi4=False,seconds=0,images=198,warmup=20,rounds=3)
SOURCES = [("group_b",NEW,VIDEO,"AUDITED_VALID"),("baseline",OLD,OLD_VIDEO,"TRIAL")]


def read_video(path, keys):
    stamp = read(path/"checksums.json")["files"]
    for name in ("inputs.json","gt.csv","regression.csv","truck.csv","official.csv"):
        check(sha(path/name)==stamp[name],name)
    scores = {}
    for name in ("gt","regression","truck"):
        records = table(path/(name+".csv"))
        scores[name] = {(r["model"],int(r["hz"])):r for r in records}
        check(len(records)==2*len(keys) and set(scores[name])=={(k,h) for k in keys for h in (2,8)},name)
    return read(path/"inputs.json"),scores


def check_common(m,other):
    check(all(m[k]==other[k] for k in ("images","metrics","files","fit_sha256","version")),
          "Hai gói đo khác dữ liệu, thông số hoặc mã")
    check(len(m["images"])==198 and m["metrics"]==prepare.P["metrics"]
          and m["fit_sha256"]==prepare.P["dataset"]["sha256"]
          and m["version"]=="26.6.25" and m["files"]["bench.py"]==sha(CPU/"bench.py")
          and m["files"]["runtime25.py"]==hashlib.sha256(prepare.runtime().encode()).hexdigest(),
          "Sai giao thức 26.6.25")


def aggregate():
    audit = read(AUDIT)
    results,rounds,video = [],[],[]
    common = ref_video = host = None
    for group,labels,path,mode in SOURCES:
        out = HERE/group
        verify(out)
        m, run = read(out/"inputs.json"),read(out/"run.json")
        vm, scores = read_video(path,labels)
        common = common or m
        ref_video = ref_video or vm
        check_common(m, common)
        check(all(ref_video[k]==vm[k] for k in ("cases","config","versions","cv2","platform")), "Khác nguồn video")
        check(set(m["models"])==set(labels)==set(vm["models"]) and m["mode"]==vm["mode"]
              and run["mode"]==mode and run["config"]==CONFIG
              and run["profiles"]==[list(pair) for pair in bench.plan(m)],"Sai ma trận "+group)
        if group=="group_b":
            check(m["audit_sha256"]==sha(AUDIT)==vm["audit_sha"] and
                  vm["pack_sha"]==sha(out/"inputs.json") and audit["dataset"]=="v15_1_final"
                  and audit["fit_sha256"]==m["fit_sha256"],"Khác gói đã kiểm toán")
        else:
            check(m["audit_sha256"] is None and m["models"]["B_26n"]["sha256"]==sha(ROOT/"models/best.onnx"),
                  "Mô hình hiện hành đã đổi, kiểm tra mốc gốc")
        for k,label in labels.items():
            digest=m["models"][k]["sha256"]
            check(digest==vm["models"][k]["sha"],label)
            if group=="group_b":
                a=audit["runs"][k]
                check(a["status"]=="ok" and a["hashes"]["best.onnx"]==digest,label)
            g=scores["gt"][k,2]
            tp,fp,fn=(int(g[n]) for n in ("tp","fp","fn"))
            check(tp+fn==43 and math.isclose(2*tp/(2*tp+fp+fn),float(g["f1"])),label)
            video.append(dict(label=label,source=group,model=k,sha256=digest,
                              f1_2hz=float(g["f1"]),tp=tp,fp=fp,fn=fn,small_tp=int(g["small_tp"]),
                              reg_2hz=int(scores["regression"][k,2]["hits"]),
                              reg_8hz=int(scores["regression"][k,8]["hits"]),
                              s03_absent_2hz=int(scores["truck"][k,2]["absent"])))
        for s in table(out/"summary.csv"):
            k,px=s["model"],int(s["px"])
            label=labels[k]
            stem=f"{k}_{px}"
            log=read(out/(stem+".json"))
            host=host or log["host"]
            check(log["host"]==host and log["config"]==CONFIG and log["manifest_sha256"]==run["manifest_sha256"]
                  and log["size"]==px and log["model"]==k and log["model_mib"]*2**20==m["models"][k]["bytes"]
                  and len(log["rounds"])==3 and int(s["samples"])==594,"Sai máy hoặc phiên "+stem)
            check({key:str(v) if v is not None else "" for key,v in bench.table_row(log,mode).items()}==s,
                  "Sai bản tổng hợp "+stem)
            measurements=table(out/(stem+".csv"))
            ms=[int(x["total_ns"])/1e6 for x in measurements]
            drift=[]
            for i,rd in enumerate(log["rounds"],1):
                block=measurements[(i-1)*198:i*198]
                timing=bench.timing([int(x["total_ns"]) for x in block])
                check(rd["trial"]==i and rd["n"]==198 and all(int(x["trial"])==i for x in block)
                      and all(rd[key]==val for key,val in timing.items()), "Sai thứ tự hoặc số đo vòng "+stem)
                rounds.append(dict(label=label,px=px,**rd))
                drift.append(rd["fps"])
            v={name:float(s[name]) for name in (
                "total_fps","total_mean_ms","total_p50_ms","total_p95_ms","total_p99_ms",
                "rss_peak_mib","model_mib","pre_mean_ms","ort_mean_ms","post_mean_ms",
                "wall_fps","cpu_process_pct","cpu_system_pct","p50_delta_pct","rss_delta_mib")}
            check(all(math.isfinite(x) for x in v.values()),"Giá trị không hợp lệ")
            results.append(dict(label=label,source=group,model=k,sha256=log["model_sha256"],
                px=px,samples=len(ms),**v,round_min_fps=min(drift),round_max_fps=max(drift),
                over_125_ms=sum(x>125 for x in ms),over_500_ms=sum(x>500 for x in ms),
                started=log["started"]))
    check(len({x["sha256"] for x in video})==5 and len(results)==10 and len(rounds)==30,"Thiếu cấu hình")
    return results,rounds,video,host


def export(rows):
    f=io.StringIO(newline="")
    writer=csv.DictWriter(f,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode("utf-8-sig")


def main():
    from render31 import page, markdown
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    check_only=cli.parse_args().verify
    rows,rounds,video,host=aggregate()
    outputs={"comparison.csv":export(rows),"rounds.csv":export(rounds),"video.csv":export(video),
             "index.html":page(rows,rounds,video,host).encode("utf8"),
             "results.md":markdown(rows,video,host).encode("utf8")}
    for name, content in outputs.items():
        dest=HERE/name
        if check_only:
            check(dest.read_bytes()==content, "Kết quả lệch dữ liệu gốc "+name)
        else:
            dest.write_bytes(content)
    print("OK ·",host["cpu"],"·",len(video),"ONNX ·",len(rows),"cấu hình ·",len(rounds),
          "vòng ·",sum(r["samples"] for r in rows),"mẫu ·",len(outputs),"tệp đối chiếu")
    print("OK · 198 ảnh valid chung · 20 ảnh khởi động/cấu hình · CPUExecutionProvider · 4 luồng")
    print("OK · Mã băm ONNX khớp gói 26.6.29 và mốc 26.6.30 · Tách riêng TRIAL")


if __name__=="__main__":
    main()
