"""Render the seven figures from the archived runs, without rerunning inference."""
import csv
import hashlib
import json
import os
from pathlib import Path
from statistics import median
from zipfile import ZipFile, ZIP_DEFLATED

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TEMP = ROOT / "artifacts/runs/figures_22_6_1"
TEMP.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(TEMP / "mpl"))
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from matplotlib import font_manager

mpl.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "path", "svg.hashsalt": "datn22_6_1",
                     "font.family": "Segoe UI" if any(f.name == "Segoe UI" for f in
                       font_manager.fontManager.ttflist) else "DejaVu Sans"})
DATA = HERE
E = ROOT / "artifacts/evaluation"
GT = ROOT / "configs/ground_truth/v1.1/labels.json"
SCALE = E / "gt_v1_1/scale/summary.csv"
RUN = E / "gt_v1_diagnostics"
SOURCES = {}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(p):
    name = p.relative_to(ROOT).as_posix()
    if name not in SOURCES:
        with p.open("rb") as file:
            SOURCES[name] = hashlib.file_digest(file, "sha256").hexdigest()
    return SOURCES[name]


def read(p):
    sha(p)
    return json.loads(p.read_text("utf-8-sig"))


def rows(p):
    sha(p)
    with p.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def num(x):
    return float(x.replace(",", "."))


def vn(v, digits=2):
    return f"{v:.{digits}f}".replace(".", ",")


def verify_data():
    ts = {t["n"]: t["data"] for t in read(DATA / "tables.json")}
    sweep = read(DATA / "sweep.json")
    require(sweep["protocol"] == "object_alert_v3", "Wrong protocol")
    profiles = sweep["profiles"]
    gt = read(GT)
    models = read(ROOT/"artifacts/experiments/model_comparison/results/all_models_test_direct.json")["imgsz_960"]
    for row, key in zip(ts[1], ("yolov8n_retrain_960","yolo11n_960","yolo12n_960","yolo26n_960"), strict=True):
        m = models[key]
        require(row[0].startswith(m["model_name"].split()[0]) and m["images"] == 267 and m["instances"] == 718
                and row[1:] == [vn(m[k]*100) for k in ("precision","recall","f1","map50","map50_95")], key)
    audit = read(E/"retrain_22_4_5/summary.json")
    small = audit["datasets"]["v13_7"]["splits"]["valid"]["runtime_onnx"]
    for row, keys in zip(ts[2], [["small_w16"],["small_other"],list(small)], strict=True):
        n = sum(sum(small[k].values()) for k in keys)
        a, b = [sum(small[k]["640+960"]+small[k][sz] for k in keys) for sz in ("640","960")]
        require(row[1:] == [str(n),str(a),vn(100*a/n),str(b),vn(100*b/n),
                            str(sum(small[k]["miss"] for k in keys))], row[0])
    require(sum(x["960"] for x in small.values())==31 and sum(x["640"] for x in small.values())==9, "small changes")
    def scores(group):
        tp, fp, fn, tn = [sum(r["eval_result"] == k for r in group) for k in ("TP","FP","FN","TN")]
        return [str(x) for x in (tp,fp,fn,tn)] + [vn(100*tp/(tp+fp)),vn(100*tp/(tp+fn)),vn(200*tp/(2*tp+fp+fn))]
    for row in ts[5]:
        pct = int(row[0][:-1])
        p = profiles["base" if pct == 30 else f"o{pct}"]
        require(row[1:] == scores(p["rows"]) and p["seconds"] == 3 and p["overlap_pct"]==pct, row[0])
    for row in ts[6]:
        sec = num(row[0])
        p = profiles["base" if sec == 3 else f"t{sec:g}"]
        sc = scores(p["rows"])
        times = [r["first_alert_s"] for r in p["rows"] if r["eval_result"]=="TP"]
        require(len(times) == 40 and p["overlap_pct"] == 30 and p["seconds"] == sec and
                row[1:] == sc[:4]+[sc[-1],vn(median(times),3),vn(max(times),3)], row[0])
    base = profiles["base"]["rows"]
    for row, (vid, meta) in zip(ts[9][:-1],gt["video_sources"].items(),strict=True):
        subset = [r for r in base if r["video_id"] == vid]
        require(row[0]==Path(meta["path"]).name and row[2:]==scores(subset)
                and int(row[1])==sum(r["gt_label"]=="VIOLATION" for r in subset), vid)
    require(ts[9][-1][2:]==scores(base), "Pooled scores")
    cost = rows(SCALE)
    for row, r in zip(ts[13],cost,strict=True):
        cpu,wall = [median([float(r[f"{x}_1"]),float(r[f"{x}_2"])]) for x in ("cpu","wall")]
        require(int(r["steps640"])+int(r["steps960"])==480 and row[1:]==[r["steps960"],
            "/".join(r[k] for k in ("TP","FP","FN")),vn(100*float(r["F1"])),
            vn(float(r["cpu_median"])),vn(float(r["wall_median"])),
            vn(float(r["inference_per_wall_sec"]))] and abs(cpu-float(r["cpu_median"]))<.001
            and abs(wall-float(r["wall_median"]))<.001, r["profile"])
    require([r["profile"] for r in cost] == ["default","fixed640","adaptive4","fixed960"], "Profiles")
    require(len(base)==46 and gt["metadata"]["version"]=="1.1", "GT v1.1")
    return ts, gt, base


