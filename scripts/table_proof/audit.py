"""Independent checks of the archived 22.6.1 results. No inference or report writes."""
from collections import Counter
from hashlib import sha256
import csv
import io
import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist, median
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPORT = "docs/reports/muc_22_6_1/"
TABLES = REPORT + "tables.json"
WORD = REPORT + "Bang_ket_qua_DATN_22_6_1.docx"
SWEEP = REPORT + "sweep.json"
DATA = "artifacts/evaluation/gt_v1_1/"
OFFICIAL = DATA + "verified/system_eval_results.json"
GT = "configs/ground_truth/v1.1/labels.json"
MODELS = "artifacts/experiments/model_comparison/results/all_models_test_direct.json"
SMALL = "artifacts/evaluation/retrain_22_4_5/summary.json"
STATIC = "docs/reports/muc_13_9/"
SIGNS = "docs/reports/muc_18/signs.csv"
TRACE = "artifacts/evaluation/gt_v1_diagnostics/trace.csv"
T11 = "artifacts/evaluation/contact_22_4_4/t11.csv"
SCALE = [DATA + f"scale/round_{n}.json" for n in (1,2)]
BYTE = [DATA + f"bytetrack/round_{n}.json" for n in (1,2)]
EXPORT = "configs/ground_truth/v1.1/sources/gt_all_20261221_203711_026469.json"
PICTURES = [REPORT+f"chi_tiet/{key}.png" for key in ("V1_OBJ_6","V3_OBJ_16","V3_OBJ_17","T11")]
BASE = [GT, OFFICIAL, SWEEP, EXPORT]
PROTOCOL = "object_alert_v3"

SHORT = ["Bốn mô hình", "Biển nhỏ", "Bảy kịch bản", "Kết quả tổng hợp",
         "Ngưỡng giao ROI", "Thời gian xác nhận", "Điều kiện đáy", "Phân bố theo ROI",
         "Từng video", "Lượt suy luận", "ByteTrack", "Tốc độ trên ảnh",
         "Lịch 640 / 960", "Phân tích lỗi"]
METHOD = [
    "Đối chiếu 4 mô hình trên 267 ảnh kiểm thử, 718 hộp ở 960 px. Đọc precision, recall, f1, map50 và map50_95 từ imgsz_960, nhân 100. F1 lấy từ lần đo gốc để tránh làm tròn hai lần.",
    "Cộng các hộp theo bề ngang ở cỡ 640. Số đúng mỗi cỡ bằng số hộp chỉ thấy ở cỡ đó cộng số thấy ở cả hai. Recall = số đúng / số hộp. Kiểm tra tổng theo từng dòng small.csv.",
    "Đếm biển có ít nhất một cảnh báo theo nhóm inside và outside + moving. Nhóm review để riêng. Cột hồ sơ đếm tất cả cảnh báo. Thời lượng theo kịch bản gốc. Không cộng bảy cảnh này vào sáu video chấm GT.",
    "Đếm từng đối tượng theo nhãn và trạng thái xác nhận. Precision = TP / (TP + FP). Recall = TP / (TP + FN). F1 = 2TP / (2TP + FP + FN). Khoảng Wilson 95% chỉ áp dụng cho Precision và Recall.",
    "Giữ 3 giây, thay tỷ lệ giao tối thiểu. Với mỗi mức, đối chiếu mã biển với GT và đếm từ các dòng kết quả trong sweep.json. F1 = 2TP / (2TP + FP + FN).",
    "Giữ mức giao 30%. Với mỗi TP, tìm khung xác nhận đầu tiên của vết trong alerts. Thời điểm = (khung − 1) / FPS nguồn. Lấy trung vị và giá trị lớn nhất. Đây là thời gian trong video.",
    "So bốn tổ hợp nofoot0, o0, nofoot30 và base trên cùng chuỗi quan sát. Đếm kết quả từng biển khi thay ngưỡng giao và bật hoặc tắt xét đáy.",
    "Tính lại diện tích giao của hộp nhãn với từng đa giác ROI, chia diện tích hộp rồi lấy giá trị lớn nhất. Chia nhóm trước khi làm tròn. Loại dòng ngoài nhãn. Dấu gạch ngang nghĩa là nhóm không có nhãn dương.",
    "Nhóm từng dòng theo video_id. Dương = TP + FN. Dòng tổng tính từ số đếm cả sáu clip, không lấy trung bình các tỷ lệ. Có thể lọc các dòng bên dưới theo mã biển hoặc kết quả.",
    "Từ từng clip của default, đếm bước 960, lấy tổng số bước trừ số này để tính lượt 640. Hộp thấy thật và hộp tạm có thể xuất hiện nhiều lần trên cùng một biển.",
    "Lấy các mã FN ở mặc định. Với mỗi cấu hình, cộng total_detections của các mã này, đếm cảnh báo trong cả sáu clip rồi chấm lại theo trạng thái. Đối chiếu hai lượt chạy.",
    "Đối chiếu validation.json và runtime.json trên 257 ảnh xác thực. Hai cột mAP nhân 100. TB và P95 tính bằng ms. Kiểm tra ảnh/s bằng 1.000 chia thời gian trung bình. Không gồm đọc video hoặc bám vết.",
    "Cộng thời gian sáu clip theo từng lượt chạy. Lấy trung vị của hai lượt. Lượt AI/s = số lần suy luận / trung vị giây chạy. Giây CPU cộng nhiều luồng. Kiểm tra F1 từ các dòng chấm của cả hai lượt.",
    "Chọn ba FN và một FP hiện tại, mỗi trường hợp có 80 lượt trong trace.csv. Hộp gần đếm các dòng có pre_conf. Thấy thật đếm kind = seen. Hộp tạm không được tính. Vị trí chân đế T11 vẫn cần người xem xác nhận.",
]


