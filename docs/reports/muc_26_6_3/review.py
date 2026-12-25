"""Read six results without importing or executing code from Drive."""
import csv
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

from reference import P, FILES, GT_SHA, require, metrics, compare


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def checked(path, expected):
    require(path.is_file() and path.stat().st_size>0 and sha(path)==expected,
            f"Thiếu hoặc sai SHA-256 của {path.name}")


def equal_metrics(actual, expected, label):
    for k,v in expected.items():
        got = actual[k]
        if isinstance(v,float):
            ok = type(got) in (int,float) and math.isclose(got,v,abs_tol=1e-10,rel_tol=0)
        else:
            ok = type(got) is type(v) and got==v
        require(ok, f"{label} · {k} lưu {got}, tính lại {v}")


def verify_request(f, spec, batch):
    req = read(f/"request.json")
    require(req["weights"]==spec["weights"] and re.fullmatch("[0-9a-f]{64}",req["sha256"]),
            "Sai khởi tạo trong request.json")
    if spec["id"]=="A_ssdlite":
        expected = dict(batch=batch,seed=P["train"]["seed"],amp=True,ema=False,
                        optimizer="AdamW",device=P["runtime"]["device"])
        actual = req
    else:
        m = P["metrics"]
        expected = {**P["train"],**P["augment"][spec["recipe"]]}
        expected.update(batch=batch,nbs=batch,name=spec["id"],imgsz=spec["size"],nms=spec["nms"],
                        conf=m["ap_min_score"],iou=m["nms_iou"],max_det=m["max_predictions"],
                        device=P["runtime"]["device"],resume=False)
        actual = req["args"]
    for name,value in expected.items():
        require(name in actual and actual[name]==value,f"request.json khác giao thức ở {name}")
    return req["sha256"]


def verify_history(f, key, history, trained):
    require(0<len(history)==trained["epochs"]<=P["train"]["epochs"],"Sai số epoch")
    steps = 0
    for i, row in enumerate(history,1):
        require(row["epoch"]==i and row["steps"]>=steps and 0<=row["ap_native"]<=1,
                f"Nhật ký epoch {i} không hợp lệ")
        steps = row["steps"]
    best = max(history,key=lambda x:(x["ap_native"],0 if key=="A_ssdlite" else x["epoch"]))
    require(steps==trained["steps"] and steps>0 and best==trained["best"],"Sai bước tối ưu hoặc epoch tốt nhất")
    results = f/key/"results.csv"
    checked(results,trained["results_sha256"])
    with results.open(encoding="utf-8-sig",newline="") as stream:
        reader = csv.reader(stream)
        require(next(reader,[""])[0].strip()=="epoch" and
                [int(row[0]) for row in reader]==list(range(1,len(history)+1)), "Sai thứ tự results.csv")
    for name in ("best","last"):
        checked(f/key/"weights"/(name+".pt"), trained[name+"_sha256"])