def cases(ts, gt, base):
    labels = {r["object_id"]:r for r in gt["ground_truth_items"]}
    trace = rows(RUN/"trace.csv")
    track11 = next(r for r in rows(E/"contact_22_4_4/t11.csv") if r["frame"]=="73")
    details = read(RUN/"summary.json")["cases"]
    result = []
    for tab, frame, reason, lines in zip(ts[14], [202,145,49,73],
            ["Ít lượt hợp lệ", "Mất dấu", "Chưa đủ thời gian", "Cảnh báo thừa"],
            [("7/25 lượt hợp lệ","Cần ít nhất 19/25"),("Tích lũy 2,625 s","Sau đó mất dấu"),
             ("Tối đa 0,875 s","Cần đủ 3 giây"),
             ("Không ghép nhãn","Chưa rõ chân đế")],strict=True):
        key = tab[0] if tab[1]=="FN" else "UNMATCHED_videotest6_T11"
        scored = next(r for r in base if r["object_id"]==key)
        vid = scored["video_id"]
        meta = gt["video_sources"][vid]
        src = ROOT / meta["path"]
        require(sha(src)==meta["sha256"] and meta["fps"]==24, vid)
        seq = sorted([r for r in trace if r["object_id"]==key],key=lambda r:int(r["frame"]))
        require([int(r["frame"]) for r in seq]==list(range(1,241,3)),key)
        require([scored["eval_result"],str(sum(bool(r["pre_conf"]) for r in seq)),
                 str(sum(r["kind"]=="seen" for r in seq))]==tab[1:4],key)
        r = next(x for x in seq if int(x["frame"])==frame)
        if key in labels:
            box = labels[key]["approx_box_xyxy"]
            require(r["alert"]=="False" and labels[key]["video_id"]==vid,key)
        else:
            box = json.loads(track11["box"])
            require(float(track11["overlap_pct"]) == 74.8, key)
            require(r["alert"]=="True" and json.loads(r["box"])==box and scored["matched_track_id"]==11,key)
        require(box == details[key]["ref_box"] and int(r["track"]) == scored["matched_track_id"],key)
        require({202:r["gate"]=="density" and r["valid"]=="7" and r["span"]=="25",
                 145:r["kind"]=="coast" and float(r["seconds"])==2.625,
                 49:details[key]["max_s"]==.875 and float(r["seconds"])==.875,
                 73:r["status"]=="CONFIRMED"}[frame], key)
        cap = cv2.VideoCapture(str(src))
        try:
            for _ in range(frame):
                ok, bgr = cap.read()
                require(ok, src.name)
        finally:
            cap.release()
        require(bgr.shape[:2] == (720,1280), src.name)
        result.append(dict(label=tab[0] if key in labels else "T11", frame=frame, box=box, seq=seq,
            vid=list(gt["video_sources"]).index(vid)+1, text=lines, reason=reason, tab=tab,
            source=src.name, rgb=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
    return result


INK, MUTED, RULE = "#132e42", "#415c6d", "#ccd9e0"
TEAL, NAVY, ORANGE = "#006f68", "#336392", "#b34219"
LIGHT, PALE, WHITE = "#e3f3ee", "#f1f5f8", "#ffffff"
W,H = 1600,900
NAMES = ["01_mo_hinh","02_bien_nho","03_nguong_ROI","04_thoi_gian","05_sau_video",
         "06_ba_FN_mot_FP","07_chi_phi_CPU"]


def text(x,y,s,sz=26,c=INK,bold=False,align="left",**kwargs):
    return ax.text(x,y,str(s),color=c,fontsize=sz*.576,fontweight="bold" if bold else "normal",
                   ha=align,va="center",zorder=8,**kwargs)


def rect(x,y,w,h,fill,edge="none",lw=0,z=1):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fill,edgecolor=edge,linewidth=lw,zorder=z))


