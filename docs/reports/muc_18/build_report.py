"""Tạo trang xem ngoại tuyến chỉ từ các kết quả đã lưu cạnh mã nguồn."""
import csv
from html import escape
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8-sig"))


def num(value):
    return f"{value:.2f}".replace(".", ",")


def build():
    trial = load("evaluation.json")
    score, edge = trial["roi_b"], trial["edge"]
    log, review = load("skip11/summary.json"), load("review.json")
    with (HERE / "signs.csv").open(encoding="utf-8-sig") as f:
        signs = list(csv.DictReader(f))
    groups = dict(inside="Trong vùng", outside="Ngoài vùng", moving="Di chuyển", review="Để riêng")
    names = ["Ban ngày", "Di chuyển", "Che khuất", "Ngoài vùng", "Thiếu sáng", "Nắng và bóng đổ", "Giờ cao điểm"]
    cards = []
    for idx, name in enumerate(names, 1):
        scene = f"{idx:02d}"
        items = [s for s in signs if s["scene"] == scene]
        count = sum(len(json.loads(s["alerts"])) for s in items)
        rows = []
        for s in items:
            rate = int(s["confirmed"]) / int(s["eligible"])
            css = "" if rate == 1 or s["group"] != "inside" else ' class="warn"'
            rows.append(f'<tr><td>{escape(s["ref"])} · {escape(s["name"])}</td><td>{groups[s["group"]]}</td>'
                        f'<td{css}>{s["confirmed"]}/{s["eligible"]}</td><td>{len(json.loads(s["alerts"]))}</td></tr>')
        cards.append(f'<details><summary><span>{scene}</span> {name}<b>{count} hồ sơ</b></summary>'
                     '<table><thead><tr><th>Vị trí</th><th>Nhóm</th><th>Xác nhận</th><th>Báo</th></tr></thead>'
                     f'<tbody>{"".join(rows)}</tbody></table></details>')
    points = " ".join(f"{30 + 47*i},{18 + (24-r['fps'])*53:.1f}" for i, r in enumerate(log["minutes"]))
    dots = "".join(f'<g><title>Phút {i+1} · {num(r["fps"])} khung/s · RSS {num(r["rss_median"])} MiB</title>'
                   f'<circle cx="{30+47*i}" cy="{18+(24-r["fps"])*53:.1f}" r="4"/>'
                   f'<text x="{30+47*i}" y="146" text-anchor="middle">{i+1}</text></g>'
                   for i, r in enumerate(log["minutes"]))
    passed = (HERE / "pytest.txt").read_text(encoding="utf-8-sig").split(" passed")[0].split()[-1]
    css = """
    *{box-sizing:border-box}body{margin:0;font:16px/1.55 'Segoe UI',Arial,sans-serif;color:#132e3c;background:#f1f5f5}
    main,header>div,footer{max-width:1170px;margin:auto;padding:0 26px}header{background:#0e2f3d;color:white;padding:26px 0}
    header div>span{letter-spacing:2px;font-size:13px;color:#8de0cb;font-weight:700}header b{float:right;font-size:14px}
    h1{font-size:clamp(25px,3vw,35px);line-height:1.18;margin:10px 0}h2{font-size:21px;line-height:1.24;margin:0 0 12px}
    p{margin:6px 0 12px}header p{color:#d1e7eb;margin:0}article,section,aside{background:white;border:1px solid #d4e0e4;border-radius:12px;padding:20px;min-width:0}
    .numbers,.columns,.photos{display:grid;gap:16px;margin:18px 0}.numbers{grid-template-columns:repeat(3,1fr)}
    .columns{grid-template-columns:1.1fr 1fr;align-items:start}article{padding:14px 20px}strong{display:block;color:#00685f;font-size:31px;line-height:1.25}
    small,.hint,footer{font-size:14px;color:#475e67}a{color:#00675e;font-weight:600;text-underline-offset:3px}
    details{border-top:1px solid #dce5e8}summary{padding:10px 0;font-weight:600;cursor:pointer;color:#164257}
    summary span{margin:0 8px;font-size:14px;color:#577485}summary b{float:right;font-size:14px;color:#00685f}summary::marker{color:#007d72}
    details[open] summary{background:#eef8f6}table{width:100%;border-collapse:collapse;margin:8px 0;font-size:14px}
    th,td{text-align:left;border-bottom:1px solid #e9eef1;padding:6px 4px}td:nth-child(n+3),th:nth-child(n+3){text-align:right}th{color:#4e6570}
    .warn{color:#8d4200;font-weight:700}.note{border-left:3px solid #d98931;padding:8px 12px;background:#fff6e9;font-size:15px;margin-top:14px}
    .photos{grid-template-columns:1fr 1fr;margin-bottom:0}.photos img{display:block;width:100%;border-radius:7px;margin-bottom:8px}
    svg{display:block;width:100%;height:auto;fill:#00685f}svg text{font-size:13px;fill:#4a616d}footer{padding-bottom:25px}
    @media(max-width:790px){.numbers,.columns,.photos{grid-template-columns:1fr;gap:10px}main,header>div,footer{padding-inline:12px}
    article,section,aside{padding:14px}header b{float:none;display:block}td,th{padding:4px 2px;font-size:12px}summary{font-size:15px}summary span{margin:0 3px}}
    @media print{header{background:white;color:#132e3c}header p,header div>span{color:#132e3c}.photos{display:none}details,article,svg{break-inside:avoid}body{background:white}}
    """
    html = f"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Đối chiếu kết quả · DATN20224083 v2.0</title><style>{css}</style>
    <header><div><b>16/12/2026 · {passed} kiểm thử đạt</b><span>DATN20224083  /  V2.0  /  MỤC 18</span>
    <h1>Phát hiện biển quảng cáo lấn chiếm vỉa hè</h1>
    <p>13 video mô phỏng bằng AI · Chạy trên CPU Windows · Cán bộ xem xét từng hồ sơ</p></div></header>
    <main><div class="numbers"><article><strong>{num(score["f1_score"]*100)}%</strong>F1 trên 3 clip có nhãn<br><small>ROI B · toàn khung · skip 2</small></article>
    <article><strong>{edge["tp"]}/{edge["groups"]["inside"]}</strong>Vị trí dự kiến có cảnh báo<br><small>7 cảnh hồi quy · cắt ROI · skip 11</small></article>
    <article><strong>{num(log["fps"])}</strong>Khung nguồn mỗi giây thực<br><small>Video lặp 10 phút · {num(log["ai_hz"])} lượt AI/s</small></article></div>
    <div class="columns"><section><h2>Những biển nào được ghi nhận?</h2>
    <p>Chọn từng cảnh để xem {len(signs)} vị trí. Cột xác nhận đếm số lượt thật từ giây 3 trên tổng số lượt trong cửa sổ đối chiếu.</p>
    {''.join(cards)}
    <div class="note">Biển Sửa xe chỉ giữ xác nhận 4/14 lượt và Bún riêu giữ 10/14. Mỗi biển vẫn có một hồ sơ. Không có cảnh báo ở 8 vị trí đối chứng. Để riêng 5 vị trí chưa rõ nhãn.</div>
    <p class="hint">Đã đối chiếu {edge["images"]} ảnh của {edge["alerts"]} hồ sơ. Cả 7 chuỗi theo dõi khớp mục 17. <a href="signs.csv">Xem từng vị trí</a></p></section>
    <aside><h2>Ba clip có nhãn · 30 giây</h2>
    <p>Precision <b>{num(score["precision"]*100)}%</b>  ·  Recall <b>{num(score["recall"]*100)}%</b></p>
    <p>13 TP, 2 FP, 1 FN và 2 TN. Hai cảnh báo không ghép được nhãn. Biển bị bỏ sót có cửa sổ nhãn 2,63 giây.</p>
    <p class="hint">Ba clip riêng dùng thử tải sinh {trial["stress"]["total_unique_alerts_after_spatial_cooldown"]} cảnh báo. Chúng không tham gia tính F1.</p>
    <h2>Thử bền · 60 vòng cảnh 01</h2>
    <svg viewBox="0 0 475 155" role="img" aria-label="Tốc độ khung nguồn theo 10 phút video, đều dưới mục tiêu 24 khung trên giây">
    <path d="M27 18H461 M27 71H461 M27 124H461" stroke="#ccdadd" stroke-dasharray="5 4"/>
    <text x="2" y="22">24</text><text x="2" y="75">23</text><text x="2" y="128">22</text>
    <polyline points="{points}" stroke="#00796b" stroke-width="3" fill="none"/>{dots}</svg>
    <p class="hint">Khung nguồn/giây theo từng phút video · Di chuột vào điểm để xem số đo.</p>
    <p>{format(log["frames"], ",").replace(",", ".")} khung trong {num(log["elapsed_s"])} giây. CPU {num(log["cpu_pct"])}%. RSS cao nhất tại các lần lấy mẫu {num(log["rss"]["sample_max"])} MiB.</p>
    <div class="note">Chậm {num(log["seconds_over_target"])} giây so với tệp. Cảnh ban ngày không kích hoạt CLAHE. Chưa đo trên Raspberry Pi 4 hay CCTV thực địa.</div></aside></div>
    <section><h2>Diễn tập duyệt trên bản sao</h2>
    <p>{review["verified"]}/4 ảnh có lớp phủ khớp SHA-256. Nhật ký ghi đủ {len(review["audit"])} thay đổi trạng thái. Bốn hồ sơ gốc vẫn chờ duyệt.</p>
    <div class="photos"><a href="Dashboard_18.png"><img src="Dashboard_18.png" alt="Bốn thẻ hồ sơ và kết quả đối chiếu SHA-256">Danh sách chờ duyệt</a>
    <a href="So_anh_18.png"><img src="So_anh_18.png" alt="Cặp ảnh gốc và ảnh vùng quan sát">So sánh ảnh</a></div></section></main>
    <footer><p><a href="so_lieu.csv">Bảng số liệu</a>  ·  <a href="bao_cao.md">Báo cáo đầy đủ</a>  ·  <a href="HUONG_DAN.md">Kịch bản demo</a>  ·  <a href="pytest.txt">Kiểm thử</a></p>
    Các cảnh đã dùng trong quá trình phát triển. Chưa có ước lượng báo sai theo camera mỗi ngày.</footer></html>"""
    (HERE / "report.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    build()