def evaluate_saved(f, spec, stamp, history, state):
    key = spec["id"]
    hashes = FILES[key[0]]
    require(stamp["files"]==hashes, "Khác mã notebook gốc")
    for name,digest in hashes.items():
        checked(f/name,digest)
    state["initial_sha256"] = verify_request(f,spec,state["batch"])
    trained = read(f/"trained.json")
    verify_history(f,key,history,trained)
    link = read(f/"complete.json")
    require(re.fullmatch(r"eval_[a-f0-9]{10}",link["directory"]), "Sai tên thư mục eval")
    out = f/link["directory"]
    checked(out/"metrics.json",link["sha256"])
    summary = read(out/"metrics.json")
    require(summary["run"]==key and summary["split"]=="valid" and
            summary["best_sha256"]==trained["best_sha256"], "Sai mô hình, tập hoặc checkpoint")
    require(summary["provider"]==["CPUExecutionProvider"], "Sai provider ONNX")
    sizes = list(map(str,spec["eval"]))
    require(set(summary["valid"])==set(sizes),"Sai cỡ ảnh valid")
    files = summary["hashes"]
    expected = {"valid_gt.json","best.onnx"} | {
        f"valid_{s}_{b}.json" for s in sizes for b in ("pt","onnx")}
    require(set(files)==expected,"Thiếu hoặc thừa tệp trong danh sách mã băm")
    for name in expected:
        checked(out/name,files[name])
    gt = read(out/"valid_gt.json")
    require(hashlib.sha256(json.dumps(gt,sort_keys=True).encode()).hexdigest()==GT_SHA,
            "Ground truth khác valid v14_final")
    ids = {im["id"] for im in gt["images"]}
    rows = []
    for size in sizes:
        pair = summary["valid"][size]
        calculated = {}
        for backend in ("pt","onnx"):
            name = f"valid_{size}_{backend}.json"
            preds = read(out/name)
            require(isinstance(preds,list) and all(
                d["image_id"] in ids and d["category_id"]==1 and 0<=d["score"]<=1
                and len(d["bbox"])==4 and all(math.isfinite(x) for x in d["bbox"])
                and min(d["bbox"][2:])>0 for d in preds),f"Sai dự đoán {name}")
            calculated[backend] = metrics(gt,preds,P["metrics"])
            equal_metrics(pair[backend],calculated[backend],name)
        diff = compare(calculated,P["export"])
        equal_metrics(pair["conversion"],diff,"PT/ONNX "+size)
        for backend in ("pt","onnx"):
            rows.append(dict(run=key,size=int(size),backend=backend,**calculated[backend],**diff))
    state.update(best_epoch=trained["best"]["epoch"],steps=trained["steps"],
                 metrics_sha256=link["sha256"],directory=link["directory"],
                 best_sha256=trained["best_sha256"],onnx_sha256=files["best.onnx"],
                 run_sha256=sha(f/"run.json"),trained_sha256=sha(f/"trained.json"),
                 request_sha256=sha(f/"request.json"),prediction_hashes=files)
    return rows


def inspect_one(f,spec,state,full):
    key = spec["id"]
    if not f.is_dir():
        state.update(status="MISSING",detail="Chưa thấy thư mục trên Drive này")
        return []
    history = read(f/"epochs.json") if (f/"epochs.json").is_file() else []
    if history:
        state["epoch"] = history[-1]["epoch"]
        state["steps"] = history[-1]["steps"]
    elif (f/key/"results.csv").is_file():
        # A partial write at the end of the CSV never counts as a saved epoch.
        with (f/key/"results.csv").open(encoding="utf-8-sig",newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader,[])
            for i,row in enumerate(reader,1):
                if (not header or header[0].strip()!="epoch" or len(row)!=len(header)
                        or row[0].strip()!=str(i) or not all(v.strip() for v in row)):
                    break
                state["epoch"] = i
    if (f/"resume_log.json").exists():
        state["resumes"] = len(read(f/"resume_log.json"))
    for i in (0,1):
        path = f/"resume"/f"slot{i}.json"
        if path.is_file():
            try:
                state["slot"] = max(state["slot"] or 0,int(read(path)["epoch"]))
            except (KeyError,TypeError,ValueError,OSError):
                state["slot_note"] = "Có nhật ký dự phòng chưa đọc được"
    done = (f/"complete.json").is_file()
    if not done and not (f/"run.json").exists():
        state.update(status="PARTIAL",detail="Thiếu run.json, chờ kiểm tra đồng bộ")
        return []
    stamp = read(f/"run.json")
    require(stamp["batch"]==state["batch"] and stamp["run"]==key,"Sai batch hoặc mã lượt")
    require(stamp["dataset"]==P["dataset"]["sha256"] and stamp["split"]=="valid","Sai dataset hoặc split")
    state["gpu"] = stamp.get("environment",{}).get("gpu")
    if not done:
        failures = sorted(f.glob("failure_*.json"))
        if (f/"trained.json").is_file():
            state.update(status="WAIT_EVAL",detail="Đã train, chờ xuất ONNX và chấm valid")
        else:
            state.update(status="PARTIAL",detail="Chưa có trained.json, kiểm tra phiên Colab")
        if failures:
            state["detail"] += f" · Có {len(failures)} nhật ký lỗi"
        return []
    if not full:
        state.update(status="READY",detail="Có complete.json, chưa đối chiếu")
        return []
    rows = evaluate_saved(f,spec,stamp,history,state)
    warnings = sorted({str(row["size"]) for row in rows if not row["passed"]})
    if warnings:
        state.update(status="ONNX_WARNING",detail="Vượt ngưỡng chuyển đổi ở "+", ".join(warnings))
    else:
        state.update(status="VERIFIED",detail="Đã đối chiếu valid")
    return rows