def line(x,y,x2,y2,c=RULE,lw=1,z=2,ls="-"):
    ax.plot([x,x2],[y,y2],lw=lw,color=c,zorder=z,ls=ls,solid_capstyle="butt")


def dot(x,y,c=TEAL,m="o",r=13):
    ax.plot(x,y,m,color=c,markeredgecolor=WHITE,markeredgewidth=1.1,ms=r,zorder=5,clip_on=False)


def new(title,sub):
    global fig,ax
    fig = plt.figure(figsize=(12.8,7.2),dpi=100,facecolor=WHITE)
    ax = fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
    ax.set_axis_off()
    text(60,61,title,46,INK,True)
    text(62,124,sub,27,MUTED)


def footer(note,src):
    line(60,766,1540,766)
    text(60,805,note,27,INK,True)
    text(60,855,src,22,MUTED)
    text(1540,855,"GT v1.1" if "22.6.1" in src and "Bảng 1," not in src and "Bảng 2," not in src else "DATN20224083",21,MUTED,True,"right")


def save(name,pdf=None):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    extents = [(t,t.get_window_extent(renderer)) for t in ax.texts]
    for i,(t,b) in enumerate(extents):
        require(b.x0>0 and b.y0>0 and b.x1<fig.bbox.width and b.y1<fig.bbox.height, t.get_text())
        for u,a in extents[:i]:
            require(not a.overlaps(b), f"{name} overlapping labels {t.get_text()} and {u.get_text()}")
    dest = HERE / ("chi_tiet" if pdf is None else "png")
    dest.mkdir(exist_ok=True)
    fig.savefig(dest/f"{name}.png",dpi=250)
    fig.savefig(TEMP/f"{name}.png",dpi=75)
    if pdf is not None:
        (HERE/"svg").mkdir(exist_ok=True)
        fig.savefig(HERE/"svg"/f"{name}.svg",dpi=200,metadata={"Date":None})
        pdf.savefig(fig,dpi=200)
    plt.close(fig)
    print(name,flush=True)



def models(ts):
    new("YOLO26n dẫn đầu về Recall và mAP50–95",
        "Bốn mô hình PyTorch ở 960 px trên cùng 267 ảnh kiểm thử v13_clean, gồm 718 hộp nhãn.")
    data=ts[1]
    text(60,212,"Mô hình",27,INK,True)
    rect(48,578,1504,86,LIGHT)
    for i,name in enumerate(["YOLOv8n¹","YOLO11n","YOLO12n","YOLO26n"]):
        text(60,314+i*102,name,29,TEAL if i==3 else INK,True)
    for j, (lab,lo,hi) in enumerate([("Precision",84,89),("Recall",79,85),("F1",83,86),
                                     ("mAP50",85,90),("mAP50–95",59,65)]):
        x=284+257*j
        vals = [num(r[j+1]) for r in data]
        text(x+111,212,lab+" (%)",26,INK,True,"center")
        for t in [0,1]:
            line(x+t*140,270,x+t*140,654)
            text(x+t*140,694,str([lo,hi][t]),22,MUTED,False,"center")
        for i,v in enumerate(vals):
            y=314+102*i
            line(x,y,x+140,y,RULE,1.2)
            best = v==max(vals)
            dot(x+(v-lo)/(hi-lo)*140,y,TEAL if best else NAVY,"D" if best else "o",11)
            text(x+227,y,vn(v),26,TEAL if best else INK,best,"right")
    footer("Hình thoi đánh dấu giá trị cao nhất từng cột. Mỗi chỉ số có thang đo riêng.",
           "Bảng 1, mục 22.6.1. ¹ YOLOv8n đã được huấn luyện lại trên dữ liệu của dự án.")


