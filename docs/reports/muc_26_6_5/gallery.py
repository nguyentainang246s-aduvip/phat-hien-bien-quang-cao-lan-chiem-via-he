"""Read-only contact sheet. Keep source pixels, place boxes in independent SVG layers."""
from capture import cv2, HERE, WORK, read, LABEL_FILE, check
from summarize import table, measure
import csv, base64
from html import escape
from functools import lru_cache

meta=read(WORK/"inputs.json")
gt={r["object_id"]:r for r in read(LABEL_FILE)["ground_truth_items"]}
rows=list(csv.DictReader((HERE/"objects.csv").open(encoding="utf-8-sig")))
html=['''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>26.6.5 · Đối chiếu video</title><style>
body{margin:0 auto;max-width:1120px;padding:18px;background:#f3f6f7;color:#142f39;font:16px/1.5 Arial,sans-serif}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:16px}
article{background:white;border:1px solid #d5dfe2;border-radius:9px;overflow:hidden}h3,p{margin:10px 14px}
svg{width:100%;display:block;background:#142f39}h2{margin:32px 0 10px}label{display:block;position:sticky;top:0;background:#142f39;color:white;padding:12px;z-index:2}
body:has(input:checked) rect{display:none}small{color:#465c65}h1{line-height:1.15}
</style><body><h1>Đối chiếu các ca khó · 26.6.5</h1>
<p>Ảnh trích từ video mô phỏng. Khung xanh ngọc đánh dấu nhãn hoặc vị trí tham chiếu. Khung vàng đánh dấu đầu ra hệ thống. Mỗi ảnh chỉ hiển thị một phần khung hình gốc.</p>
<label><input type="checkbox"> Ẩn khung để xem chi tiết</label>
<h2>Biển chưa được xác nhận</h2><p>Sắp theo số cấu hình bỏ sót trong 8 lượt. Ảnh minh họa ở giây thứ 3. Kết quả FN được chấm trên cả clip. Ký hiệu T là toàn khung, C là cắt ROI.</p><section>''']
@lru_cache(None)
def frame(name,f):
    cam=cv2.VideoCapture(meta["cases"][name]["video"])
    try:
        for _ in range(f):
            ok,im=cam.read()
            check(ok,name)
        ok,jpg=cv2.imencode(".jpg",im,[cv2.IMWRITE_JPEG_QUALITY,95])
        check(ok and im.shape[:2]==(720,1280),name)
        return base64.b64encode(jpg).decode()
    finally:
        cam.release()
def card(name,f,title,note,box,highlight=None,width=None):
    x,y,a,b=highlight[:4] if highlight and name!='S03' else box
    w=width or max(180,min(1100,int(max(a-x,b-y)*3)))
    h=w*.625
    u=max(0,min(1280-w,(x+a-w)/2))
    v=max(0,min(720-h,(y+b-h)/2))
    html.append(f'<article><svg viewBox="{u} {v} {w} {h}"><image width="1280" height="720" href="data:image/jpeg;base64,{frame(name,f)}"/>')
    for color,target in (("#24ffcf",box),("#ffdb00",highlight)):
        if target:
            x,y,a,b=target[:4]
            html.append(f'<rect x="{x}" y="{y}" width="{a-x}" height="{b-y}" fill="none" stroke="{color}" stroke-width="{w/185}"/>')
    html.append(f'</svg><h3>{escape(title)}</h3><p>{escape(note)}</p><p><small>{name} · khung {f} · {(f-1)/24:g} s</small></p></article>')

def run():
    stats=[]
    fn={r["ref"] for r in rows if r["result"]=="FN"}
    for ref in sorted(fn,key=lambda k:(-sum(r["ref"]==k and r["result"]=="FN" for r in rows),k)):
        missed=[r for r in rows if r["ref"]==ref and r["result"]=="FN"]
        name=missed[0]["video"]
        box=gt[ref]["approx_box_xyxy"]
        labels=[]
        for r in missed:
            labels.append(("T" if r["mode"]=="full" else "C")+" "+r["model"][2:])
            tr=read(WORK/r["mode"]/r["model"]/(name+".json"))["trace"]
            def near(b):
                return measure.compute_box_iou(b[:4],box)>=.30
            live=[t for f in tr for t in f["tracks"] if not t["coast"] and near(t["b"])]
            stats.append(dict(ref=ref,mode=r["mode"],model=r["model"],video=name,
                 raw_frames=sum(any(near(b) for b in f["raw"]) for f in tr),
                 byte_frames=sum(any(near(b) for b in f["byte"]) for f in tr),
                 live_frames=sum(any(not t["coast"] and near(t["b"]) for t in f["tracks"]) for f in tr),
                 max_observed_s=max((t["sec"] for t in live),default=0),status=r["status"]))
        card(name,73,ref+" · "+missed[0]["description"],f"Bỏ sót {len(labels)}/8 lượt. "+", ".join(labels),box)
    table("misses.csv",stats)
    html.append('</section><h2>Cảnh báo dư so với GT v1.1</h2><p>Vàng là hộp tại lúc phát cảnh báo. Xanh là nhãn gần nhất theo khoảng cách tâm nếu nằm trong ảnh. Đây là gợi ý đối chiếu, không thay đổi phép ghép chính thức.</p><section>')
    for r in rows:
        if r["result"]!="FP":
            continue
        name=r["video"]
        diag=read(WORK/r["mode"]/r["model"]/(name+".json"))["diag"]
        a=next(e for e in diag["alerts"] if str(e["track_id"])==r["track"])
        x,y,u,v=a["box"]
        def dist(t):
            l,p,h,q=t["approx_box_xyxy"]
            return (l+h-x-u)**2+(p+q-y-v)**2
        nearest=min([g for g in gt.values() if g["video_id"]==name],key=dist)
        # Centre the viewport on the alert, with enough room to inspect nearby signs.
        card(name,a["frame"],r["model"]+" · "+r["mode"]+" · ID "+r["track"],
            "Nhãn gần nhất "+nearest["object_id"]+". Hộp cảnh báo "+str(a["box"]),nearest["approx_box_xyxy"],a["box"],440 if name=="videotesst2" else 350)
    html.append('</section><h2>Xe tải che biển Sửa xe</h2><p>YOLO12n toàn khung. Xanh là vị trí 03.1 cố định. Vàng là hộp YOLO trước khi bám vết, kể cả khi đặt nhầm trên thùng xe.</p><section>')
    tr=read(WORK/"full/B_12n/S03.json")["trace"]
    for f in tr:
        if f["f"] not in (61,85,109,121,133,205):
            continue
        b=next((b for b in f["raw"] if b[1]>420 and b[0]<1200),None)
        live=next((t for t in f["tracks"] if t["id"]==1),None)
        title="Mất hộp" if not live else ("Giữ tạm" if live["coast"] else "Quan sát thật · ID 1")
        note="Không có hộp YOLO tại đây." if not b else ("Hộp trên xe" if b[2]-b[0]>150 else "Hộp trên biển")+f" · điểm {b[4]:.3f}"
        card("S03",f["f"],title,note,[856,477,936,615],b,620)
    html.append("</section></body></html>")
    (HERE/"review.html").write_text("\n".join(html),"utf8")
    print("Cards",sum(line.startswith("<article>") for line in html),"FN",len(stats))
if __name__=="__main__":
    run()
