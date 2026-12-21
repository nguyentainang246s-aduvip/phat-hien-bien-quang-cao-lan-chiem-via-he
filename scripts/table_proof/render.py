"""Render a self-contained read-only snapshot. No server, CDN, or network requests."""
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote
import os
import re

from .audit import HERE, REPORT, WORD, PICTURES


def h(value):
    return escape(str(value)) if value is not None else "—"


def grid(columns, rows, style=""):
    head = "".join(f"<th>{h(v)}</th>" for v in columns)
    body = []
    for row in rows:
        cls = "error" if row[-1] in ("FN","FP") else "total" if row[0]=="Tổng" else ""
        body.append(f'<tr class="{cls}">'+ "".join(f"<td>{h(v)}</td>" for v in row)+"</tr>")
    return (f'<div class="scroll {style}"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def details(rows):
    filters = """<div class="filters"><input type="search" aria-label="Tìm biển" placeholder="Tên video, mã biển, mô tả…">
    <select aria-label="Lọc kết quả"><option value="">Mọi kết quả</option>
    <option>FN</option><option>FP</option><option>TP</option><option>TN</option></select><small></small></div>"""
    table = grid(["Video","Mã biển","Mô tả","Nhãn","Vết","Trạng thái","Kết quả"],rows,"objects")
    return f'<details><summary>Đối chiếu từng biển · {len(rows)} dòng</summary>{filters}{table}</details>'


def render(results, root, output, start):
    def link(name,label):
        p = root/name
        if not p.is_file():
            return h(label)+" (thiếu)"
        href = quote(Path(os.path.relpath(p,output.parent)).as_posix(),safe="/.")
        return f'<a href="{href}" target="_blank" rel="noopener">{h(label)}</a>'

    nav, options, sections = [], [], []
    passed = 0
    for r in results:
        n = r["n"]
        errors = r["errors"]
        good = not errors
        passed += good
        style = "" if good else "bad"
        text = "Khớp" if good else "Cần kiểm tra"
        nav.append(f'<a href="#b{n}" class="{style}"><b>{n:02}</b>{h(r["short"])}<span>{"✓" if good else "!"}</span></a>')
        options.append(f'<option value="b{n}">{n:02} · {h(r["short"])} · {text}</option>')
        box = [f'<article id="b{n}" hidden><div class="bar"><span class="badge {style}">Bảng {n} · {text}</span>'
               '<button onclick="window.print()">In bảng này</button></div>',
               f'<h2>{h(r["title"])}</h2>']
        if r["warnings"]:
            box.append('<div class="warn">Tệp chung đã thay đổi. Kết quả từng bảng được đối chiếu riêng.'+
                       "".join(f"<p>{h(msg)}</p>" for msg in r["warnings"])+"</div>")
        if errors:
            box.append('<div class="warn">'+"".join(f"<p>{h(msg)}</p>" for msg in errors)+"</div>")
        level = ("Đối chiếu phép đo đã lưu" if n in (1,12) else "Tính lại từ số liệu gốc")
        box.append(f'<div class="method"><h3>{level}</h3>{h(r["method"])}</div>')
        if r["computed"]:
            box.append(grid(r["columns"],r["computed"],"note" if n==14 else ""))
            if good:
                box.append(f'<p class="muted">{r["cells"]} ô gồm cả tiêu đề khớp giữa Word và JSON. Đã đối chiếu chú thích nguồn.</p>')
        if n in (4,9):
            box.append('<p class="muted">Một cảnh báo đã xác nhận nhưng không ghép được nhãn tạo thêm một dòng FP. Hai nhãn bình thường chưa đủ để suy ra số báo giả mỗi ngày.</p>')
        if n==14:
            photos = [link(path,Path(path).stem) for path in PICTURES]
            box.append('<p>Ảnh toàn cảnh và vùng phóng to · '+" &nbsp; / &nbsp; ".join(photos)+'</p>')
        if r["objects"]:
            box.append(details(r["objects"]))
        sources = []
        for f in r["files"]:
            state = (f'<code>SHA-256 · {h(f["actual"])}</code>' if f["actual"]==f["expected"] else
                     f'<code class="bad">Hiện tại · {h(f["actual"] or "thiếu")}<br>Bản chốt · {h(f["expected"])}</code>')
            sources.append(f'<li>{link(f["path"],f["path"])}<br>{state}</li>')
        box.append(f'<details><summary>Tệp nguồn và SHA-256 · {len(sources)} tệp</summary><ul>{"".join(sources)}</ul></details></article>')
        sections.append("".join(box))
    changed = any(r["warnings"] for r in results)
    style = "" if passed==len(results) and not changed else "bad"
    warning = " · Tệp chung đã đổi" if changed else ""
    links = [link(WORD,"Mở Word"),link(REPORT+"Bang_ket_qua_DATN_22_6_1.pdf","Xem PDF"),
             link(output.with_suffix(".json").relative_to(root),"Biên bản JSON")]
    replacements = dict(time=datetime.now().astimezone().strftime("%d/%m/%Y %H:%M:%S"),
                        status=f'<span class="badge {style}">{passed} / {len(results)} bảng khớp{warning}</span>',
                        links=" &nbsp; · &nbsp; ".join(links),nav="".join(nav),options="".join(options),
                        sections="".join(sections),start=str(start))
    return re.sub(r"@@(\w+)@@",lambda match:replacements[match[1]],
                  (HERE/"template.html").read_text("utf-8"))