def small(ts):
    new("Tăng lên 960 px giúp phát hiện thêm biển nhỏ",
        "Recall trước ByteTrack trên v13_7/valid. Mỗi biển nhỏ có diện tích dưới 1.024 px² khi quy về cạnh dài 640 px.")
    for x,c,l in [(342,NAVY,"640 px"),(585,TEAL,"960 px")]:
        rect(x,184,28,23,c)
        text(x+44,195,l,26,c,True)
    left,span=344,863
    for t in range(0,101,20):
        x=left+span*t/100
        line(x,259,x,704)
        text(x,736,f"{t}%",23,MUTED,False,"center")
    text(1530,195,"Chênh lệch",24,INK,True,"right")
    text(1530,229,"(điểm %)",22,MUTED,False,"right")
    for i,r in enumerate(ts[2]):
        y=320+155*i
        text(60,y-14,r[0],29,INK,True)
        text(60,y+25,r[1]+" hộp",25,MUTED)
        for j,c in enumerate([NAVY,TEAL]):
            yy=y-29+58*j
            v=num(r[3+2*j])
            w=span*v/100
            rect(left,yy-23,w,46,c,z=3)
            text(left+w-15,yy,r[2+2*j]+" / "+r[1],24,WHITE,True,"right")
            text(left+w+16,yy,vn(v)+"%",26,c,True)
        diff=100*(int(r[4])-int(r[2]))/int(r[1])
        text(1530,y,"+"+vn(diff),32,TEAL,True,"right")
        if i<2: line(60,y+78,1540,y+78)
    footer("Ở 960 px, mô hình tìm thêm 31 hộp nhưng mất 9 hộp đã thấy ở 640 px. Tổng tăng 22 hộp.",
           "Bảng 2, mục 22.6.1. Ghép một–một với IoU ≥ 0,50 và điểm ≥ 0,22. Chênh lệch tính từ số đếm gốc.")


def spatial(ts):
    new("Ngưỡng giao 20% và 30% cho cùng F1",
        "Sáu video AI, giữ thời gian xác nhận 3 giây. Tỷ lệ giao bằng diện tích hộp nằm trong ROI chia cho diện tích hộp.")
    X=lambda v:233+(v-10)*19.1
    Y=lambda v:524-(v-88)*35
    rect(X(30)-65,162,130,578,LIGHT)
    text(60,187,"F1 (%)",25,INK,True)
    text(X(30),183,"Đang dùng",21,TEAL,True,"center")
    for t in (88,90,92,94,96):
        y=Y(t)
        line(178,y,1534,y)
        text(147,y,str(t),23,MUTED,False,"right")
    text(60,584,"Ngưỡng",24,INK,True)
    text(60,649,"FP",26,ORANGE,True)
    text(60,708,"FN",26,NAVY,True)
    line(60,617,1540,617)
    pts=[]
    for r in ts[5]:
        x=X(int(r[0][:-1]))
        y=Y(num(r[-1]))
        if pts:line(*pts[-1],x,y,TEAL,2.6)
        pts.append((x,y))
        dot(x,y,TEAL,"D" if r[0]=="30%" else "o")
        text(x,y-35,r[-1],25,TEAL,True,"center",bbox=dict(facecolor=LIGHT if r[0]=="30%" else WHITE,edgecolor="none",pad=.4))
        text(x,584,r[0],24,INK,True,"center")
        text(x,649,r[2],26,ORANGE,True,"center")
        text(x,708,r[3],26,NAVY,True,"center")
    footer("Tăng từ 30% lên 75% loại được một báo thừa (FP) nhưng bỏ sót thêm năm biển (FN).",
           "Bảng 5, mục 22.6.1. Chỉ đo tại các điểm đánh dấu. Trục F1 hiển thị khoảng 88–96%.")


def time_chart(ts):
    new("Thời điểm báo đầu tiên theo ngưỡng xác nhận",
        "40 biển báo đúng trên sáu video AI, cùng xuất hiện từ đầu clip. Mức giao ROI giữ ở 30%.")
    x=lambda v:220+(v-1)*307
    y=lambda v:652-(v-1.5)*96
    for X,c,l,m in [(208,TEAL,"Trung vị","o"),(524,NAVY,"Muộn nhất","D")]:
        dot(X,196,c,m)
        text(X+26,196,l,26,c,True)
    text(1530,196,"Đơn vị giây",24,MUTED,False,"right")
    rect(x(3)-65,230,130,478,LIGHT)
    for t in range(2,6):
        yy=y(t)
        text(122,yy,t,23,MUTED,False,"right")
        line(148,yy,1534,yy)
    for r in ts[6]:
        xx=x(num(r[0]))
        text(xx,684,r[0],25,TEAL if num(r[0])==3 else INK,True,"center")
        a,b=y(num(r[6])),y(num(r[7]))
        line(xx,a,xx,b,"#87a9b5",3)
        for yy,off,c,val,m in [(a,32,TEAL,r[6],"o"),(b,-31,NAVY,r[7],"D")]:
            dot(xx,yy,c,m,12)
            text(xx,yy+off,val,24,c,True,"center",bbox=dict(facecolor=LIGHT if num(r[0])==3 else WHITE,edgecolor="none",pad=.4))
    text(830,735,"Ngưỡng xác nhận (giây)",24,INK,True,"center")
    footer("Đặt ngưỡng 1 giây vẫn phải chờ biển đứng yên đủ 2 giây. F1 ở cả bảy mức đều là 95,24%.",
           "Bảng 6, mục 22.6.1. Thời điểm tính từ khung đầu video, không bao gồm độ trễ máy tính hoặc mạng.")