def read_json(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))


def sources(rois):
    return [[MODELS], [SMALL, STATIC+"small.csv"], [SIGNS, "docs/reports/muc_18/evaluation.json"],
            BASE, [GT, SWEEP], [GT, SWEEP], [GT, SWEEP], [*BASE, *rois], BASE, SCALE,
            [*BASE, *BYTE], [STATIC+"validation.json", STATIC+"runtime.json"], [GT, *SCALE],
            [*BASE, TRACE, T11, *PICTURES]]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fmt(v, digits=2):
    return f"{v:.{digits}f}".replace(".", ",")


def pct(v):
    return fmt(v * 100)


def interval(hits, n):
    z = NormalDist().inv_cdf(.975)
    a = hits + z*z/2
    b = z * sqrt(hits*(n-hits)/n + z*z/4)
    return "–".join(pct(round((a+x)/(n+z*z),4)) for x in (-b,b))


def score(rows):
    c = Counter(r["eval_result"] for r in rows)
    a,b,d,e = [c[k] for k in ("TP","FP","FN","TN")]
    return [a,b,d,e,pct(a/(a+b)),pct(a/(a+d)),pct(2*a/(2*a+b+d))]


def validate(rows, labels):
    seen = set()
    tracks = set()
    for r in rows:
        oid, vid, label = r["object_id"], r["video_id"], r["gt_label"]
        hit = r["system_status"] == "CONFIRMED"
        if label == "BACKGROUND":
            check(hit and oid not in labels, f"Cảnh báo ngoài nhãn sai ở {oid}")
        else:
            check(oid in labels and oid not in seen, f"Thiếu hoặc trùng mã {oid}")
            seen.add(oid)
            ref = labels[oid]
            check((vid,label)==(ref["video_id"],ref["ground_truth_label"]), f"Sai nhãn {oid}")
        if hit:
            key = (vid, r["matched_track_id"])
            check(key[1] is not None and key not in tracks, f"Cảnh báo trùng {oid}")
            tracks.add(key)
        want = ("TP" if hit else "FN") if label=="VIOLATION" else ("FP" if hit else "TN")
        check(want == r["eval_result"], f"{oid} phải là {want}")
    check(seen == labels.keys(), "Thiếu dòng chấm theo GT")
    return tracks


