"""Build chapter 4 from a verified development run, or replay only the pinned local trial."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
sys.path.insert(0, str(REPORTS/"muc_26_6_27"))
import select27
import evidence27 as ev
from decision27 import RUNS, verify_policy, check, read, sha, same
from verify_report import table
from figures28 import draw

CPU = REPORTS/"muc_26_6_25/trial_local"
VIDEO = REPORTS/"muc_26_6_26/trial_local"
TRIAL_MODEL = "8c3b397d354b47a26cbb63239180bfaec616013ac0dd1e4ac58daf5f9f7ec958"


def fmt(n, decimals=2):
    if n in ("", None):
        return "—"
    x = float(n)
    check(math.isfinite(x), "Giá trị không hữu hạn")
    return f"{x:.{decimals}f}".replace(".", ",")


def pct(n):
    return fmt(float(n)*100) if n not in ("",None) else "—"


def ratio(a,b):
    return a/b if b else None


TRIAL_VIDEO="79e25f3e0c747938f757006ac0fb5669e800255f33ed82b8189d25efba51adc3"
TRIAL_CPU="ed6a6c7d24408946e26e47d3516643f1978dbf597eacdd2aa7f14c5d86b0ede2"


def trial_sources():
    verify_policy()
    ev.cpu25.verify(CPU)
    ev.files(VIDEO,"checksums.json",{"gt.csv","regression.csv","truck.csv","official.csv",
             "writes.csv","timeline.csv","inputs.json","monitor.json","events.csv","items.csv"})
    c, v = read(CPU/"inputs.json"),read(VIDEO/"inputs.json")
    check(v["mode"] == c["mode"] == "trial" and v["pack_sha"] == sha(CPU/"inputs.json") and
          v["models"]["B_26n"]["sha"] == c["models"]["B_26n"]["sha256"] == TRIAL_MODEL and
          set(v["models"]) == {"B_26n"} and set(v["cases"]) == ev.CLIPS, "Sai mẫu TRIAL")
    check(sha(VIDEO/"checksums.json") == TRIAL_VIDEO and sha(CPU/"complete.json") == TRIAL_CPU,
          "Nhận xét bản thử chỉ áp dụng cho lần đo cũ đã khóa")
    return {"B_26n":TRIAL_MODEL}


def build_data(cpu, video, audit=None, selected=None):
    trial = audit is None
    if trial:
        check(cpu == CPU and video == VIDEO and selected is None,"Chỉ dùng bản thử cục bộ")
        hashes = trial_sources()
        choice = None
        keys = ["B_26n"]
    else:
        choice = read(selected/"decision.json")
        check(choice["sha256"] == dict(audit=sha(audit),cpu=sha(cpu/"complete.json"),
              video=sha(video/"checksums.json"),protocol=sha(REPORTS/"muc_26_6_27/SHA256SUMS")),
              "Sai phiên chọn")
        ev.files(selected,"decision.json",{"images.csv","priority.csv","sensitivity.csv","videos.csv"})
        keys = ["A_26n","A_ssdlite","B_v8n","B_11n","B_12n","B_26n"]
        hashes = choice["onnx"]
        check(set(hashes) == set(keys) and choice["pi4_selection"] is None,"Thiếu lượt")
    focus = "B_26n" if trial or not choice["shortlist"] else choice["shortlist"][0]
    order = [(k,h) for k in keys for h in (2,8)]
    def pairs(name):
        src = table(video/(name+".csv"))
        pairs = {(x["model"],int(x["hz"])):x for x in src}
        check(set(pairs)==set(order) and len(src)==len(order),name)
        return pairs
    gt,reg,tr = map(pairs,("gt","regression","truck"))
    official, writes, items = [table(video/(n+".csv")) for n in ("official","writes","items")]
    def group(data,k,h):
        return [r for r in data if r["model"]==k and int(r["hz"])==h]
    per_file = {}
    for k,h in order:
        counts, per_file[k,h] = ev.official(group(official,k,h))
        g = gt[k,h]
        tp,fp,fn = (counts[t] for t in ("tp","fp","fn"))
        check(all(int(g[n])==counts[n] for n in ("tp","fp","fn","tn")) and
              same(float(g["f1"]),ev.f1(counts)) and same(float(g["recall"]),tp/43) and
              (same(float(g["precision"]),tp/(tp+fp)) if tp+fp else not g["precision"]), "Sai điểm GT")
        w = group(writes,k,h)
        check(len(w)==13 and {r["scene"] for r in w}==ev.CLIPS and
              all(int(r["jpeg_verified"])==3*int(r["saved"]) for r in w), "Thiếu minh chứng")
    pages = []
    def page(title,intro,source,notes):
        pages.append(dict(title=title,intro=intro,source=source,notes=notes,tables=[]))
    def tab(title,headers,rows,weights):
        cols = headers.split("|")
        check(len(weights)==len(cols) and rows and all(len(r)==len(cols) for r in rows), title)
        pages[-1]["tables"].append(dict(title=title,columns=cols,rows=rows,widths=weights))
    def plot(kind,title,**kw):
        pages[-1]["figure"]=dict(kind=kind,title=title,**kw)
    if not trial:
        runs = read(audit)["runs"]
        scores = table(selected/"images.csv")
        priority = table(selected/"priority.csv")
        page("Huấn luyện và xác thực mô hình",
             "Sáu lượt cùng dùng v15_1_final. Nhóm A so sánh hai kiến trúc ở 320 px. Nhóm B so sánh bốn YOLO ở 640 px và đo bổ sung ở 960 px.",
             "26.6.24 · audit.json   /   26.6.27 · images.csv",
             "Tập valid có 198 ảnh, 598 hộp và 17 ảnh âm. Recall nhỏ dùng 127 hộp có cạnh ngắn dưới 16 px khi quy về 640. Cột ảnh âm đếm ảnh có ít nhất một phát hiện sai.")
        tab("Tiến trình sáu lượt huấn luyện","Lượt|Cỡ học (px)|Epoch|Epoch tốt nhất|Bước tối ưu|Số lần nối",
            [[k,RUNS[k]["size"],runs[k]["epochs"],runs[k]["best_epoch"],runs[k]["steps"],len(runs[k]["resumes"])] for k in keys],
            [20,15,13,20,17,15])
        tab("Kết quả ONNX trên tập xác thực (%)","Lượt|px|AP50|AP50–95|F1|Recall nhỏ|Ảnh âm có FP",
            [[r["model"],r["px"],pct(r["ap50"]),pct(r["ap"]),pct(r["f1"]),pct(r["small_recall"]),
              r["negative_fp_images"]+"/17"] for r in scores],[19,8,12,15,12,16,18])
        plot("paired","AP50–95 và Recall biển nhỏ ở kích thước cơ sở (%)",
             names=keys,series=["AP50–95","Recall nhỏ"],
             values=[[100*float(next(r[t] for r in priority if r["model"]==k)) for k in keys] for t in ("ap","small_recall")],
             limit=100)
    cpu_rows = table(cpu/"summary.csv")
    host = read(cpu/(cpu_rows[0]["model"]+"_"+cpu_rows[0]["px"]+".json"))["host"]
    cpu_name = host["board"] or host["cpu"]
    sizes = {k:sorted(int(r["px"]) for r in cpu_rows if r["model"]==k) for k in keys}
    speed = {(r["model"],int(r["px"])):r for r in cpu_rows}
    page("Hiệu năng bộ phát hiện trên CPU",
         ("Bản thử dùng models/best.onnx cũ, ký hiệu B_26n theo cấu hình chạy. Số đo này không dùng để xếp hạng v15_1_final. " if trial else "") +
         f"Máy đo dùng {cpu_name}. Mỗi cấu hình chạy 20 lượt khởi động và 3 vòng trên 198 ảnh valid, tổng cộng 594 mẫu. ONNX Runtime dùng 4 luồng.",
         "26.6.25 · summary.csv, run.json và mẫu thời gian từng ảnh",
         "Độ trễ toàn bộ gồm chuẩn bị ảnh, suy luận ONNX và hậu xử lý. P95 là phân vị 95 của các lần đo. RSS là bộ nhớ tiến trình tại các lần lấy mẫu. Các phép đo này chưa gồm bám vết, ghi ảnh hay dashboard.")
    tab("Độ trễ detector và bộ nhớ theo kích thước","Lượt|px|P50 (ms)|P95 (ms)|P99 (ms)|FPS|RSS (MiB)",
        [[k,s,*[fmt(speed[k,s][n]) for n in ("total_p50_ms","total_p95_ms","total_p99_ms","total_fps","rss_peak_mib")]]
         for k in keys for s in sizes[k]],[19,8,14,15,15,13,16])
    tab("Thời gian trung bình mỗi ảnh ở cỡ cơ sở (ms)","Lượt|px|Chuẩn bị|ONNX|Hậu xử lý|Tổng",
        [[k,sizes[k][0],*[fmt(speed[k,sizes[k][0]][n+"_mean_ms"]) for n in ("pre","ort","post","total")]]
         for k in keys],[21,10,18,16,19,16])
    plot("bars","Độ trễ P95 của bộ phát hiện (ms)",names=[f"{k} · {s}" for k in keys for s in sizes[k]],
         values=[float(speed[k,s]["total_p95_ms"]) for k in keys for s in sizes[k]])
    detail = order if trial else [(k,2) for k in keys]
    page("Xác định lấn chiếm trên sáu video",
         "Cả 13 video đều do AI tạo. Sáu clip có Ground Truth v1.1 gồm 43 biển lấn chiếm và 2 biển bình thường. Mỗi nhãn ghép tối đa một vết bám. Một vết từng được xác nhận nhưng không ghép được cũng tính là FP.",
         "26.6.26 · official.csv, gt.csv, events.csv và writes.csv",
         "F1 = 2TP / (2TP + FP + FN) tính trên tổng sáu clip. Chỉ hai nhãn âm nên chưa thể suy rộng tỉ lệ báo giả. Các lượt phát lại cùng video ở hai nhịp không làm tăng cỡ mẫu.")
    tab("Phân loại theo vết bám trên GT v1.1","Lượt|Hz|TP|FP|FN|TN|P (%)|R (%)|F1 (%)",
        [[k,h,*[gt[k,h][t] for t in ("tp","fp","fn","tn")],*[pct(gt[k,h][t]) for t in ("precision","recall","f1")]]
         for k,h in detail],[20,7,8,8,8,8,13,13,15])
    tab("Cảnh báo phát ra và hồ sơ lưu được","Lượt|Hz|Phát|Đúng|Thừa|Thiếu|Đã lưu|Ảnh đạt",
        [[k,h,*[gt[k,h][t] for t in ("alerts","hits","event_fp","event_fn")],
          *[sum(int(w[t]) for w in group(writes,k,h) if w["role"]=="gt") for t in ("saved","jpeg_verified")]]
         for k,h in detail],[19,7,10,12,12,12,14,14])
    plot("paired","Số biển được xác nhận và số biển bỏ sót trong 43 nhãn dương",
         names=[f"{h} Hz" if trial else k for k,h in detail],series=["Đúng (TP)","Bỏ sót (FN)"],
         values=[[int(gt[i][t]) for i in detail] for t in ("tp","fn")],limit=43)
    names = list(ev.GT["video_sources"])
    counts = per_file[focus,2]
    ref = group(official,focus,2)
    small = group(items,focus,2)
    check(sum(r["group"]=="VIOLATION" and r["small"]=="True" for r in small)==9,"Sai số biển nhỏ GT")
    page("Phân tích lỗi theo từng video",
         f"Phân tích chi tiết {focus} tại 2 Hz, tương ứng một khung mỗi 12 khung nguồn ở 24 FPS. "
         + ("Bản thử dùng mô hình hiện có." if trial else "Đây là lượt minh họa. Khi đồng hạng, chọn theo mã để trình bày."),
         "26.6.26 · official.csv, items.csv và events.csv tại 2 Hz",
         "Cột nhỏ ghi số TP trên tổng biển dương nhỏ ở từng clip. Lỗi không ghép được chỉ cho biết không có cặp tương ứng theo bộ chấm. Cần mở ảnh gốc để quyết định vật thể thực tế.")
    def small_ratio(n):
        rows = [v for v in small if v["group"]=="VIOLATION" and v["scene"]==n and v["small"]=="True"]
        return f"{sum(v['verdict']=='TP' for v in rows)}/{len(rows)}" if rows else "—"
    tab(f"Kết quả từng clip của {focus} ở 2 Hz","Mã video|TP|FP|FN|TN|F1 (%)|Nhỏ",
        [[n,*[counts[n][t] for t in ("tp","fp","fn","tn")],pct(ratio(2*counts[n]["tp"],2*counts[n]["tp"]+counts[n]["fp"]+counts[n]["fn"])),small_ratio(n)]
         for n in names],[30,10,10,10,10,17,13])
    def error_kind(r):
        if r["eval_result"]=="FN":
            return "Chưa xác nhận" if r["matched_track_id"] else "Không ghép được vết"
        return "Dư vết xác nhận" if r["row_type"]=="unmatched_alert" else "Xác nhận nhãn âm"
    errs=[r for r in ref if r["eval_result"] in ("FN","FP")]
    categories=[("FN","Không ghép được vết"),("FN","Chưa xác nhận"),("FP","Xác nhận nhãn âm"),("FP","Dư vết xác nhận")]
    def ids(kind):
        subset=[r["object_id"] if r["row_type"]=="ground_truth" else f"{r['video_id']} · ID {r['matched_track_id']}"
                for r in errs if error_kind(r)==kind]
        return [len(subset),", ".join(subset[:3])+(" …" if len(subset)>3 else "") or "—"]
    tab("Phân loại sai số theo phép ghép","Loại|Trường hợp|Số lỗi|Ví dụ đối tượng hoặc vết",
        [[code,label,*ids(label)] for code,label in categories],[10,29,11,50])
    plot("paired","Phân bố báo sai và bỏ sót theo thứ tự video ở bảng trên",
         names=[f"V{i+1}" for i in range(len(names))],series=["Báo sai (FP)","Bỏ sót (FN)"],
         values=[[counts[n][t] for n in names] for t in ("fp","fn")],limit=None)
    page("Ảnh hưởng của nhịp suy luận",
         "Ở 2 Hz hệ thống lấy một khung mỗi 0,5 giây. Ở 8 Hz khoảng cách là 0,125 giây. Đây là nhịp lấy mẫu theo thời gian video. Mỗi cảnh được xử lý độc lập.",
         "26.6.26 · gt.csv và regression.csv, cùng mô hình và đa giác ROI",
         "Sáu video có nhãn dùng để tính F1. Bảy cảnh hồi quy có 16 mốc trong ROI, 7 ngoài ROI, 1 biển di chuyển và 5 mốc chờ xem xét. Các cảnh hồi quy chỉ kiểm tra hành vi, không cộng vào F1.")
    tab("F1 và số TP trên 9 biển dương nhỏ của sáu video","Lượt|F1 2 Hz (%)|F1 8 Hz (%)|Nhỏ 2 Hz|Nhỏ 8 Hz",
        [[k,*[pct(gt[k,h]["f1"]) for h in (2,8)],*[gt[k,h]["small_tp"]+"/9" for h in (2,8)]] for k in keys],
        [21,21,21,18,19])
    tab("Cảnh báo trên bảy cảnh hồi quy ở hai nhịp","Lượt|Đạt 2 Hz|Đạt 8 Hz|Nhỏ 2 Hz|Nhỏ 8 Hz|Trùng 2 Hz",
        [[k,*[reg[k,h]["hits"]+"/16" for h in (2,8)],*[reg[k,h]["small_hits"]+"/3" for h in (2,8)],reg[k,2]["duplicates"]] for k in keys],
        [19,15,15,16,16,19])
    if trial:
        r=table(video/"small_s01.csv")
        plot("curve","Điểm tin cậy trung bình của biển 01.7 trong cảnh S01",samples=r)
        pages[-1]["notes"]+=" Với mốc 01.7 ở 2 Hz, điểm trung bình từ giây 3 trở đi luôn dưới mức xác nhận 0,40."
    else:
        plot("paired","Số mốc trong ROI phát cảnh báo trên bảy cảnh hồi quy",
             names=keys,series=["2 Hz","8 Hz"],values=[[int(reg[k,h]["hits"]) for k in keys] for h in (2,8)],limit=16)
    page("Che khuất và ghi hồ sơ",
         f"Cảnh S03 có xe tải che biển 03.1. Hộp thô nằm trong vùng xe đã đánh dấu là dấu hiệu cần kiểm tra. Hệ thống chỉ phát cảnh báo khi thỏa điều kiện xác minh.",
         "26.6.26 · truck.csv, timeline.csv, writes.csv và monitor.json",
         "ID chỉ có ý nghĩa trong một lượt. Khoảng cách giữa hai lần thấy biển có thể gồm bước giữ dự đoán và bước mất hộp. Mỗi lượt dùng SQLite riêng. Ba ảnh cho mỗi hồ sơ được đối chiếu SHA-256 và mở lại.")
    tab("Vùng xe tải và khả năng bám lại biển 03.1","Lượt|Hz|Hộp thô|Báo xe|ID trước|ID sau|Cách (s)",
        [[k,h,*[tr[k,h][v] or "—" for v in ("raw_truck_boxes","truck_alerts","id_pre","id_back")],
          fmt(tr[k,h]["between_live_s"])] for k,h in detail],[19,7,15,14,15,14,16])
    def io(k,h):
        records=group(writes,k,h)
        return [k,h,*[sum(int(r[v]) for r in records) for v in ("emitted","saved","dedup","jpeg_verified")],
                fmt(sum(int(r["frames"]) for r in records)/sum(float(r["wall_sec"]) for r in records))]
    tab("Ghi hồ sơ trên cả 13 clip trong chế độ monitor","Lượt|Hz|Phát|Đã lưu|Lọc trùng|Ảnh đạt|FPS tệp",
        [io(k,h) for k,h in detail],[19,7,12,14,17,15,16])
    plot("timeline",f"Trạng thái biển 03.1 của {focus} trong cảnh S03",
         samples=[r for r in table(video/"timeline.csv") if r["model"]==focus])
    pages[-1]["notes"]+=" FPS tệp gồm khởi động, đọc tệp và ghi hồ sơ. Chưa đo camera trực tiếp."
    if not trial:
        sensitivity=table(selected/"sensitivity.csv")
        status={"DEVELOPMENT":"Đo tiếp","S03_ALERT":"Báo vùng xe","CONTROL":"Đối chứng","NO_SAVED_HIT":"Chưa lưu đúng"}
        page("Lựa chọn ứng viên đo trên thiết bị",
             "Thứ tự ưu tiên là F1 video ở 2 Hz, Recall biển nhỏ và AP50–95 trên valid tại cỡ cơ sở. Chỉ xét ứng viên có hồ sơ đúng và không phát cảnh báo trong vùng xe S03 ở cả hai nhịp.",
             "26.6.27 · sensitivity.csv, priority.csv và decision.json",
             "F1 khi bỏ từng clip là phép kiểm tra độ nhạy theo cảnh. Kết quả không chứng minh ưu thế thống kê. "
             +("Ưu tiên đo tiếp "+", ".join(choice["shortlist"])+"." if choice["shortlist"] else "Không có ứng viên đạt điều kiện.")
             +" Chưa mở test trong bước này và chưa xác nhận triển khai trên Pi 4.")
        tab("F1 (%) khi bỏ từng video theo thứ tự ở Bảng 4.7","Lượt|Đủ 6|Bỏ V1|Bỏ V2|Bỏ V3|Bỏ V4|Bỏ V5|Bỏ V6",
            [[r["model"],pct(r["f1_all"]),*[pct(r[n]) for n in names]] for r in sensitivity],[18,12,12,12,12,12,11,11])
        tab("Nhóm ưu tiên trên tập phát triển","Lượt|Nhóm|F1 (%)|Nhỏ (%)|AP (%)|Lưu đúng|Vai trò",
            [[r["model"],r["tier"] or "—",pct(r["video_f1"]),pct(r["small_recall"]),pct(r["ap"]),
              r["saved_gt_hits"]+"/43",status[r["status"]]] for r in priority],[18,10,12,14,12,13,21])
        plot("paired","F1 trên sáu video theo hai nhịp lấy mẫu (%)",
             names=keys,series=["2 Hz","8 Hz"],values=[[float(gt[k,h]["f1"])*100 for k in keys] for h in (2,8)],limit=100)
    if trial:
        a,b = [float(speed[focus,s]["total_p95_ms"]) for s in (640,960)]
        readings = [
            f"Khi tăng cạnh đầu vào từ 640 lên 960 px, P95 tăng từ {fmt(a)} lên {fmt(b)} ms, gấp {fmt(b/a)} lần. Đây là chi phí của hai cỡ ảnh riêng biệt. Khi xử lý video, hệ thống chỉ chuyển lên 960 px ở một số khung cần xác minh.",
            "Cả hai nhịp đều phát 41 cảnh báo, trong đó 40 cảnh báo khớp biển dương. Hệ thống lưu cả cảnh báo chưa ghép được, vì vậy số hồ sơ trong cơ sở dữ liệu không thể dùng thay cho số trường hợp đúng.",
            "Hai trong ba biển bỏ sót nằm ở video_test3. Cả ba biển đều có vết bám nhưng chưa đạt trạng thái xác nhận. Track 11 ở videotest6 là cảnh báo ngoài các cặp ghép, tách biệt với tình huống xe tải ở S03.",
            "F1 trên sáu video giữ nguyên, nhưng mốc đỏ phía xa 01.7 chỉ phát cảnh báo ở 8 Hz. Tại 2 Hz, hệ thống bám được biển trong 20/20 lần suy luận. Từ giây thứ 3, trung bình tích lũy cao nhất khoảng 0,3945.",
            "Ở 8 Hz, ID 3 xuất hiện lại sau 2,25 giây. Giữa hai quan sát, hệ thống giữ dự đoán trong 8 bước và mất hộp trong 9 bước. Sáu hộp thô ở vùng xe không tạo cảnh báo. Phép thử này chỉ bao phủ một xe tải trong một cảnh."
        ]
        for p, finding in zip(pages,readings):
            p["finding"]=finding
    for i,p in enumerate(pages,1):
        for j,t in enumerate(p["tables"],1):
            t["number"]=2*(i-1)+j
        p["figure"]["number"]=i
    return dict(trial=trial,focus=focus,models=hashes,pages=pages,
                label="CHẠY THỬ   /   MÔ HÌNH CŨ" if trial else "v15_1_final   /   TẬP PHÁT TRIỂN")


def node_env():
    env=os.environ.copy()
    cache=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/node"
    if (cache/"node_modules/docx").exists():
        env["NODE_PATH"]=str(cache/"node_modules")
    node=cache/"bin/node.exe"
    return str(node) if node.exists() else shutil.which("node") or "node",env


def build(out,trial,audit=None,cpu=None,video=None):
    check(not out.exists(),"Thư mục đầu ra đã có")
    check((trial and not any((audit,cpu,video))) or (not trial and all((audit,cpu,video))),
          "Dùng --trial riêng hoặc đủ --audit --cpu --video")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        work=Path(temp)
        release=work/"report"
        release.mkdir()
        if trial:
            cpu,video=CPU,VIDEO
            selected=None
        else:
            selected=release/"selection"
            select27.report(audit,cpu,video,selected)
        data=build_data(cpu,video,audit,selected)
        data["source_sha256"]={"cpu":sha(cpu/"complete.json"),"video":sha(video/"checksums.json"),
                               "protocol":sha(REPORTS/"muc_26_6_27/SHA256SUMS")}
        if audit:
            data["source_sha256"]["audit"]=sha(audit)
        data.setdefault("stem","Chuong_4_TRIAL" if trial else "Chuong_4_v15_1_final")
        for p in data["pages"]:
            draw(p["figure"],release,trial)
        (release/"tables.json").write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),"utf8")
        node,env=node_env()
        subprocess.run([node,str(HERE/"word28.cjs"),str(release.absolute())],check=True,env=env)
        from verify28 import verify
        verify(release)
        # A directory moved out of a private Windows temp folder keeps its private ACL.
        shutil.copytree(release,out,copy_function=shutil.copyfile)
    print(out/(data["stem"]+".docx"))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--trial",action="store_true")
    for name in ("audit","cpu","video","out"):
        cli.add_argument("--"+name,type=Path,required=name=="out")
    build(**vars(cli.parse_args()))
