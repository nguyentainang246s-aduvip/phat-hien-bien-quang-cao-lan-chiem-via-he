"""Build editable Vietnamese results tables from local evidence, using python-docx."""
import csv
import json
import zipfile
from collections import Counter
from pathlib import Path
from io import BytesIO
from lxml import etree as ET
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
E = ROOT / "artifacts/evaluation"
D = ROOT / "docs/reports"
OUT = HERE / "Bang_ket_qua_DATN_22_6_1.docx"
SCALE = E / "gt_v1_1/scale"
MATCH = E / "gt_v1_1/bytetrack"


def js(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def rows(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def f(x, digits=2):
    return f"{float(x):.{digits}f}".replace(".", ",")


def pct(x):
    return f(float(x) * 100)


def counts(rs):
    z = Counter(t["eval_result"] for t in rs)
    a, b, c, d = [z[k] for k in ("TP", "FP", "FN", "TN")]
    assert a+b+c+d == len(rs)
    return [a, b, c, d, pct(a/(a+b)), pct(a/(a+c)), pct(2*a/(2*a+b+c))]


def elem(name, **attrs):
    e = OxmlElement("w:" + name)
    for k, v in attrs.items():
        e.set(qn("w:"+k), str(v))
    return e


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin = Cm(2.5), Cm(1.9)
sec.top_margin, sec.bottom_margin = Cm(2.1), Cm(2)
sec.header_distance = sec.footer_distance = Cm(1.05)
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.12
normal.paragraph_format.space_after = Pt(6)
for name in ("Heading 1", "Caption", "Title"):
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    st.font.size = Pt({"Heading 1": 16, "Caption": 12, "Title": 18}[name])
    st.font.bold, st.font.italic = True, False
    st.font.color.rgb = RGBColor.from_string("182F3D" if name == "Caption" else "101820")
    st.paragraph_format.space_before = Pt(7 if name == "Caption" else 0)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
    for v in st.element.xpath("./w:pPr/w:pBdr"):
        v.getparent().remove(v)
    for v in st.element.xpath("./w:rPr/w:rFonts"):
        for k in list(v.attrib):
            if "theme" in k.lower():
                del v.attrib[k]
doc.core_properties.title = "Kết quả thực nghiệm hệ thống phát hiện biển quảng cáo trên vỉa hè"
doc.core_properties.author = "DATN20224083"
head = sec.header.paragraphs[0]
head.paragraph_format.tab_stops.add_tab_stop(Cm(13.3))
hr = head.add_run("DATN20224083     HỆ THỐNG GIÁM SÁT VỈA HÈ\tGT v1.1    v2.0")
hr.font.size = Pt(9)
hr.font.color.rgb = RGBColor.from_string("475D6B")
foot = sec.footer.paragraphs[0]
foot.alignment = Align.CENTER
foot._p.append(elem("fldSimple", instr="PAGE"))
notes = []
tables = []


def page(title):
    p = doc.add_paragraph(title, "Heading 1")
    p.paragraph_format.page_break_before = True


def para(text):
    p = doc.add_paragraph(text)
    p.alignment = Align.JUSTIFY
    p.paragraph_format.space_before = Pt(4)
    return p


def table(title, labels, data, widths, source, left=(0,), strong=()):
    n = len(tables) + 1
    data = [[str(x) for x in r] for r in data]
    labels = labels.split("|")
    assert all(len(r) == len(labels) == len(widths) for r in data), n
    tables.append(dict(n=n, title=title, columns=labels, data=data, source=source))
    p = doc.add_paragraph(f"Bảng {n}. {title}", "Caption")
    notes.append(source)
    ref = p.add_run()
    ref.font.superscript = True
    ref._r.append(elem("footnoteReference", id=n))
    t = doc.add_table(rows=len(data)+1, cols=len(labels))
    t.autofit = False
    pr = t._tbl.tblPr
    pr.find(qn("w:tblW")).set(qn("w:type"), "dxa")
    pr.find(qn("w:tblW")).set(qn("w:w"), str(Cm(16.6).twips))
    borders = elem("tblBorders")
    for key in ("top","bottom","insideH","insideV","left","right"):
        borders.append(elem(key, val="single", sz="4", color="CFD9DE"))
    pr.append(borders)
    mar = elem("tblCellMar")
    for key, value in [("left",74),("right",74),("top",72),("bottom",72)]:
        mar.append(elem(key, w=value, type="dxa"))
    pr.append(mar)
    for col, w in zip(t.columns, widths):
        col.width = Cm(16.6 * w / sum(widths))
    for i, (row, values) in enumerate(zip(t.rows, [labels]+data)):
        tr = row._tr.get_or_add_trPr()
        tr.append(elem("cantSplit"))
        if i == 0:
            tr.append(elem("tblHeader"))
        bold = i == 0 or i-1 in strong
        fill = "244856" if not i else "DFEFEE" if bold else "F2F6F8" if i%2==0 else "FFFFFF"
        for j, (c, x) in enumerate(zip(row.cells, values)):
            c.width = t.columns[j].width
            props = c._tc.get_or_add_tcPr()
            props.append(elem("shd", val="clear", fill=fill))
            props.append(elem("vAlign", val="center"))
            pp = c.paragraphs[0]
            pp.alignment = Align.LEFT if j in left else Align.RIGHT
            fmt = pp.paragraph_format
            fmt.space_after = fmt.space_before = Pt(0)
            fmt.line_spacing = 1.03
            fmt.keep_with_next = i == 0
            r = pp.add_run(x)
            r.bold = bold
            r.font.size = Pt(10.5 if len(widths) >= 7 or n == 14 else 11)
            if i == 0:
                r.font.color.rgb = RGBColor.from_string("FFFFFF")


def save():
    # Add native Word footnotes. Each table keeps its evidence when copied.
    stream = BytesIO()
    doc.save(stream)
    with zipfile.ZipFile(stream) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    ns = qn("w:footnotes").split("}")[0][1:]
    root = ET.Element(qn("w:footnotes"), nsmap={"w": ns})
    for idx, kind in [(-1, "separator"), (0, "continuationSeparator")]:
        fn = elem("footnote", id=idx, type=kind)
        p, r = elem("p"), elem("r")
        r.append(elem(kind))
        p.append(r)
        fn.append(p)
        root.append(fn)
    for i, txt in enumerate(notes, 1):
        fn = elem("footnote", id=i)
        p = elem("p")
        pp = elem("pPr")
        pp.append(elem("spacing", before=20, after=0, line=230, lineRule="auto"))
        p.append(pp)
        for is_ref in (True, False):
            r, rp = elem("r"), elem("rPr")
            rp.append(elem("rFonts", ascii="Times New Roman", hAnsi="Times New Roman"))
            rp.append(elem("sz", val=19))
            if is_ref:
                rp.append(elem("vertAlign", val="superscript"))
            r.append(rp)
            if is_ref:
                r.append(elem("footnoteRef"))
            else:
                q = elem("t")
                q.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                q.text = "  " + txt
                r.append(q)
            p.append(r)
        fn.append(p)
        root.append(fn)
    def xml(x):
        return ET.tostring(x, encoding="UTF-8", xml_declaration=True, standalone=True)
    files["word/footnotes.xml"] = xml(root)
    for path, key, attr in [
        ("word/_rels/document.xml.rels", "Relationship", dict(Id="rIdNotes", Target="footnotes.xml",
         Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes")),
        ("[Content_Types].xml", "Override", dict(PartName="/word/footnotes.xml",
         ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"))]:
        el = ET.fromstring(files[path])
        ET.SubElement(el, "{"+el.nsmap[None]+"}"+key, **attr)
        files[path] = xml(el)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    (HERE / "tables.json").write_text(json.dumps(tables, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(OUT)


sweep = js(HERE / "sweep.json")
profiles = sweep["profiles"]
base = profiles["base"]["rows"]
gt = js(ROOT / "configs/ground_truth/v1.1/labels.json")
source = gt["video_sources"]
models = js(ROOT / "artifacts/experiments/model_comparison/results/all_models_test_direct.json")["imgsz_960"]
valid = js(D/"muc_13_9/validation.json")["results"]
runtime = js(D/"muc_13_9/runtime.json")["results"]
sizes = js(E/"retrain_22_4_5/summary.json")
small = sizes["datasets"]["v13_7"]["splits"]["valid"]["runtime_onnx"]
clips = js(SCALE/"round_1.json")["default"]["clips"]
scale = rows(SCALE/"summary.csv")
assert sweep["protocol"] == "object_alert_v3" and counts(base) == [40,1,3,2,"97,56","93,02","95,24"]
for name, v in profiles.items():
    m = v["metrics"]
    assert counts(v["rows"]) == [m[k] for k in ("true_positives","false_positives","false_negatives",
        "true_negatives")] + [pct(m[k]) for k in ("precision","recall","f1_score")]
    assert sum(map(len, v["alerts"].values())) == m["true_positives"] + m["false_positives"]
    if name.startswith("t") or name in ("o20","nofoot30"):
        assert [(r["object_id"],r["eval_result"]) for r in v["rows"]] == [(r["object_id"],r["eval_result"]) for r in base]
assert len(profiles) == 16 and len(sweep["reference_overlap"]) == 45
assert len(base) == 46 and all(r["object_id"] != "V6_OBJ_13" for r in base)
doc.add_paragraph("Kết quả thực nghiệm phát hiện biển quảng cáo", "Title")
para("Trên sáu video mô phỏng, hệ thống cảnh báo đúng 40 trong 43 biển được gán nhãn lấn chiếm, bỏ sót 3 biển và phát sinh 1 cảnh báo ngoài nhãn. F1 theo đối tượng đạt 95,24%. Sau khi xem kết quả v1.0, người dùng chỉnh một hộp và loại một nhãn từng bị bỏ sót. F1 tăng từ 94,12% do thay đổi nhãn.")
doc.add_paragraph("1. Khả năng phát hiện trên ảnh tĩnh", "Heading 1")
para("Tập v13_clean có 2.140 ảnh huấn luyện, 267 ảnh xác thực và 267 ảnh kiểm thử. Cả bốn mô hình được đánh giá trên cùng 718 hộp nhãn của tập kiểm thử, với cạnh đầu vào danh định 960 px. Các chỉ số trong Bảng 1 tính theo phần trăm.")
data = []
for key in ("yolov8n_retrain_960","yolo11n_960","yolo12n_960","yolo26n_960"):
    m = models[key]
    assert m["images"] == 267 and m["instances"] == 718
    data.append([m["model_name"].replace("(Retrain)", "(huấn luyện lại)")] +
                [pct(m[x]) for x in ("precision","recall","f1","map50","map50_95")])
table("So sánh bốn mô hình PyTorch trên tập kiểm thử v13_clean",
      "Mô hình|Precision|Recall|F1|mAP50|mAP50–95", data, [32,15,11,10,14,18],
      "Thí nghiệm so sánh mô hình, all_models_test_direct.json, nhóm imgsz_960. F1 lấy từ số liệu gốc.", strong=(3,))
para("Precision là tỷ lệ dự đoán đúng trong số dự đoán, Recall là tỷ lệ tìm thấy trong số nhãn đích. F1 là trung bình điều hòa của hai tỷ lệ. YOLO26n có Recall và mAP50–95 cao nhất trong bốn mô hình. YOLO12n có Precision cao nhất. mAP50 dùng ngưỡng IoU 0,50, còn mAP50–95 lấy trung bình trên các ngưỡng từ 0,50 đến 0,95, bước 0,05. IoU là diện tích giao chia cho diện tích hợp của hai hộp.")
para("Bảng 2 dùng riêng 257 ảnh xác thực v13_7 với 704 hộp. Nhóm nhỏ gồm các hộp có diện tích dưới 1.024 px² khi đưa cạnh dài ảnh về 640 px và giữ tỷ lệ. Cố định cách chia nhóm này khi đổi kích thước suy luận.")
data = []
for lab, group in [("Rộng ≤ 16 px",small["small_w16"]),("Rộng > 16 px",small["small_other"]),
                   ("Tất cả biển nhỏ",sum((Counter(x) for x in small.values()),Counter()))]:
    total = sum(group.values())
    hits = [group["640+960"]+group[s] for s in ("640","960")]
    data.append([lab,total,hits[0],pct(hits[0]/total),hits[1],pct(hits[1]/total),group["miss"]])
table("Phát hiện biển nhỏ bằng ONNX trước khi bám vết",
      "Bề ngang ở 640|Số hộp|Đúng ở 640|Recall 640 (%)|Đúng ở 960|Recall 960 (%)|Trượt cả hai",data,
      [23,10,12,15,12,15,13],"Mục 13.9, small.csv và validation.json. Mục 22.4.5, summary.json, nhóm runtime_onnx.",strong=(2,))
para("Ghép một–một các hộp dự đoán có điểm từ 0,22 với nhãn ở IoU từ 0,50. Tăng lên 960 px giúp tìm thêm 31 hộp nhưng mất 9 hộp đã thấy ở 640 px. Cả hai cỡ đều bỏ sót 39 hộp. Bảng chỉ tính Recall vì các dự đoán thừa chưa được phân nhóm theo kích thước nhãn.")

page("2. Phạm vi đánh giá trên video mô phỏng")
para("Hai bộ video phục vụ hai câu hỏi khác nhau. Bảy cảnh ở Bảng 3 kiểm tra các tình huống đã xây dựng khi phát triển. Sáu video ở Bảng 4 dùng bộ nhãn đối chiếu đã duyệt (Ground Truth v1.1) để chấm cảnh báo. Tất cả đều do AI tạo.")
scene_rows = rows(D/"muc_18/signs.csv")
data = []
for i, label in enumerate(["Ban ngày","Biển đang di chuyển","Che khuất","Ngoài ROI","Thiếu sáng","Bóng đổ","Đông xe"],1):
    group = [r for r in scene_rows if int(r["scene"]) == i]
    def ratio(keys):
        part = [r for r in group if r["group"] in keys]
        return f'{sum(bool(json.loads(r["alerts"])) for r in part)}/{len(part)}' if part else "—"
    data.append([f"{i:02}  {label}",10 if i<7 else 8,ratio(["inside"]),ratio(["outside","moving"]),
                 sum(r["group"]=="review" for r in group),sum(len(json.loads(r["alerts"])) for r in group)])
assert len(scene_rows)==29 and sum(r[-1] for r in data)==16
table("Kiểm tra bảy kịch bản khi cắt vùng quan tâm (ROI)",
      "Kịch bản|Giây|Báo / dự kiến báo|Báo / đối chứng|Để riêng|Hồ sơ",data+[["Tổng",68,"16/16","0/8",5,16]],
      [31,9,17,17,13,13],"Mục 18, signs.csv và evaluation.json, nhóm edge. Mỗi 12 khung nguồn chỉ xử lý một khung.",strong=(7,))
para("Dấu gạch ngang chỉ nhóm không có mẫu. Cảnh 02 có một biển tĩnh cần báo và một biển di chuyển thuộc nhóm đối chứng. Cột đối chứng gồm các biển ngoài ROI hoặc đang di chuyển. Năm vị trí chưa rõ nhãn được để riêng. Cảnh 07 chỉ minh họa mật độ xe, chưa xác minh có mưa. Không dùng 16/16 để ước lượng Recall ngoài đường.")
para("Trên sáu video chính, phạm vi gồm biển đặt dưới đất trên hoặc sát vỉa hè. Loại biển gắn trên cao. Người dùng đã duyệt 45 nhãn có hỗ trợ của mô hình, gồm 43 biển cần báo và 2 biển bình thường. Các nhãn dùng một hộp tham chiếu cho mỗi biển trong 10 giây.")
m = profiles["base"]["metrics"]
data = []
for lab, formula, key in [("Precision","40 / (40 + 1)","precision"),("Recall","40 / (40 + 3)","recall"),
                           ("F1","80 / (80 + 1 + 3)","f1_score")]:
    ci=m.get(key+"_wilson_95_ci")
    data.append([lab,formula,pct(m[key]),"–".join(map(pct,ci)) if ci else "Không tính"])
table("Kết quả theo đối tượng trên sáu video có nhãn",
      "Chỉ số|Cách tính|Kết quả (%)|Wilson 95% (%)",data,[22,30,21,27],
      "Mục 22.6.1, sweep.json, cấu hình base. Quy tắc object_alert_v3 trong src/evaluation/scoring.py, dòng 74–159 và 223–310.",left=(0,1),strong=(2,))
para("Mỗi nhãn dương tương ứng với một biển cần báo, mỗi nhãn âm tương ứng với một biển bình thường. Hệ thống có 40 báo đúng (TP), 1 báo thừa (FP), 3 bỏ sót (FN) và 2 âm đúng (TN). Cảnh báo ngoài nhãn tạo dòng chấm thứ 46. Khoảng Wilson chỉ mang tính mô tả vì nhiều biển cùng cảnh có thể tương quan.")

page("3. Ảnh hưởng của ngưỡng cảnh báo")
para("Mỗi video dài 10 giây, 1.280 × 720 px, 24 khung/giây. Hệ thống suy luận toàn khung ở 8 lượt/giây, dùng ROI B cho video 1. Thí nghiệm ghi chuỗi quan sát một lần rồi phát lại qua bộ kiểm tra không gian và thời gian cho 16 cấu hình khác nhau. Các bảng dùng chung cấu hình gốc.")
data=[]
for name in ["o10","o20","base","o40","o50","o70","o75"]:
    v=profiles[name]
    data.append([str(v["overlap_pct"])+"%"]+counts(v["rows"]))
table("Thay đổi ngưỡng giao với ROI, giữ thời gian xác nhận 3 giây",
      "Ngưỡng|TP|FP|FN|TN|Precision (%)|Recall (%)|F1 (%)",data,[16,8,8,8,8,20,17,15],
      "Mục 22.6.1, sweep.json, nhóm o10 đến o75 và base. Kiểm tra tỷ lệ giao trong src/violation/checker.py, dòng 65–84.",strong=(2,))
para("Ngưỡng 10% làm phát sinh báo nhầm ở V1_OBJ_5. Hai mức 20% và 30% cho cùng kết quả từng biển. Từ 40%, hệ thống mất V5_OBJ_4. Mức 75% chặn được báo thừa T11 nhưng bỏ sót thêm năm biển so với 30%. Giữ mức 30% cho cấu hình hiện tại.")
data=[]
for name in ["t1","t2","t2.5","base","t3.5","t4","t5"]:
    v=profiles[name]
    data.append([f(v["seconds"],1)]+counts(v["rows"])[:4]+[counts(v["rows"])[-1],f(v["median_first_tp_s"],3),
        f(max(r["first_alert_s"] for r in v["rows"] if r["eval_result"]=="TP"),3)])
table("Thay đổi thời gian xác nhận, giữ ngưỡng giao 30%",
      "Ngưỡng (s)|TP|FP|FN|TN|F1 (%)|Trung vị (s)|Muộn nhất (s)",data,[17,8,8,8,8,13,18,20],
      "Mục 22.6.1, sweep.json, nhóm t1 đến t5 và base. Điều kiện xác nhận trong configs/settings.yaml, dòng 42–50 và src/tracking/verifier.py, dòng 164–182, 426–443.",strong=(3,))
para("Hai cột cuối đo thời điểm cảnh báo đầu tiên của từng TP kể từ đầu clip, bằng (số thứ tự khung − 1) / 24. Cả 40 biển này được gán nhãn từ đầu clip. Không tính thời gian xử lý máy hay độ trễ truyền mạng.")
para("Đặt 1 giây vẫn phải qua điều kiện đứng yên tối thiểu 2 giây. Hệ thống còn yêu cầu mật độ quan sát ít nhất 75% và điểm trung bình từ 0,40. Cửa sổ tính mật độ cũng thay đổi theo ngưỡng thời gian. Các ngưỡng cho cùng kết quả trên sáu cảnh này. Cần cảnh dừng ngắn để phân biệt khả năng loại báo nhầm.")

page("4. Điều kiện hình học và vị trí của biển")
para("Bộ kiểm tra chia diện tích giao giữa hộp và đa giác vỉa hè cho diện tích hộp. Khi bật kiểm tra đáy, ít nhất một trong ba điểm ở cạnh dưới phải nằm trong ROI hoặc cách biên về phía ngoài tối đa 15 px. Từng đa giác được xét riêng.")
data=[]
for k in ["nofoot0","o0","nofoot30","base"]:
    v=profiles[k]
    data.append(["> 0%" if not v["overlap_pct"] else "≥ 30%","Có" if v["foot"] else "Không"]+counts(v["rows"]))
table("Đối chứng hai điều kiện hình học trên cùng các vết bám",
      "Tỷ lệ giao|Xét đáy|TP|FP|FN|TN|Precision (%)|Recall (%)|F1 (%)",data,[14,12,7,7,7,7,17,15,14],
      "Mục 22.6.1, sweep.json, nhóm nofoot0, o0, nofoot30 và base. Quy tắc tại src/violation/checker.py, dòng 65–84.",left=(0,1),strong=(3,))
para("Với cùng ngưỡng giao, bật hoặc tắt kiểm tra đáy không làm thay đổi số báo đúng và báo thừa. Chỉ có hai biển bình thường trong bộ nhãn nên chưa đủ căn cứ bỏ điều kiện này. Phép thử giữ nguyên bộ phát hiện và bám vết.")
para("Bảng 8 phân nhóm theo hộp nhãn do người dùng duyệt. Với nhiều ROI, lấy tỷ lệ giao lớn nhất trên từng đa giác. Phép đo mô tả hình chiếu 2D, không suy ra số mét vuông vỉa hè thực tế bị chiếm.")
data=[]
for low, high, label in [(0,.30,"Dưới 30%"),(.30,.5,"Từ 30% đến dưới 50%"),(.5,.75,"Từ 50% đến dưới 75%"),(.75,1.001,"Từ 75% đến 100%")]:
    part=[r for r in base if r["object_id"] in sweep["reference_overlap"]
          and low <= sweep["reference_overlap"][r["object_id"]] < high]
    tp=sum(r["eval_result"]=="TP" for r in part)
    pos=sum(r["gt_label"]=="VIOLATION" for r in part)
    data.append([label,len(part),pos,len(part)-pos,tp,pos-tp,pct(tp/pos) if pos else "—"])
assert all(sweep["reference_overlap"][r["object_id"]] == 1 for r in base if r["eval_result"] == "FN")
table("Phân bố 45 nhãn theo tỷ lệ giao của hộp tham chiếu với ROI",
      "Khoảng giao|Nhãn|Dương|Âm|TP|FN|Recall (%)",data+[["Tổng",len(gt["ground_truth_items"]),43,2,40,3,"93,02"]],[34,10,12,8,8,8,20],
      "Ground Truth v1.1, labels.json, trường approx_box_xyxy và roi_path. Mục 22.6.1, sweep.json, reference_overlap và base.",strong=(4,))
para("Không có nhãn dương ở nhóm dưới 30% nên Recall không xác định. T11 không có hộp nhãn để chia nhóm. Cả ba biển bị bỏ sót có hộp nhãn nằm trọn trong ROI. Hạ ngưỡng giao không giải quyết được những ca này.")
para("Bảng 5 xét hộp dự đoán qua thời gian, còn Bảng 8 dùng hộp tham chiếu cố định. Sai lệch giữa hai loại hộp có thể làm một biển vượt ngưỡng ở một số lượt quan sát.")

page("5. Kết quả trên từng video có nhãn")
para("Mỗi biển được chấm một lần. Một vết được tính dương khi từng đạt trạng thái xác nhận. Thuật toán Hungarian ghép vết với nhãn theo không gian và tập lượt quan sát thật, không dùng trạng thái vi phạm để ưu tiên ghép. Vết đã xác nhận mà không ghép được nhãn nào được tính là FP.")
data=[]
for i, (vid, info) in enumerate(source.items(),1):
    part=[r for r in base if r["video_id"]==vid]
    data.append([Path(info["path"]).name, sum(r["gt_label"]=="VIOLATION" for r in part)]+counts(part))
table("Kết quả từng tệp với cấu hình mặc định 640/960 px",
      "Tệp video|Dương|TP|FP|FN|TN|P (%)|R (%)|F1 (%)",
      data+[["Tổng",43]+counts(base)],[26,10,7,7,7,7,12,12,12],
      "Mục 22.6.1, sweep.json, base.rows. Đối chiếu 46 dòng với gt_v1_1/scale/round_1.json, default.metrics.rows.",strong=(6,))
para("P là Precision, R là Recall. Dòng tổng tính từ số đếm gộp của cả sáu video. Video 3 bỏ sót 2 trong 8 biển dương. Video 6 phát sinh báo thừa duy nhất. Hai biển bình thường nằm ở video 1 và 3, đều không phát cảnh báo.")
data=[]
for i, c in enumerate(clips,1):
    assert c["inference_count"] == 80 and c["duration_sec"] == 10 and c["frames"] == 240
    data.append([f"Video {i}",c["tracker_imgsz_counts"]["640"],c["tracker_imgsz_counts"]["960"],
                 c["observed_boxes"],c["coasted_boxes"],len(c["alerts"])])
assert [c["video_id"] for c in clips]==list(source)
table("Số lượt suy luận và quan sát theo cảnh, theo thứ tự Bảng 9",
      "Cảnh|Lượt 640|Lượt 960|Hộp thấy thật|Hộp tạm|Cảnh báo",
      data+[["Tổng"]+[sum(x[i] for x in data) for i in range(1,6)]],[20,14,14,19,16,17],
      "gt_v1_1/scale/round_1.json, default.clips. Mục 22.6.1 kiểm tra lại các khung cảnh báo. Mỗi clip có 80 lượt suy luận.",strong=(6,))
para("Một lượt AI có thể quan sát nhiều biển. Một biển cũng có thể xuất hiện trong nhiều lượt. Hộp tạm duy trì vết khi mất dấu, không được cộng vào thời gian quan sát hợp lệ.")
para("Cả sáu cảnh đều được dùng trong quá trình phân tích. Kết quả chưa đánh giá khả năng chuyển sang camera thực chưa từng gặp. Cần giữ riêng các cảnh mới theo nguồn trước khi điều chỉnh tham số.")

page("6. Bám vết và chi phí xử lý trên CPU")
para("Bảng 11 dùng cùng cách chấm object_alert_v3 cho sáu cấu hình ByteTrack. Cột quan sát cộng số lần thấy thật của ba biển bị bỏ sót ở cấu hình gốc, tối đa 3 × 80 = 240 lượt. Mỗi hàng chỉ nêu phần thay đổi so với mặc định. Ba biển này được chọn sau khi xem lỗi, nên số lượt thấy chỉ dùng để chẩn đoán.")
match=js(MATCH/"round_1.json")
data=[]
fn={r["object_id"] for r in base if r["eval_result"]=="FN"}
for key,label in [("default","Mặc định"),("match85","Ngưỡng ghép 0,85"),("match90","Ngưỡng ghép 0,90"),
                  ("no_fuse","Tắt kết hợp điểm"),("high12","Ngưỡng cao 0,12"),("high12_no_fuse","Cao 0,12 và tắt kết hợp điểm")]:
    rr=match[key]["metrics"]["rows"]
    assert {r["object_id"] for r in rr if r["eval_result"]=="FN"} == fn
    n=sum(int(r["total_detections"]) for r in rr if r["object_id"] in fn)
    data.append([label,n,sum(len(c["alerts"]) for c in match[key]["clips"])]+counts(rr)[:3]+[counts(rr)[-1]])
table("Độ nhạy khi thay tham số của ByteTrack",
      "Cấu hình|Quan sát|Cảnh báo|TP|FP|FN|F1 (%)",data,[38,13,14,8,7,7,13],
      "gt_v1_1/bytetrack/round_1.json và round_2.json, giao thức v3. Tham số gốc trong configs/bytetrack_custom.yaml, dòng 6–11.",strong=(0,))
para(f"Mặc định dùng ngưỡng ghép 0,80, ngưỡng cao 0,20 và kết hợp điểm phát hiện vào chi phí ghép. Khi số lượt thấy thật tăng từ {data[0][1]} lên {max(row[1] for row in data)}, cả ba biển vẫn bị bỏ sót. Mọi cấu hình đều dùng ByteTrack, do đó chưa đo được lợi ích riêng của việc bật bám vết.")
data=[]
for size in ("640","960"):
    for key,label in [("pt","PyTorch mặc định"),("pt_e2e","PyTorch E2E"),("onnx","ONNX Runtime")]:
        v=valid[key][size]
        r=runtime[size]["speed"][key]
        assert v["images"]==r["n"]==257 and v["labels"]==704
        data.append([label,size,pct(v["mAP50"]),pct(v["mAP50_95"]),f(r["mean_ms"]),f(r["p95_ms"]),f(r["images_per_second"])])
table("Chất lượng phát hiện và tốc độ suy luận trên Intel Core i5-10300H",
      "Bản chạy|Cỡ (px)|mAP50 (%)|mAP50–95 (%)|TB (ms)|P95 (ms)|Ảnh/s",data,[25,10,13,17,11,12,12],
      "Mục 13.9, validation.json và runtime.json. Hai lượt đo riêng trên v13_7/valid. Thời gian lấy từ speed.inference sau 5 ảnh khởi động.",strong=(2,5))
para("E2E là đầu phát hiện tích hợp. Khi dùng cùng đầu này, PyTorch và ONNX có mAP trùng nhau sau làm tròn đến hai chữ số. TB là thời gian trung bình mỗi ảnh, P95 là phân vị 95%. Tốc độ suy luận riêng không bao gồm đọc video, bám vết hay lưu hồ sơ.")

page("7. Hiệu năng xử lý video và phân tích lỗi")
para("Trên Windows, mỗi cấu hình xử lý tuần tự sáu clip, tổng cộng 480 lượt AI. Bảng 13 lấy trung vị của hai lần chạy khi không khóa tốc độ phát và không lưu ảnh. Giây CPU cộng thời gian trên các luồng của tiến trình. Giây chạy đo thời gian thực trôi qua trong vòng xử lý.")
data=[]
for r in scale:
    label={"default":"640/960 chu kỳ 16","fixed640":"640 cố định","adaptive4":"640/960 chu kỳ 4","fixed960":"960 cố định"}[r["profile"]]
    data.append([label,r["steps960"],"/".join(r[x] for x in ["TP","FP","FN"]),pct(r["F1"]),
                 f(r["cpu_median"]),f(r["wall_median"]),f(r["inference_per_wall_sec"])])
table("Ảnh hưởng của lịch suy luận đến cảnh báo và thời gian chạy",
      "Cấu hình|Lượt 960|TP/FP/FN|F1 (%)|Giây CPU|Giây chạy|Lượt AI/s",data,[26,10,16,11,12,12,13],
      "gt_v1_1/scale/summary.csv. Thử bền riêng trên CPU Windows ở mục 18, skip11/summary.json, dòng dữ liệu rss và audit.",strong=(0,))
delta = f(100*(float(scale[-1]["cpu_median"])/float(scale[0]["cpu_median"])-1))
para(f"Mặc định xét nâng cỡ khi có vết yếu mỗi 16 lượt và quét 960 px mỗi 32 lượt. Cấu hình 640 cố định cho cùng số báo đúng. Chạy 960 cố định tăng {delta}% thời gian CPU, tìm lại một biển nhưng mất thêm ba biển. T10 ở video 6 báo tại vị trí nhãn đã loại V6_OBJ_13, khác vị trí T11 ở mặc định.")
soak=js(D/"muc_18/skip11/summary.json")
assert (soak["frames"],soak["steps"],soak["new"],soak["failed"]) == (14400,1200,4,0)
para(f"Trong phép thử riêng, lặp cảnh 01 thành 600 giây, cắt ROI và suy luận 1/12 khung. Máy xử lý hết trong {f(soak['elapsed_s'])} giây, ghi 4 hồ sơ, không lỗi ghi. Bộ nhớ thường trú lớn nhất khi lấy mẫu là {f(soak['rss']['sample_max'])} MiB. Chưa đo Pi 4, điện năng hay nhiều luồng đồng thời.")
focus=sizes["video_gt_v1"]["focus"]
data=[]
for key, note in [
    ("V1_OBJ_6","Khi đủ 3 giây, mật độ cao nhất 11/25, cần 19/25."),
    ("V3_OBJ_16","Chỉ tích lũy 2,625 giây. Có 38 lượt có hộp gần nhưng vết mất dấu."),
    ("V3_OBJ_17","Tích lũy tối đa 0,875 giây. Chỉ 8 hộp gần đạt điểm 0,22."),
    ("T11","Cả ba điểm đáy ở trong ROI khi thấy thật. Chưa xác định được chân đế.")]:
    v=focus[key]
    observed=next(r for r in base if r["object_id"]==("UNMATCHED_videotest6_T11" if key=="T11" else key))
    assert observed["total_detections"]==v["seen"]
    data.append([key if key!="T11" else "Video 6, T11","FP" if key=="T11" else "FN",v["nearby"],v["seen"],note])
table("Ba biển bỏ sót và một cảnh báo không ghép được nhãn",
      "Đối tượng|Lỗi|Hộp gần|Thấy thật|Điều quan sát được",data,[19,7,10,10,54],
      "Trích 320 lượt từ trace.csv mục 22.3 cho bốn trường hợp còn lại. Đối chiếu t11.csv mục 22.4.4 và video_gt_v1.focus mục 22.4.5.",left=(0,1,4))
para("“Hộp gần” đếm lượt có hộp trước ByteTrack đạt IoU từ 0,30 với vùng tham chiếu. “Thấy thật” đếm theo mã vết, loại hộp tạm. Một hộp gần có thể thuộc biển kế bên. Cần xem toàn cảnh trước khi kết luận, đặc biệt với T11. Giữ cấu hình hiện tại để hỗ trợ người duyệt. Sáu clip chưa đủ để ước lượng số báo thừa trên mỗi camera mỗi ngày.")
assert len(tables)==14
save()