def static(n, data):
    if n == 1:
        group = data[MODELS]["imgsz_960"]
        for key in ("yolov8n_retrain_960","yolo11n_960","yolo12n_960","yolo26n_960"):
            m = group[key]
            check((m["images"],m["instances"]) == (267,718), key)
            yield [m["model_name"].replace("(Retrain)", "(huấn luyện lại)")] + [
                pct(m[k]) for k in ("precision","recall","f1","map50","map50_95")]
    elif n == 2:
        groups = data[SMALL]["datasets"]["v13_7"]["splits"]["valid"]["runtime_onnx"]
        all_rows = Counter(r["runtime_onnx"] for r in data[STATIC+"small.csv"])
        check(all_rows == sum(map(Counter,groups.values()),Counter()), "Tổng small.csv lệch nhóm hộp")
        for name,g in zip(("Rộng ≤ 16 px","Rộng > 16 px","Tất cả biển nhỏ"),
                          (groups["small_w16"], groups["small_other"], all_rows)):
            total = sum(g.values())
            a,b = (g[k]+g["640+960"] for k in ("640","960"))
            yield [name,total,a,pct(a/total),b,pct(b/total),g["miss"]]
    elif n == 3:
        signs = data[SIGNS]
        def row(name, seconds, group):
            def ratio(keys):
                part = [r for r in group if r["group"] in keys]
                good = sum(bool(json.loads(r["alerts"])) for r in part)
                return f"{good}/{len(part)}" if part else "—"
            return [name,seconds,ratio({"inside"}),ratio({"outside","moving"}),
                    sum(r["group"]=="review" for r in group),sum(len(json.loads(r["alerts"])) for r in group)]
        titles = ["Ban ngày","Biển đang di chuyển","Che khuất","Ngoài ROI","Thiếu sáng","Bóng đổ","Đông xe"]
        durations = [10]*6+[8]
        for i, name in enumerate(titles,1):
            yield row(f"{i:02}  {name}", durations[i-1],[r for r in signs if int(r["scene"])==i])
        total = row("Tổng",sum(durations),signs)
        check(total[-1]==data["docs/reports/muc_18/evaluation.json"]["edge"]["alerts"],"Tổng hồ sơ khác mục 18")
        yield total
    else:
        for size in ("640","960"):
            for key,title in (("pt","PyTorch mặc định"),("pt_e2e","PyTorch E2E"),("onnx","ONNX Runtime")):
                v = data[STATIC+"validation.json"]["results"][key][size]
                r = data[STATIC+"runtime.json"]["results"][size]["speed"][key]
                check(r["n"]==v["images"]==257 and v["labels"]==704, key)
                check(fmt(1000/r["mean_ms"]) == fmt(r["images_per_second"]), "Tốc độ khác thời gian TB")
                yield [title,size,pct(v["mAP50"]),pct(v["mAP50_95"]),fmt(r["mean_ms"]),
                       fmt(r["p95_ms"]),fmt(1000/r["mean_ms"])]