def group_batch(root):
    if (root/"batch4/OOM.json").exists():
        return None
    return 4 if (root/"batch8/OOM.json").exists() else 8


def inspect_runs(root, full=False):
    states, rows = [], []
    for spec in P["runs"]:
        key = spec["id"]
        group = "26_5" if key.startswith("A_") else "26_4"
        batch = group_batch(root/group)
        state = dict(run=key,batch=batch,epoch=None,slot=None,resumes=0,gpu=None)
        states.append(state)
        if not batch:
            state.update(status="OOM_STOP",detail="Có batch4/OOM.json, dừng nhóm")
            continue
        f = root/group/f"batch{batch}"/key
        state["path"] = f.relative_to(root).as_posix()
        if full:
            print("Đang đối chiếu",key,flush=True)
        try:
            rows.extend(inspect_one(f,spec,state,full))
        except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,
                AssertionError,csv.Error) as error:
            state.update(status="ERROR",detail=f"{type(error).__name__} · {error}")
    return states,rows


def write_csv(path, rows):
    with path.open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def publish(root, states, rows):
    expected = {(s["id"],size,b) for s in P["runs"] for size in s["eval"] for b in ("pt","onnx")}
    if ([s["run"] for s in states]!=[s["id"] for s in P["runs"]]
        or any(s["status"] not in ("VERIFIED","ONNX_WARNING") for s in states)
        or len(rows)!=len(expected) or {(r["run"],r["size"],r["backend"]) for r in rows}!=expected):
        return None
    for state in states:
        f = root/state["path"]
        require(group_batch(f.parent.parent)==state["batch"],"Nhóm đổi batch, cần kiểm tra lại")
        marker = read(f/"complete.json")
        require(marker==dict(sha256=state["metrics_sha256"],directory=state["directory"]),
                "Kết quả vừa thay đổi, hãy chạy lại")
    now = datetime.now(timezone.utc)
    dest = root/"26_6_3"/now.strftime("%Y%m%d_%H%M%S_%f_UTC")
    dest.mkdir(parents=True,exist_ok=False)
    for group in ("A","B"):
        write_csv(dest/f"valid_{group}.csv",[r for r in rows if r["run"][0]==group])
    cols = ("run","batch","gpu","epoch","best_epoch","steps","resumes","status","detail",
            "path","directory","metrics_sha256","best_sha256","onnx_sha256")
    write_csv(dest/"runs.csv",[{k:s.get(k) for k in cols} for s in states])
    from importlib.metadata import version
    manifest = dict(pycocotools=version("pycocotools"),created=now.isoformat(),split="valid",dataset=P["dataset"]["sha256"],
                    protocol=FILES["A"]["protocol.yaml"],source_files=FILES,states=states,
                    csv={p.name:sha(p) for p in dest.glob("*.csv")})
    (dest/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),"utf8")
    return dest


def run(root, full=False):
    require(root.is_dir(),f"Không có thư mục {root}")
    states,rows = inspect_runs(root,full)
    print("Lượt | Batch | Epoch ghi nhận | Slot ghi nhận | Trạng thái")
    for s in states:
        print(s["run"],s["batch"] or "–",s["epoch"] or "–",s["slot"] or "–",
              s["status"],s["detail"],s.get("slot_note",""),sep=" | ")
    ready = sum(s["status"] in ("READY","VERIFIED","ONNX_WARNING") for s in states)
    print(f"{ready}/6 lượt có kết quả{' đã kiểm tra' if full else ' theo dấu complete.json'}")
    if not full:
        print("Chỉ đọc tiến độ. Chọn TONG_HOP để tính lại trên valid.")
        return None
    dest = publish(root,states,rows)
    if dest:
        print("Đã xuất 4 dòng A và 16 dòng B tại",dest)
        if any(s["status"]=="ONNX_WARNING" for s in states):
            print("CẢNH BÁO · Có lượt vượt ngưỡng chuyển đổi ONNX, xem runs.csv.")
    else:
        print("Chưa đủ 6 lượt hợp lệ. Chưa xuất bảng tổng hợp.")
    return dest


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("root",type=Path,help="Thư mục DATN26 đã tải về")
    parser.add_argument("--full",action="store_true",help="Tính lại và xuất kết quả")
    options = parser.parse_args()
    run(options.root,options.full)
