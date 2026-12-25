"""Vietnamese tables and an offline HTML inspector. No external dependencies."""
from html import escape
from pathlib import Path


def num(x,d=2):
    return f"{x:.{d}f}".replace(".",",")


def by_size(rows,px):
    return sorted((r for r in rows if r["px"]==px),
                  key=lambda r:(r["source"]=="baseline",-r["total_fps"]))


def markdown(rows,video,host):
    lines=["# 26.6.31 · Hiệu năng detector ONNX trên CPU","",
           f'{host["cpu"]} · {host["platform"]} · ONNX Runtime {host["packages"]["onnxruntime"]}. '
           "Mỗi dòng gồm 594 lượt trên 198 ảnh valid lặp ba vòng. Khởi động riêng 20 lượt. "
           "Bản cũ được đo lại trong một gói riêng cùng điều kiện, ký hiệu TRIAL.",""]
    for px in (640,960):
        lines += [f"## Đầu vào {px} × {px}","",
                  "| Mô hình | FPS | Khoảng FPS ba vòng | TB (ms) | P50 | P95 | P99 | RSS đỉnh mẫu (MiB) | ONNX (MiB) | Trên 125 ms |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for r in by_size(rows,px):
            values=[r["label"],num(r["total_fps"]),num(r["round_min_fps"])+"–"+num(r["round_max_fps"]),
                    *(num(r["total_"+k+"_ms"]) for k in ("mean","p50","p95","p99")),
                    num(r["rss_peak_mib"],1),num(r["model_mib"]),str(r["over_125_ms"])+"/594"]
            lines.append("| "+" | ".join(values)+" |")
        lines += [""]
    lines+=["## Đối chiếu với video tại nhịp chính 2 Hz","",
            "F1 tính trên 6 video GT với kích thước tự chuyển 640/960. 7 video tình huống được tính riêng. "
            "Cột tỷ số cho biết độ trễ trung bình tăng bao nhiêu lần khi tăng kích thước.",
            "","| Mô hình | TP | FP | FN | F1 | Tình huống | Tỷ số TB 960/640 |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    for v in video:
        speed={r["px"]:r["total_mean_ms"] for r in rows if r["label"]==v["label"]}
        lines.append(f'| {v["label"]} | {v["tp"]} | {v["fp"]} | {v["fn"]} | {num(100*v["f1_2hz"])}% '
                     f'| {v["reg_2hz"]}/16 | {num(speed[960]/speed[640])}× |')
    lines+=["","[Phương pháp và giới hạn](README.md) · [Số liệu theo vòng](rounds.csv) · [Tra cứu trực quan](index.html)",""]
    return "\n".join(lines)


def table(head, body):
    cells="".join("<th>"+escape(h)+"</th>" for h in head)
    data="".join("<tr>"+"".join("<td>"+str(v)+"</td>" for v in row)+"</tr>" for row in body)
    return f'<div class="scroll"><table><thead><tr>{cells}</tr></thead><tbody>{data}</tbody></table></div>'


def name(r):
    return escape(r["label"])+(' <small>mốc</small>' if r["source"]=="baseline" else "")


def bar(x,limit):
    return f'<div class="track"><div style="width:{x/limit*100:.4f}%"></div></div>'


def panel(rows,rounds,px):
    data=by_size(rows,px)
    best=data[0]
    limit=max(r["total_fps"] for r in rows)
    result=[f'<article id="size{px}"><h2>Đầu vào {px} × {px} px</h2>',
            f'<p><b>{name(best)}</b> có tốc độ trung bình cao nhất trong bốn bản mới ở {px} px. '
            'Cột cuối cùng đếm số lần riêng bộ phát hiện mất hơn 125 ms, tương ứng khoảng cách giữa hai lần lấy mẫu ở 8 Hz.</p>']
    body=[]
    for r in data:
        body.append([name(r),bar(r["total_fps"],limit),"<strong>"+num(r["total_fps"])+"</strong>",
                     num(r["total_mean_ms"]),num(r["total_p50_ms"]),num(r["total_p95_ms"]),
                     num(r["total_p99_ms"]),num(r["rss_peak_mib"],1),f'{r["over_125_ms"]}/594'])
    result.append(table(["Mô hình","Tốc độ","FPS","TB (ms)","P50","P95","P99","RSS (MiB)",">125 ms"],body))
    result.append('<p class="muted">Độ dài thanh dùng cùng thang FPS ở hai kích thước. P95 là phân vị 95 của thời gian xử lý một ảnh. RSS là bộ nhớ tiến trình lớn nhất quan sát được sau mỗi ảnh.</p>')
    result.append('<h3>Từng vòng đo</h3><p>Ba vòng xử lý cùng 198 ảnh theo cùng thứ tự. Bấm vào tên mô hình để mở tệp CSV gốc.</p>')
    body=[]
    for r in data:
        rd=[x for x in rounds if x["label"]==r["label"] and x["px"]==px]
        link=f'<a href="{r["source"]}/{r["model"]}_{px}.csv">{name(r)}</a>'
        body.append([link,*(num(x["fps"]) for x in rd),num(r["p50_delta_pct"],1)+"%",
                     num(r["cpu_system_pct"],1)+"%",num(r["wall_fps"])])
    result.append(table(["Mô hình","FPS 1","FPS 2","FPS 3","Δ P50 3/1","CPU máy","FPS gồm đọc ảnh"],body))
    result.append('<p class="muted">Δ P50 dương nghĩa là vòng cuối có độ trễ trung vị cao hơn vòng đầu. CPU máy bao gồm cả phần mềm khác đang chạy.</p>')
    result.append('<details><summary>Chi phí từng giai đoạn và mức dùng CPU</summary>')
    body=[]
    for r in data:
        body.append([name(r),num(r["pre_mean_ms"]),num(r["ort_mean_ms"]),num(r["post_mean_ms"]),
                     num(r["cpu_process_pct"],1)+"%",num(r["rss_delta_mib"],2)])
    result.append(table(["Mô hình","Chuẩn bị (ms)","ONNX (ms)","Hậu xử lý (ms)","CPU tiến trình","Δ RSS (MiB)"],body))
    result.append('<p>CPU tiến trình tính 100% cho một lõi logic. Δ RSS là chênh lệch trung vị giữa vòng ba và vòng một. Phép đo ngắn này chưa kiểm tra được rò rỉ bộ nhớ dài hạn.</p></details></article>')
    return "".join(result)


def page(rows,rounds,video,host):
    info = escape(host["cpu"])+" · "+escape(host["machine"])+" · ONNX Runtime "+escape(host["packages"]["onnxruntime"])
    joined=[]
    for v in video:
        s={r["px"]:r for r in rows if r["label"]==v["label"]}
        joined.append([name(v),num(s[640]["model_mib"]),num(s[640]["total_fps"]),num(s[960]["total_fps"]),
                       num(s[960]["total_mean_ms"]/s[640]["total_mean_ms"])+"×",
                       f'{v["tp"]} / {v["fp"]} / {v["fn"]}',"<b>"+num(100*v["f1_2hz"])+"%</b>",
                       f'{v["reg_2hz"]}/16'])
    title=["Mô hình","ONNX (MiB)","FPS 640","FPS 960","TB 960/640","TP / FP / FN","F1 video","Tình huống"]
    template=(Path(__file__).parent/"template.html").read_text("utf8")
    return (template.replace("{{host}}",info).replace("{{joined}}",table(title,joined))
            .replace("{{panel640}}",panel(rows,rounds,640)).replace("{{panel960}}",panel(rows,rounds,960)))