def trials(n, data, labels, base):
    a,b = [data[p] for p in (BYTE if n==11 else SCALE)]
    check(list(a)==list(reversed(b)), "Thứ tự lượt chạy khác thiết kế")
    if n == 10:
        rows = []
        for i,c in enumerate(a["default"]["clips"],1):
            high = len(c["steps_960"])
            low = c["inference_count"]-high
            check(c["tracker_imgsz_counts"]=={"640":low,"960":high}, "Sai lịch 640/960")
            rows.append([f"Video {i}",low,high,c["observed_boxes"],c["coasted_boxes"],len(c["alerts"])])
        return rows + [["Tổng",*map(sum,list(zip(*rows))[1:])]]
    missed = {r["object_id"] for r in base if r["eval_result"]=="FN"}
    names = (["Mặc định","Ngưỡng ghép 0,85","Ngưỡng ghép 0,90","Tắt kết hợp điểm","Ngưỡng cao 0,12",
              "Cao 0,12 và tắt kết hợp điểm"] if n==11 else
             ["640/960 chu kỳ 16","640 cố định","640/960 chu kỳ 4","960 cố định"])
    keys = (["default","match85","match90","no_fuse","high12","high12_no_fuse"] if n==11
            else ["default","fixed640","adaptive4","fixed960"])
    output = []
    for k, name in zip(keys,names):
        rows = a[k]["metrics"]["rows"]
        check(rows == b[k]["metrics"]["rows"], f"Hai lượt khác nhau ở {name}")
        alerts = validate(rows,labels)
        for run in (a[k],b[k]):
            events = [(clip["video_id"],e["track_id"]) for clip in run["clips"] for e in clip["alerts"]]
            check(len(events)==len(alerts) and set(events)==alerts, f"Cảnh báo lệch ở {name}")
        s = score(rows)
        if n==11:
            seen = sum(r["total_detections"] for r in rows if r["object_id"] in missed)
            output.append([name,seen,len(alerts),*s[:3],s[-1]])
        else:
            def time(field):
                return median(round(sum(c[field] for c in run[k]["clips"]),5) for run in (a,b))
            wall = time("wall_sec")
            steps = sum(c["inference_count"] for c in a[k]["clips"])
            high = sum(len(c["steps_960"]) for c in a[k]["clips"])
            output.append([name,high,"/".join(map(str,s[:3])),s[-1],fmt(time("process_cpu_sec")),
                           fmt(wall),fmt(steps/wall)])
    return output

def geometry(data, base, labels, videos):
    from shapely.geometry import Polygon, box
    groups = [[] for _ in range(4)]
    for oid,item in labels.items():
        rect = box(*item["approx_box_xyxy"])
        roi = data[videos[item["video_id"]]["roi_path"]]
        v = max(Polygon(p).intersection(rect).area/rect.area for p in roi["polygons"])
        check(abs(v-data[SWEEP]["reference_overlap"][oid])<1e-8, f"Sai tỷ lệ giao {oid}")
        groups[sum(v>=threshold for threshold in (.3,.5,.75))].append(oid)
    names = ["Dưới 30%","Từ 30% đến dưới 50%","Từ 50% đến dưới 75%","Từ 75% đến 100%","Tổng"]
    for name, ids in zip(names, groups+[list(labels)]):
        pos = sum(labels[i]["ground_truth_label"]=="VIOLATION" for i in ids)
        tp = sum(r["eval_result"]=="TP" and r["object_id"] in ids for r in base)
        yield [name,len(ids),pos,len(ids)-pos,tp,pos-tp,pct(tp/pos) if pos else "—"]


def mistakes(data, base):
    for item in base:
        outcome = item["eval_result"]
        if outcome not in ("FN","FP"):
            continue
        key = item["object_id"]
        rows = [r for r in data[TRACE] if r["object_id"]==key]
        check([int(r["frame"]) for r in rows]==list(range(1,241,3)), f"Thiếu khung {key}")
        seen = sum(r["kind"]=="seen" for r in rows)
        check(seen==item["total_detections"] and all(int(r["track"])==item["matched_track_id"] for r in rows),key)
        near = sum(bool(r["pre_conf"]) for r in rows)
        seconds = fmt(max(float(r["seconds"]) for r in rows),3)
        if key=="V1_OBJ_6":
            valid,span = max((int(r["valid"]),int(r["span"])) for r in rows if r["valid"] and float(r["seconds"])>=3)
            note = f"Khi đủ 3 giây, mật độ cao nhất {valid}/{span}, cần {(span*3+3)//4}/{span}."
        elif key=="V3_OBJ_16":
            lost = sum(bool(r["pre_conf"]) and r["kind"]!="seen" for r in rows)
            note = f"Chỉ tích lũy {seconds} giây. Có {lost} lượt có hộp gần nhưng vết mất dấu."
        elif key=="V3_OBJ_17":
            high = sum(float(r["pre_conf"] or 0)>=.22 for r in rows)
            note = f"Tích lũy tối đa {seconds} giây. Chỉ {high} hộp gần đạt điểm 0,22."
        else:
            check(key=="UNMATCHED_videotest6_T11" and len(data[T11])==seen and
                  all(float(r[p+"_px"])>=0 for r in data[T11] for p in ("left","center","right")),key)
            key = "Video 6, T11"
            note = "Cả ba điểm đáy ở trong ROI khi thấy thật. Chưa xác định được chân đế."
        yield [key,outcome,near,seen,note]


