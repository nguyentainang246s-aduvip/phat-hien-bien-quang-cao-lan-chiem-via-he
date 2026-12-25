"""Generate the short validation report strictly from audit and replay results."""
from pathlib import Path
from html import escape
from audit29 import HERE
from bench import sha,read,check


def render(out):
    audit=read(out/"audit.json")
    replay=read(out/"replay.json")
    check(replay["audit"]==sha(out/"audit.json") and len(replay["comparisons"])==8,"Sai lần đối chiếu")
    keys=("B_v8n","B_11n","B_12n","B_26n")
    names=dict(zip(keys,["YOLOv8n","YOLO11n","YOLO12n","YOLO26n"]))
    def pct(v):
        return f"{100*v:.2f}".replace(".",",")
    def table(cols,rows):
        def line(cells,tag):
            return "<tr>"+"".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in cells)+"</tr>"
        return "<div><table><thead>"+line(cols.split("|"),"th")+"</thead><tbody>"+''.join(
            line(row,"td") for row in rows)+"</tbody></table></div>"
    parts=['''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Đối chiếu YOLO · v15_1_final</title><style>
body{margin:0;color:#152e40;background:#f4f7fa;font:16px/1.5 system-ui}main{max-width:1020px;padding:32px 4%;margin:auto;background:white}
h1,h2{line-height:1.2}h1{margin:10px 0;font-size:32px}h2{font-size:22px;margin-top:32px}
small,a{color:#14657b;font-weight:650}a{display:inline-block;margin:6px 12px 0 0}
div{overflow-x:auto}table{border-collapse:collapse;font-size:15px;width:100%;white-space:nowrap}
th,td{text-align:right;padding:8px 10px;border-bottom:1px solid #d3dfe7;font-variant-numeric:tabular-nums}
td:first-child,th:first-child{text-align:left;font-weight:650}th{background:#18394c;color:white}
tr:nth-child(even){background:#f2f7fa}p{max-width:90ch}aside{border-left:4px solid #197386;background:#edf7fa;padding:14px}
@media print{main{padding:0}body,table{font-size:10pt}th{color:black}h2{margin-top:14px}div{overflow:visible}table{break-inside:avoid}}
</style><main><small>DATN20224083 &nbsp; / &nbsp; 26.6.29 &nbsp; / &nbsp; v15_1_final</small>
<h1>So sánh bốn mô hình YOLO trên tập xác thực</h1>
<p>Nhóm B đã qua kiểm toán 4/4 lượt. Chưa có hai lượt nhóm A. Các điểm bên dưới là kết quả ONNX trên ảnh, chưa dùng để lựa chọn mô hình triển khai.</p>''']
    parts.append(f'<aside>Đã chạy lại {len(replay["comparisons"])*replay["images"]:,} lượt suy luận trên CPU. '
        .replace(",",".")+f'{replay["matched"]}/8 cấu hình có cùng các chỉ số với dự đoán ONNX từ Colab ở sai số tuyệt đối tối đa 10⁻⁹. '
        'Điều này không đòi hỏi từng tọa độ hộp trùng tuyệt đối.</aside>')
    for x in replay["comparisons"]:
        if x["matched"]:
            continue
        for field,delta in x["difference_cpu_minus_colab"].items():
            if abs(delta)<=1e-9:
                continue
            old=audit["runs"][x["model"]]["valid"][str(x["px"])]["onnx"][field]
            new=x["metrics"][field]
            metric="AP50–95" if field=="ap" else field
            parts.append(f'<p>{names[x["model"]]} ở {x["px"]} px · {metric} trên Colab {old:.12f}, '
                         f'CPU {new:.12f}, chênh lệch {delta:+.10f} trên thang 0–1. '
                         'Các bảng dưới đây dùng kết quả chấm từ dự đoán Colab.</p>')
    for px in ("640","960"):
        vals={k:audit["runs"][k]["valid"][px]["onnx"] for k in keys}
        parts.append("<h2>"+px+" px · "+("Cỡ cơ sở" if px=="640" else "Cỡ xác nhận")+"</h2>")
        parts.append(table("Mô hình|AP50–95|AP50|P|R|F1|TP|FP|FN|Nhỏ / 127|Ảnh âm có FP / 17",
            [[names[k],*[pct(r[t]) for t in ("ap","ap50","precision","recall","f1")],r["tp"],r["fp"],r["fn"],
              r["small_tp"],r["negative_fp_images"]] for k,r in vals.items()]))
        leader = max(keys,key=lambda k: vals[k]["f1"])
        ap = max(keys,key=lambda k: vals[k]["ap"])
        best = max(r["small_tp"] for r in vals.values())
        small = ", ".join(names[k] for k in keys if vals[k]["small_tp"]==best)
        parts.append(f'<p>F1 cao nhất thuộc về {names[leader]} ({pct(vals[leader]["f1"])}%). '
          f'{names[ap]} đạt AP50–95 cao nhất ({pct(vals[ap]["ap"])}%). '
          f'Số biển nhỏ phát hiện được nhiều nhất là {best}/127 ({small}).</p>')
    parts.append('''<p>AP, P, R và F1 tính theo %. Tập valid gồm 198 ảnh, 598 hộp, trong đó có 127 hộp có cạnh ngắn dưới 16 px quy về 640. P, R và F1 dùng ngưỡng điểm 0,25, IoU ghép 0,50. FP đếm hộp dư trên mọi ảnh. Cột cuối chỉ đếm ảnh nền có ít nhất một hộp dư.</p>
    <h2>Lịch sử huấn luyện</h2>''')
    parts.append(table("Mô hình|Epoch|Epoch tốt nhất|Bước cập nhật|Nối phiên|Thành phần thứ ba|Chạy lại khớp",
        [[names[k],r["epochs"],r["best_epoch"],r["steps"],len(r["resumes"]),"L1" if k=="B_26n" else "DFL",
        str(sum(x["matched"] for x in replay["comparisons"] if x["model"]==k))+"/2"] for k in keys for r in [audit["runs"][k]]]))
    parts.append('''<p>Đối chiếu dự đoán PT và ONNX từ ZIP bằng bộ chấm chung. Chỉ chạy lại tệp ONNX. Không mở tập test. Cần kiểm tra sáu video có nhãn, bảy cảnh hồi quy và hiệu năng thiết bị trước khi kết luận.</p>
    <a href="report.html">Đồ thị 100 epoch</a><a href="valid.csv">Điểm PT và ONNX</a>
    <a href="training.csv">Lịch sử</a><a href="replay.json">Đối chiếu CPU</a><a href="audit.json">Kiểm toán gốc</a></main></html>''')
    (out/"index.html").write_text("\n".join(parts),"utf8")


if __name__=="__main__":
    render(HERE/"group_b")
