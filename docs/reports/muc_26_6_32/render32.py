"""Build the readable report and data tables without inference."""
from html import escape
from infer32 import HERE,LABELS,MODEL,table
from score32 import SPLITS

TITLES={"all":"Toàn bộ valid","no_exact":"Loại trùng byte","unlinked":"Chưa thấy liên hệ",
        "prior_holdout":"Lọc thêm valid cũ","exact":"Trùng byte","related":"Liên hệ nguồn"}
NOTES={"all":"149 ảnh trùng train v13_clean và 20 ảnh liên hệ nguồn. Chỉ dùng để đối chiếu với bảng gốc.",
       "unlinked":"Còn 18 ảnh từng thuộc valid cũ. Chưa đủ căn cứ coi nhóm này độc lập. Không còn ảnh âm.",
       "prior_holdout":"Còn 5 nhóm nguồn. 11 ảnh hiện thuộc valid, trước đây nằm trong phần test của v13_clean. Chỉ xét độ nhạy.",
       "no_exact":"Vẫn gồm 20 ảnh có liên hệ nguồn với train cũ. Không còn ảnh âm.",
       "exact":"Các ảnh có cùng SHA-256 với ít nhất một tệp ảnh train trong ZIP v13_clean, dù nhãn có thể đã thay đổi.",
       "related":"19 ảnh liên hệ trực tiếp theo mã nguồn ảnh, 1 ảnh liên hệ qua nhóm cảnh. Đây là dấu hiệu rủi ro."}


def n(x):
    return f"{float(x)*100:.2f}".replace(".",",")


def pp(x):
    return f"{float(x):+.2f}".replace(".",",")


def render():
    rows=table(HERE/"scores.csv")
    ci=table(HERE/"bootstrap.csv")
    main=["# Đối chiếu YOLO trên valid v15_1_final","",
          "Các bảng dùng cùng bộ dự đoán CPU. P, R, F1, AP50, AP50–95 và recall biển nhỏ tính theo %. "
          "Mỗi ảnh xuất hiện trong nhiều cách lọc. Không cộng các bảng.",""]
    pages=[]
    buttons=[]
    for part in TITLES:
        sub=[r for r in rows if r["subset"]==part]
        h=sub[0]
        title=f'{TITLES[part]} · {h["images"]} ảnh'
        desc=f'{h["groups"]} nhóm · {h["boxes"]} biển · {h["small_gt"]} biển nhỏ · {h["negative_images"]} ảnh âm'
        main.extend(["## "+title,"",desc+". "+NOTES[part],""])
        buttons.append(f'<option value="{part}" {"selected" if part=="unlinked" else ""}>{title}</option>')
        for px in ("640","960"):
            subset=[r for r in sub if r["px"]==px]
            headers=["Mô hình","TP","FP","FN","P","R","F1","AP50","AP50–95","Nhỏ đúng","R nhỏ"]
            main.extend(["### "+px+" px","","| "+" | ".join(headers)+" |","|---|"+"---:|"*(len(headers)-1)])
            block=[f'<article id="{part}-{px}"><h2>{title} · {px} px</h2><p>{desc}</p><p class="notice">{NOTES[part]}</p>',
                   '<div class="scroll"><table><thead><tr>'+''.join('<th>'+s+'</th>' for s in headers)+'</tr></thead><tbody>']
            for r in subset:
                values=[LABELS[r["model"]],r["tp"],r["fp"],r["fn"],
                        *(n(r[k]) for k in ("precision","recall","f1","ap50","ap")),
                        r["small_tp"]+"/"+r["small_gt"],n(r["small_recall"])]
                main.append("| "+" | ".join(values)+" |")
                block.append('<tr>'+''.join(f'<td>{s}</td>' for s in values)+'</tr>')
            main.append("")
            block.append("</tbody></table></div></article>")
            pages.append(''.join(block))
    main.extend(["## Chênh lệch F1 trên 29 ảnh","",
                 "F1 bản cũ trừ từng bản mới theo điểm phần trăm. Khoảng phân vị 95% từ 10.000 lượt bootstrap ghép cặp theo nhóm nguồn, seed 42.","",
                 "| px | Đối chiếu | Chênh lệch | Cận dưới | Cận trên |","|---|---|---:|---:|---:|"])
    intervals=[]
    for r in ci:
        px=r["px"]
        k=r["comparison"].removeprefix("old_minus_")
        f={i["model"]:float(i["f1"]) for i in rows if i["subset"]=="unlinked" and i["px"]==px}
        values=[px,LABELS[k],pp(100*(f[MODEL]-f[k])),pp(r["low_pp"]),pp(r["high_pp"])]
        intervals.append('<tr>'+''.join(f'<td>{s}</td>' for s in values)+'</tr>')
        main.append("| "+" | ".join(values)+" |")
    main.extend(["","[Phương pháp và giới hạn](README.md) · [Dữ liệu gốc](scores.csv)",""])
    (HERE/"results.md").write_text("\n".join(main),"utf8")
    page=(HERE/"template.html").read_text("utf8")
    page=page.replace("{{options}}","".join(buttons)).replace("{{tables}}","".join(pages)).replace("{{ci}}","".join(intervals))
    (HERE/"index.html").write_text(page,"utf8")


if __name__=="__main__":
    render()