def calculate(n, data, objects):
    if n in (1,2,3,12):
        return list(static(n,data))
    if n==10:
        return trials(n,data,{},[])
    gt = data[GT]
    videos = gt["video_sources"]
    labels = {r["object_id"]:r for r in gt["ground_truth_items"]}
    check(gt["metadata"]["version"]=="1.1" and len(labels)==len(gt["ground_truth_items"])==45, "Sai GT v1.1")
    if EXPORT in data:
        check(data[EXPORT]["metadata"]["revision"]==87 and
              data[EXPORT]["ground_truth_items"]==gt["ground_truth_items"],"Lệch bản duyệt số 87")
    if n==13:
        return trials(n,data,labels,[])
    sweep = data[SWEEP]
    check(sweep["protocol"]==PROTOCOL and len(sweep["profiles"])==16, "Sai giao thức hoặc thiếu cấu hình")
    profiles = sweep["profiles"]
    base = profiles["base"]["rows"]
    if OFFICIAL in data:
        report = data[OFFICIAL]
        meta = report["metadata"]
        check(meta["ground_truth_version"]=="1.1" and meta["scoring_protocol"]==PROTOCOL and
              meta["reviewed_revision"]==87, "Sai phiên bản bộ chấm")
        rows = report["metrics_version_b_official"]["item_evaluations"]
        validate(rows,labels)
        fields = ("video_id","object_id","matched_track_id","system_status","gt_label","eval_result","total_detections")
        def signatures(group):
            return {tuple(r[k] for k in fields) for r in group}
        check(len(rows)==len(base) and signatures(rows)==signatures(base), "Lệch giữa kết quả chính và cấu hình base")
        for r in rows:
            if n!=14 or r["eval_result"] in ("FP","FN"):
                objects.append([Path(videos[r["video_id"]]["path"]).name,r["object_id"],r["description"],
                                r["gt_label"],r["matched_track_id"],r["system_status"],r["eval_result"]])
    if n==4:
        tp,fp,fn,_,p,r,f = score(base)
        return [["Precision",f"{tp} / ({tp} + {fp})",p,interval(tp,tp+fp)],
                ["Recall",f"{tp} / ({tp} + {fn})",r,interval(tp,tp+fn)],
                ["F1",f"{2*tp} / ({2*tp} + {fp} + {fn})",f,"Không tính"]]
    if n==8:
        return list(geometry(data,base,labels,videos))
    if n==9:
        out = []
        for vid,src in list(videos.items())+[(None,None)]:
            part = [r for r in base if not vid or r["video_id"]==vid]
            s = score(part)
            out.append([Path(src["path"]).name if src else "Tổng",s[0]+s[2],*s])
        return out
    if n==11:
        return trials(n,data,labels,base)
    if n==14:
        return list(mistakes(data,base))
    keys = {5:["o10","o20","base","o40","o50","o70","o75"],
            6:["t1","t2","t2.5","base","t3.5","t4","t5"],
            7:["nofoot0","o0","nofoot30","base"]}[n]
    output = []
    for k in keys:
        profile = profiles[k]
        rows = profile["rows"]
        hits = validate(rows,labels)
        events = {(vid,e["track_id"]) for vid,group in profile["alerts"].items() for e in group}
        check(events==hits, f"Vết cảnh báo lệch cấu hình {k}")
        s = score(rows)
        if n==5:
            output.append([str(profile["overlap_pct"])+"%",*s])
        if n==6:
            times = []
            for r in rows:
                if r["eval_result"]=="TP":
                    vid = r["video_id"]
                    first = min(e["frame"] for e in profile["alerts"][vid] if e["track_id"]==r["matched_track_id"])
                    times.append((first-1)/videos[vid]["fps"])
            output.append([fmt(profile["seconds"],1),*s[:4],s[-1],fmt(median(times),3),fmt(max(times),3)])
        if n==7:
            output.append(["> 0%" if not profile["overlap_pct"] else f'≥ {profile["overlap_pct"]}%',
                           "Có" if profile["foot"] else "Không",*s])
    return output