def scores(ts):
    new("Kết quả cảnh báo trên sáu video có nhãn",
        "43 biển cần báo và 2 biển bình thường. Cột số đếm ghi lần lượt số báo đúng, báo thừa và bỏ sót.")
    text(60,208,"Cảnh",27,INK,True)
    text(326,208,"TP / FP / FN",25,INK,True,"center")
    rect(48,651,1504,80,LIGHT)
    for j,lab in enumerate(["Precision (%)","Recall (%)","F1 (%)"]):
        x=465+364*j
        text(x,208,lab,26,INK,True)
    for i,r in enumerate(ts[9]):
        y=271+70*i
        text(60,y,f"Video {i+1}" if i<6 else "Gộp",27,INK,True)
        text(326,y," / ".join(r[2:5]),25,INK,i==6,"center")
        for j,c in enumerate((NAVY,"#8159a3",TEAL)):
            x=465+364*j
            v=num(r[j+6])
            rect(x,y-12,210,24,"#dce5ea")
            rect(x,y-12,210*v/100,24,c,z=3)
            text(x+312,y,vn(v),26,c,True,"right")
    footer("Video 3 bỏ sót 2 trong 8 biển cần báo. Video 6 có cảnh báo thừa duy nhất.",
           "Bảng 9, mục 22.6.1. Thang đo 0–100%. Dòng gộp tính từ tổng số đếm theo Ground Truth v1.1.")


def cost(ts):
    new("Chi phí CPU và F1 theo lịch suy luận",
        "Sáu video AI xử lý tuần tự trên Windows, 480 lượt suy luận. Giây CPU cộng thời gian xử lý trên các luồng.")
    left,span=410,680
    limit = 50 * (int(max(num(r[4]) for r in ts[13]) / 50) + 1)
    for t in range(0,limit+1,50):
        x=left+span*t/limit
        line(x,261,x,674)
        text(x,706,t,22,MUTED,False,"center")
    for x,lab,align in [(60,"Cấu hình","left"),(410,"Thời gian CPU (giây)","left"),
                        (1286,"Thời gian chạy (s)","right"),(1528,"F1 (%)","right")]:
        text(x,206,lab,25,INK,True,align)
    for i,r in enumerate(ts[13]):
        y=308+105*i
        c=TEAL if i==0 else ORANGE if i==3 else NAVY
        text(60,y-12,r[0],27,INK,True)
        text(60,y+24,r[1]+" lượt ở 960 px",22,MUTED)
        w=span*num(r[4])/limit
        rect(left,y-26,w,52,c,z=3)
        text(left+w-15,y,r[4],27,WHITE,True,"right")
        text(1286,y,r[5],27,INK,False,"right")
        text(1528,y,r[3],29,c,True,"right")
    values=rows(SCALE)
    diff=vn(100*(float(values[-1]["cpu_median"])/float(values[0]["cpu_median"])-1))
    loss=vn(100*(float(values[0]["F1"])-float(values[-1]["F1"])))
    footer(f"960 px cố định tốn thêm {diff}% thời gian CPU và F1 giảm {loss} điểm phần trăm so với mặc định.",
           "Bảng 13, mục 22.6.1. Trung vị hai lần chạy, không khóa nhịp phát, không lưu ảnh. Chưa đo trên Pi 4.")


def picture(case,x,y,width,height,view=None):
    # Matplotlib viewport over the decoded frame. Boxes are separate vector overlays.
    x1,y1,x2,y2=case["box"]
    if view is None:
        x0,y0,w,h=0,0,1280,720
    else:
        w=view
        h=w*height/width
        x0=max(0,min(1280-w,(x1+x2-w)/2))
        y0=max(0,min(720-h,(y1+y2-h)/2))
    a=fig.add_axes([x/W,1-(y+height)/H,width/W,height/H])
    a.set_axis_off()
    a.imshow(case["rgb"],extent=(0,1280,720,0),interpolation="nearest",aspect="auto")
    a.set_xlim(x0,x0+w)
    a.set_ylim(y0+h,y0)
    for color,lw in [(INK,3.4),("#ffdc47" if case["tab"][1]=="FN" else "#ff7148",1.8)]:
        a.add_patch(Rectangle((x1,y1),x2-x1,y2-y1,fill=False,edgecolor=color,lw=lw))


