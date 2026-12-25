"""Build a local, self-contained evidence page. All rectangles are overlays on decoded source frames."""
import base64
import csv
from html import escape
import json
from pathlib import Path
import cv2

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]/"artifacts/runs/sweep_26_6_37"
def read(path):
    return json.loads(path.read_text("utf-8-sig"))
def table(name):
    with (HERE/(name+".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

cases=read(HERE/"inputs.json")["cases"]
labels={x["object_id"]:x for x in read(Path("configs/ground_truth/v1.1/labels.json"))["ground_truth_items"]}
rows=table("diagnostics")
frames=table("frames")
notes={
 "V1_OBJ_6":"YOLO thấy biển ở mọi mẫu toàn khung. Chuỗi theo dõi đạt thời gian, nhưng điểm tin cậy trung bình chưa đạt 0,40. Cắt ROI khôi phục cảnh báo.",
 "V2_OBJ_9":"Ở 8 Hz, chỉ 7 mẫu gắn với ID đã ghép. Thời gian tích lũy đạt 0,62 giây. Ở 2 Hz đủ 3 giây nhưng điểm trung bình thấp. Cắt ROI làm số lần thấy biển giảm.",
 "V3_OBJ_17":"Biển cam lộ phần trên sau bảng đỏ. Toàn khung không tạo được ID cho nhãn này. Sau khi cắt vẫn thiếu thời gian xác nhận.",
 "V4_OBJ_4":"Biển trắng bị che một phần. Ở 8 Hz toàn khung, có cả lượt thiếu quan sát lẫn lượt không đạt điểm tin cậy. Cắt ROI giúp khôi phục.",
 "V6_OBJ_14":"Toàn khung giữ được ID nhưng điểm trung bình thấp. Khi cắt ROI, chỉ 4 trong 80 lượt có hộp khớp đạt 0,20 và không có ID khớp.",
 "V3_OBJ_16":"Biển được xác nhận ở toàn khung. Khi cắt, không có ID ByteTrack khớp tại vị trí này.",
 "V4_OBJ_5":"Biển sáng vẫn nằm trong phần ảnh cắt. Ở 8 Hz, track hiện diện 79 lần nhưng điểm trung bình chỉ 0,355.",
 "V5 · ID 6":"Khung 136 ở 8 Hz. Track 6 nằm ở bảng vàng phía xa. Chưa đủ căn cứ xác định chân biển. Bộ chấm ghi FP vì không ghép được với năm nhãn đã duyệt. Giữ nguyên bộ nhãn."
}
page=['''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Đối chiếu ROI · YOLO11n v15</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#132f38;background:#edf2f3;font:16px/1.55 system-ui,sans-serif}
main,header>div{width:min(1120px,94%);margin:auto}header{background:#10343d;color:white;padding:28px 0}
h1,h2,p{margin:0 0 10px}h1{font-size:clamp(23px,4vw,36px)}h2{font-size:21px}
article{padding:22px;background:white;margin:22px 0;border-radius:12px;scroll-margin-top:70px}
nav{display:flex;overflow:auto;gap:8px;background:#edf2f3;padding:12px 0;position:sticky;top:0;z-index:1}
a{background:#fff;color:#0f5758;text-decoration:none;white-space:nowrap;border-radius:6px;padding:7px 12px;font-weight:bold}
a:hover,a:focus{background:#ccece5}small{color:#45646c}header small{color:#b9ede0;letter-spacing:.1em}
.grid{display:grid;grid-template-columns:2fr 1fr;gap:12px}svg{display:block;width:100%;height:auto;background:#162f37;border-radius:6px}
table{font-size:14px;border-collapse:collapse;width:100%;white-space:nowrap;text-align:right}
th,td{padding:8px;border-bottom:1px solid #deeaec}th:first-child,td:first-child{text-align:left}
.ok{color:#026657;font-weight:700}.miss{color:#a73529;font-weight:700}.scroll{overflow:auto}
.line{display:flex;height:15px;gap:1px;margin:4px 0 6px}.line i{flex:1}summary{cursor:pointer;color:#155b63;padding-top:10px}
@media(max-width:700px){.grid{grid-template-columns:1fr}article{padding:12px}.grid svg:last-child{max-width:290px}}
</style>
<header><div><small>DATN20224083 · YOLO11n · v15</small><h1>Cắt ROI thay đổi cảnh báo nào?</h1>
<p>6 video mô phỏng · 45 nhãn · 2 nhịp lấy mẫu</p>
<strong>F1 toàn khung 93,83% &nbsp; / &nbsp; Cắt ROI 92,68%</strong>
<p>Cả hai nhịp đều tìm lại 2 biển, mất 2 biển khác và thêm 1 cảnh báo ngoài nhãn.</p></div></header><main>''']
page.append('<nav>'+''.join(f'<a href="#case{i}">{k}</a>' for i,k in enumerate(notes,1))+'</nav>')
page.append('<p>Khung vàng đánh dấu nhãn tham chiếu. Riêng video 5, khung cam là cảnh báo chưa ghép. Ảnh bên phải phóng to cùng vùng. Bảng số liệu tính trên toàn clip.</p>')
for i,(key,note) in enumerate(notes.items(),1):
    extra=key not in labels
    if extra:
        name="videotest5"
        alert=next(r for r in read(WORK/"8/videotest5_crop.json")["diag"]["alerts"] if r["track_id"]==6)
        box=alert["box"]
        num=alert["frame"]
        title="Cảnh báo ngoài nhãn"
    else:
        label=labels[key]
        name=label["video_id"]
        box=label["approx_box_xyxy"]
        title=label["description"]
        num=73
    video=cases[name]["video"]
    cap=cv2.VideoCapture(video)
    for _ in range(num):
        ok,bgr=cap.read()
        assert ok
    cap.release()
    h,w=bgr.shape[:2]
    ok,jpg=cv2.imencode(".jpg",bgr,[cv2.IMWRITE_JPEG_QUALITY,96])
    assert ok
    encoded=base64.b64encode(jpg).decode("ascii")
    x,y,r,b=box
    cx,cy=(x+r)//2,(y+b)//2
    z=max(108,(r-x)*2,b-y+60)
    zx,zy=max(0,min(w-z,cx-z//2)),max(0,min(h-z,cy-z//2))
    page.append(f'<article id="case{i}"><h2>{key} · {escape(title)}</h2><p>{escape(note)}</p><div class="grid">')
    color="#ff6633" if extra else "#ffdf27"
    for side,(v,width) in enumerate([(f"0 0 {w} {h}",3),(f"{zx} {zy} {z} {z}",0.8)]):
        img=f'<image id="img{i}" width="{w}" height="{h}" href="data:image/jpeg;base64,{encoded}"/>' if side==0 else f'<use href="#img{i}"/>'
        page.append(f'<svg viewBox="{v}" role="img" aria-label="{key}"><title>{escape(title)}</title>{img}<rect x="{x}" y="{y}" width="{r-x}" height="{b-y}" stroke="#132f38" stroke-width="{width*2}" fill="none"/><rect x="{x}" y="{y}" width="{r-x}" height="{b-y}" stroke="{color}" stroke-width="{width}" fill="none"/></svg>')
    page.append(f'</div><small>{escape(Path(video).name)} · Khung {num} · Hộp {box} px</small>')
    if extra:
        page.append('<p>Ở 2 Hz, cảnh báo tương ứng xuất hiện tại khung 133. Hai lượt cùng quan sát một vị trí.</p></article>')
        continue
    page.append('<div class="scroll"><table><thead><tr><th>Chế độ</th><th>Hz</th><th>YOLO</th><th>ByteTrack</th><th>Mẫu theo ID</th><th>Giây tối đa</th><th>Điểm TB</th><th>Kết quả</th></tr></thead><tbody>')
    subset=[r for r in rows if r["object_id"]==key]
    assert len(subset)==4
    for row in subset:
        mode="Toàn khung" if row["view"]=="full" else "Cắt ROI"
        state="ok" if row["outcome"]=="TP" else "miss"
        fields=[mode,row["hz"],row["raw"]+"/"+row["samples"],row["byte"],row["observed"],row["max_seconds"].replace(".",","),row["avg_conf"].replace(".",",") if row["track"] else "—"]
        page.append("<tr>"+"".join(f"<td>{s}</td>" for s in fields)+f'<td class="{state}">{row["outcome"]}</td></tr>')
    page.append('</tbody></table></div><details><summary>Chuỗi quan sát ở 8 Hz</summary><small>Mỗi ô là một lượt suy luận. Xám = chưa có quan sát thật của ID ghép, xanh nhạt = đã thấy, cam = bị chặn ở bước xác nhận, xanh đậm = đã xác nhận.</small>')
    for mode in ("full","crop"):
        page.append(("<b>Toàn khung</b>" if mode=="full" else "<b>Cắt ROI</b>")+'<div class="line">')
        for r0 in frames:
            if (r0["object_id"],r0["view"],r0["hz"])!=(key,mode,"8"):continue
            col="#cbd5dd" if r0["observed"]!="True" else "#006154" if r0["state"]=="CONFIRMED" else "#da742c" if r0["reason"] else "#65cec1"
            msg=f'Khung {r0["frame"]} · {r0["seconds"]} s · {r0["reason"] or r0["state"] or "Không có quan sát"}'
            page.append(f'<i style="background:{col}" title="{escape(msg)}"></i>')
        page.append('</div>')
    page.append('</details></article>')
page.append('<p>YOLO và ByteTrack đếm lượt có hộp gần nhãn nhất với IoU ≥ 0,30. Mẫu theo ID, điểm trung bình và thời gian lấy từ track được bộ chấm ghép. Hai cách đếm có thể khác nhau. TP là cảnh báo đúng, FN là bỏ sót và FP là cảnh báo thừa theo bộ nhãn.</p></main></html>')
(HERE/"index.html").write_text("\n".join(page),encoding="utf8",newline="\n")