def word_cells(raw):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    def text(cell):
        return "".join(e.text or "" for e in cell.iter(ns+"t"))
    with ZipFile(io.BytesIO(raw)) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
        notes = ET.fromstring(z.read("word/footnotes.xml"))
    tables = [[[text(c) for c in r.findall(ns+"tc")] for r in t.findall(ns+"tr")] for t in doc.iter(ns+"tbl")]
    check(len(tables)==14, "Word phải có 14 bảng")
    return tables,{int(e.get(ns+"id")): text(e).strip() for e in notes}


def compare(name, actual, expected, errors):
    if len(actual)!=len(expected):
        errors.append(f"{name} có {len(actual)} hàng, cần {len(expected)}.")
    for i,(a,b) in enumerate(zip(actual,expected),1):
        if len(a)!=len(b):
            errors.append(f"{name} hàng {i} lệch số cột.")
        for j,(v,w) in enumerate(zip(a,b),1):
            if str(v)!=str(w):
                errors.append(f"{name} hàng {i}, cột {j} ghi “{v}”. Giá trị đối chiếu là “{w}”.")


def audit(root=ROOT):
    pins = read_json(HERE/"inputs.json")
    rois = [p for p in pins if p.startswith("configs/roi_")]
    data, failures, digests = {}, {}, {}
    for name, pinned in pins.items():
        try:
            raw = (root/name).read_bytes()
            digests[name] = sha256(raw).hexdigest()
            if digests[name]!=pinned:
                failures[name] = "SHA-256 khác bản đã chốt"
            if name in PICTURES:
                data[name] = True
            elif name==WORD:
                data[name] = word_cells(raw)
            elif name.endswith(".csv"):
                data[name] = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
            else:
                data[name] = json.loads(raw.decode("utf-8-sig"))
        except Exception as exc:
            failures[name] = f"Không đọc được tệp ({type(exc).__name__})"
    result = []
    for n, paths in enumerate(sources(rois),1):
        files = paths+[TABLES,WORD]
        shared = {p for p in (TABLES,WORD) if p in failures and p in data}
        warnings = [f"{p} · {failures[p]}" for p in sorted(shared)]
        errors = [f"{p} · {failures[p]}" for p in files if p in failures and p not in shared]
        row = dict(n=n,short=SHORT[n-1],title=SHORT[n-1],method=METHOD[n-1],errors=errors,warnings=warnings,
                   columns=[],computed=[],cells=0,objects=[],files=[
                       dict(path=p,expected=pins[p],actual=digests.get(p,"")) for p in files])
        result.append(row)
        try:
            if TABLES in data:
                table = data[TABLES][n-1]
                check(len(data[TABLES])==14 and table["n"]==n,"Sai thứ tự bảng")
                row.update(title=table["title"],columns=table["columns"])
            if all(p in data for p in paths if p not in PICTURES):
                values = [[str(v) for v in line] for line in calculate(n,data,row["objects"])]
                row["computed"] = values
                if TABLES in data:
                    compare("JSON",table["data"],values,errors)
                if WORD in data:
                    native,notes = data[WORD]
                    compare("Word",native[n-1][1:],values,errors)
                    if TABLES in data:
                        compare("Tiêu đề Word",native[n-1][:1],[table["columns"]],errors)
                        check(notes.get(n)==table["source"], "Chú thích nguồn Word khác JSON")
                        row["cells"] = sum(map(len,native[n-1]))
        except Exception as exc:
            errors.append(f"Chưa kiểm chứng được bảng {n} ({type(exc).__name__}) · {exc}")
    return result