def overview(items):
    new("Ba biển bị bỏ sót và một cảnh báo thừa",
        "Khung vàng là nhãn tham chiếu của biển bị bỏ sót (FN). Khung cam là hộp dự đoán T11 khi phát cảnh báo thừa (FP).")
    for i,r in enumerate(items):
        x=60+376*i
        color=ORANGE if i==3 else TEAL
        text(x,201,r["label"],28,color,True)
        text(x,245,f'Video {r["vid"]}, khung {r["frame"]}',23,MUTED)
        picture(r,x,284,350,246,175)
        text(x,574,r["reason"],26,INK,True)
        text(x,622,r["text"][0],24,INK)
        text(x,662,r["text"][1],24,INK)
        text(x,718,f'Thấy thật {r["tab"][3]}/80 lượt',22,color,True)
    footer("Hộp T11 giao 74,8% với ROI ở khung 73. Chưa thấy rõ chân đế để xác định loại biển.",
           "Bảng 14, mục 22.6.1. Trích đoạn video AI, không gian ảnh gốc 1.280 × 720 px. Khung hình đánh số từ 1.")


def detail(r):
    fn=r["tab"][1]=="FN"
    new(r["label"]+"    "+r["reason"],
        f'{r["source"]}    /    Khung {r["frame"]} trên 240    /    '+("Hộp nhãn đã duyệt" if fn else "Hộp dự đoán ngoài nhãn"))
    picture(r,60,184,864,486)
    picture(r,958,184,582,486,176)
    for i,item in enumerate(r["seq"]):
        clr={"seen":TEAL,"coast":"#8196a3","missing":"#e0e8ed"}[item["kind"]]
        rect(60+18.5*i,694,16,22,clr)
        if int(item["frame"])==r["frame"]:
            xx=60+18.5*i
            rect(xx-1,690,18,30,"none",ORANGE,1.6)
    for x,c,k in [(60,TEAL,"Thấy thật"),(318,"#8196a3","Hộp tạm"),(584,"#e0e8ed","Vắng mặt"),(862,ORANGE,"Khung đang xem")]:
        rect(x,732,20,18,c if c!=ORANGE else "none",c,1.4)
        text(x+35,741,k,22,MUTED)
    text(1540,741,"80 lượt suy luận",22,MUTED,False,"right")
    note = r["tab"][4]
    if r["label"] == "V1_OBJ_6":
        note = "Khung 202 có 7/25 lượt hợp lệ. Khi đủ thời gian, cao nhất đạt 11/25, dưới mức cần thiết 19/25."
    footer(note,f'Bảng 14, mục 22.6.1. Có hộp gần ở {r["tab"][2]}/80 lượt. Số lượt thấy thật theo mã vết là {r["tab"][3]}/80.')


def build():
    ts,gt,base=verify_data()
    items=cases(ts,gt,base)
    report=HERE/"Hinh_thuc_nghiem_22_6_1.pdf"
    with PdfPages(report,metadata={"Title":"Kết quả thực nghiệm trên ảnh và video mô phỏng",
                                    "Author":"DATN20224083","CreationDate":None}) as pdf:
        for name,draw in zip(NAMES,[models,small,spatial,time_chart,scores,overview,cost],strict=True):
            draw(items if draw is overview else ts)
            save(name,pdf)
    for r in items:
        detail(r)
        save(r["label"])
    manifest={"inputs":SOURCES,"frames":[{k:r[k] for k in ("label","source","frame","box")} for r in items],
              "tables":[1,2,5,6,9,14,13],"matplotlib":mpl.__version__,"opencv":cv2.__version__}
    (HERE/"sources.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    with ZipFile(HERE/"Hinh_thuc_nghiem_22_6_1.zip","w",ZIP_DEFLATED) as z:
        paths=[report,HERE/"sources.json",HERE/"README.md"]
        for folder in ("png","svg","chi_tiet"):
            paths.extend(sorted((HERE/folder).glob("*.*")))
        for p in paths:
            z.write(p,p.relative_to(HERE).as_posix())


if __name__ == "__main__":
    build()
