"""Static Vietnamese report, safe for offline viewing."""
from html import escape


def fmt(x):
    return "—" if x is None else f"{x:.4f}" if isinstance(x,float) else escape(str(x))


def table(headers,rows):
    heading="".join(f"<th>{escape(x)}</th>" for x in headers)
    body="".join("<tr>"+"".join(f"<td>{fmt(v)}</td>" for v in row)+"</tr>" for row in rows)
    return f'<div class="scroll"><table><thead><tr>{heading}</tr></thead><tbody>{body}</tbody></table></div>'


def chart(label,values):
    if not values:
        return ""
    low,high=min(values),max(values)
    def point(i,v):
        x=4+282*i/max(1,len(values)-1)
        y=44 if low==high else 78-68*(v-low)/(high-low)
        return f"{x:.2f},{y:.2f}"
    coords=" ".join(point(i,v) for i,v in enumerate(values))
    if len(values)==1:
        coords+=" 8,44"
    return f'''<figure><figcaption>{label} · {fmt(values[0])} → {fmt(values[-1])}</figcaption>
    <svg viewBox="0 0 290 88" role="img" aria-label="{label}">
    <path d="M4 10H286M4 44H286M4 78H286" stroke="#d6dee5"/>
    <polyline points="{coords}" fill="none" stroke="#096c63" stroke-width="2.5" stroke-linecap="round"/>
    </svg><small>Thấp nhất {fmt(low)} · Cao nhất {fmt(high)}</small></figure>'''


def render(report,scores,titles):
    runs=report["runs"]
    accepted=sum(a["status"]=="ok" for a in runs.values())
    parts=['''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Đối chiếu kết quả huấn luyện · 26.6.24</title>
<style>
body{font:16px/1.55 system-ui,sans-serif;color:#173240;background:#f3f6f8;margin:0}
main{max-width:1140px;padding:30px 4%;margin:auto}h1,h2,h3,p{margin:8px 0}h1{line-height:1.15}
header{background:#103543;padding:24px;color:white;border-radius:12px}
section{background:white;padding:18px 22px;border:1px solid #dfe6e8;border-radius:12px;margin:18px 0;break-inside:avoid}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
th,td{padding:9px;border-bottom:1px solid #dce4e8;text-align:right;white-space:nowrap}
th{background:#e9f2f3}td:first-child,th:first-child{text-align:left;font-weight:600}
.scroll{overflow:auto}.charts{display:flex;flex-wrap:wrap;gap:15px}
figure{flex:1;min-width:224px;margin:0}svg{width:100%;display:block}
small{color:#506875}strong{color:#006558}li{margin:6px 0;overflow-wrap:anywhere}
.warn{color:#944212}summary{cursor:pointer}code{overflow-wrap:anywhere}
@media print{body{background:white}main{padding:0}table{font-size:10px}th,td{padding:4px}header{color:black}}
</style><main><header>DATN20224083 &nbsp; / &nbsp; 26.6.24 &nbsp; / &nbsp; v15_1_final
<h1>Đối chiếu kết quả huấn luyện</h1>''',
        f'<p>{accepted}/6 lượt đã đối chiếu · Chỉ chấm tập valid · 198 ảnh · 598 hộp</p></header>',
        '<section><h2>Trạng thái từng lượt</h2>']
    if not report["ready"]:
        parts.append('<p class="warn">Chưa đủ điều kiện tổng hợp toàn bộ sáu lượt.</p>')
    parts.append(table(["Lượt","Trạng thái","Epoch","Tốt nhất","Bước / tối đa","Số lần nối","Dừng"],
        [[k,titles[a["status"]],a.get("epochs"),a.get("best_epoch"),(f'{a["steps"]} / {a["step_limit"]}' if "steps" in a else None),
          len(a["resumes"]) if "resumes" in a else None,a.get("stop")] for k,a in runs.items()]))
    parts.append("<ul>")
    for issue in report["issues"]:
        parts.append('<li class="warn">'+escape(issue)+'</li>')
    for k,a in runs.items():
        if a["status"]!="ok":
            parts.append(f"<li><b>{k}</b> · {escape(a['note'])}</li>")
        if a["status"]=="review":
            for px,pair in a["valid"].items():
                c=pair["conversion"]
                parts.append(f"<li>{k} {px} px · ΔAP {fmt(c['delta_ap'])} · ΔRecall nhỏ {fmt(c['delta_small_recall'])}</li>")
    parts.append("</ul></section>")
    if scores:
        parts.append('''<section><h2>Điểm tính lại từ dự đoán</h2>
        <p>Các tỷ lệ theo thang 0–1. P, R và F1 dùng ngưỡng tin cậy 0,25 và IoU 0,50.
        AP dùng COCOeval. Recall nhỏ tính trên 127 hộp có cạnh ngắn dưới 16 px khi quy về 640.</p>''')
        for size in (960,640,320):
            subset=[a for a in scores if a["eval_px"]==size]
            if not subset:
                continue
            parts.append(f'<h3>Nhóm {subset[0]["group"]} · Đánh giá ở {size} px</h3>')
            parts.append(table(["Lượt","Dạng","P","R","F1","AP50","AP50–95","Recall nhỏ","TP","FP","FN"],
              [[v[name] for name in ("model","format","precision","recall","f1","ap50","ap","small_recall",
               "tp","fp","fn")] for v in subset]))
        parts.append("</section>")
    for k,a in runs.items():
        if "curves" not in a:
            continue
        c=a["curves"]
        parts.append(f'''<section><h2>{k} · {a["epochs"]} epoch</h2>
        <p>AP nội bộ trong {c["tail_n"]} epoch cuối · Trung bình <strong>{fmt(c["mean"])}</strong>
        · Độ lệch chuẩn {fmt(c["std"])} · Nối ở epoch {escape(", ".join(map(str,a["resumes"])) or "—")}</p>
        <div class="charts">''')
        for key,label in [("ap","AP nội bộ"),("train_loss","Loss train"),("val_loss","Loss valid")]:
            parts.append(chart(label,c[key]))
        parts.append('</div><small>Mỗi đường có thang riêng. Trục ngang theo epoch, từ 1 đến epoch cuối.</small>')
        if k=="A_ssdlite":
            parts.append("<p>SSDLite không ghi loss valid.</p>")
        for obs in c["observations"]:
            parts.append('<p class="warn">'+escape(obs)+'</p>')
        if c["tail_n"] and a["epochs"]<20:
            parts.append("<p>Chưa đủ hai cửa sổ 10 epoch để nhận xét xu hướng.</p>")
        parts.append("</section>")
    parts.append('''<section><h2>Phạm vi kiểm tra</h2>
    <p>Kiểm tra tính nhất quán của dữ liệu đã lưu. Chưa chạy suy luận lại từ trọng số.
    Số bước tối đa tính theo batch, warmup, nbs và các mốc nối phiên. AMP có thể bỏ qua bước cập nhật. Lịch ảnh và nguồn COCO dựa trên cấu hình và nhật ký. Cảnh báo xu hướng chỉ giúp rà soát.
    Không dùng AP trong quá trình train để xếp hạng chéo.</p>
    <details><summary>Nguồn đầu vào</summary><ul>''')
    for k,a in runs.items():
        for source in a["sources"]:
            parts.append(f"<li>{k} · {escape(source)}</li>")
    parts.append('</ul></details></section></main></html>')
    return "".join(parts)
