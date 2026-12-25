"""Editable thesis tables from the verified development snapshot."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as VA
import json

D=Path(__file__).resolve().parent
def f(x,n=2):
    return f"{float(x):.{n}f}".replace(".",",")
def pct(x):
    return f(100*float(x))
def el(n,**kw):
    node=OxmlElement('w:'+n)
    for k,v in kw.items():
        node.set(qn('w:'+k),str(v))
    return node

doc=Document()
doc.core_properties.title="Đối chứng YOLO26n và SSDLite ở 320 × 320"
doc.core_properties.author="DATN20224083"
s=doc.sections[0]
s.page_height=Inches(11)
s.page_width=Inches(8.5)
s.top_margin=s.bottom_margin=s.left_margin=s.right_margin=Inches(1)
for name in ("Normal","Title","Heading 1","Heading 2","Caption","Header","Footer"):
    style=doc.styles[name]
    style.font.name="Times New Roman"
    style.font.size=Pt({"Title":18,"Heading 1":15,"Heading 2":13,"Caption":11,"Header":10,"Footer":10}.get(name,12))
    style.font.bold=name in ("Title","Heading 1","Heading 2")
    style.font.italic=name=="Caption"
    style.font.color.rgb=RGBColor.from_string("000000")
    fonts=style.element.get_or_add_rPr().rFonts
    for k in list(fonts.attrib):
        if "theme" in k.lower():del fonts.attrib[k]
    fonts.set(qn("w:eastAsia"),"Times New Roman")
    fmt=style.paragraph_format
    fmt.space_before=Pt(0)
    fmt.space_after=Pt(6)
    fmt.line_spacing=1.1
    pr=style.element.get_or_add_pPr()
    for key in ("pBdr",):
        for t in pr.findall(qn("w:"+key)):pr.remove(t)
def txt(text,bold=False,style=None):
    p=doc.add_paragraph(style=style)
    if bold:
        p.add_run(bold).bold=True
        p.add_run(text)
    else:p.add_run(text)
    return p
def heading(title,new=False):
    p=txt(title,style="Heading 1")
    if new:p.paragraph_format.page_break_before=True
    else:p.paragraph_format.space_before=Pt(9)
def note(text):
    p=txt(text)
    p.paragraph_format.space_before=Pt(3)
    for r in p.runs:
        r.font.size=Pt(10)
        r.font.italic=True
        r.font.color.rgb=RGBColor.from_string("394852")
def table(title,head,rows,widths):
    caption=txt(title,style="Caption")
    caption.alignment=A.CENTER
    caption.paragraph_format.space_before=Pt(5)
    caption.paragraph_format.keep_with_next=True
    tb=doc.add_table(rows=0,cols=len(head))
    tb.autofit=False
    pr=tb._tbl.tblPr
    borders=el("tblBorders")
    for side in ("left","right","top","bottom","insideH","insideV"):
        borders.append(el(side,val="single",sz=5,color="CBD3D8"))
    pr.append(borders)
    margins=el("tblCellMar")
    for side in ("top","bottom","left","right"):
        margins.append(el(side,w=70 if side in ("top","bottom") else 80,type="dxa"))
    pr.append(margins)
    widths=[Inches(6.5*w/sum(widths)) for w in widths]
    for col,w in zip(tb.columns,widths):
        col.width=w
    for i,line in enumerate([head]+rows):
        row=tb.add_row()
        rp=row._tr.get_or_add_trPr()
        rp.append(el("cantSplit"))
        if not i:rp.append(el("tblHeader"))
        for j,(cell,v) in enumerate(zip(row.cells,line)):
            cell.width=widths[j]
            cell.vertical_alignment=VA.CENTER
            if i%2==0:
                cell._tc.get_or_add_tcPr().append(el("shd",fill="E0E8EC" if not i else "F5F7F8"))
            p=cell.paragraphs[0]
            p.alignment=A.LEFT if not j else A.RIGHT
            fmt=p.paragraph_format
            fmt.space_before=fmt.space_after=Pt(0)
            fmt.line_spacing=1.05
            fmt.keep_with_next=i==0
            r=p.add_run(str(v))
            r.bold=i==0
            r.font.size=Pt(10.5 if not i else 11)
h=s.header.paragraphs[0]
r=h.add_run("DATN20224083     /     Hệ thống giám sát vỉa hè bằng camera cố định")
r.font.color.rgb=RGBColor.from_string("4C5B65")
foot=s.footer.paragraphs[0]
foot.alignment=A.CENTER
foot._p.append(el("fldSimple",instr="PAGE"))

import csv
def read(name):
    return json.loads((D/name).read_bytes())
def rows(name):
    with (D/name).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))
runs={r['run']:r for r in rows('runs.csv')}
a={r['run']:r for r in rows('valid_A.csv') if r['backend']=='onnx'}
ci=read('bootstrap_320_onnx.json')
tim=read('timing_320.json')['models']
models={'A_26n':'YOLO26n','A_ssdlite':'SSDLite'}
def pair(k,t,d):
    return a[k][t]+'/'+a[k][d]
txt("Đối chứng YOLO26n và SSDLite ở 320 × 320",style="Title")
txt("Trên 137 ảnh xác thực, YOLO26n phát hiện đúng nhiều hơn 85 biển và tạo ít hơn 17 dự đoán sai so với SSDLite320 MobileNetV3-Large. SSDLite có độ trễ trung vị thấp hơn 0,85 ms trên CPU máy tính.")
heading("1. Thiết kế đối chứng")
txt("Hai mô hình cùng học trên 1.030 ảnh của bộ v14_final với đầu vào 320 × 320, trọng số khởi tạo từ COCO, AdamW, batch 8 và seed 42. Ảnh được giữ tỷ lệ, đệm biên và chỉ lật ngang ngẫu nhiên khi huấn luyện. Giới hạn là 100 epoch. Quá trình học dừng sau 25 epoch liên tiếp không cải thiện.")
table("Bảng 1. Nhật ký huấn luyện nhóm A trên GPU Tesla T4",
      ["Mô hình","Epoch cuối","Epoch tốt nhất","Bước tối ưu","Định dạng"],
      [[name,*[runs[k][t] for t in ('epoch','best_epoch','steps')],"ONNX FP32"] for k,name in models.items()],[1.2,1,1.3,1.15,1.2])
note("Mỗi mô hình chạy một lần. YOLO26n dùng trung bình trượt trọng số (EMA). SSDLite đánh giá trực tiếp trọng số sau mỗi epoch. Hàm mất mát và cách chọn checkpoint cũng khác nhau.")
heading("2. Kết quả phát hiện trên ảnh xác thực")
txt("Bộ chấm chung tính mAP theo COCOeval. Để tính Precision, Recall và F1, mỗi dự đoán có điểm từ 0,25 được ghép tối đa một lần với nhãn cùng ảnh ở IoU từ 0,50. Tập xác thực có 395 biển và 9 ảnh không chứa biển thuộc phạm vi nghiên cứu.")
table("Bảng 2. Chất lượng phát hiện của hai mô hình ONNX (đơn vị %)",
      ["Mô hình","mAP50–95","mAP50","Precision","Recall","F1"],
      [[name,*[pct(a[k][t]) for t in ('ap','ap50','precision','recall','f1')]] for k,name in models.items()],[1.25,1.15,1,1,1,0.8])
table("Bảng 3. Phân tích lỗi ở ngưỡng điểm 0,25",
      ["Mô hình","TP","FP","FN","Biển nhỏ tìm thấy","Ảnh âm có FP"],
      [[name,*[a[k][t] for t in ('tp','fp','fn')],pair(k,'small_tp','small_gt'),pair(k,'negative_fp_images','negative_images')] for k,name in models.items()],[1.15,.58,.55,.58,1.85,1.4])
note("Biển nhỏ có cạnh ngắn dưới 16 px sau khi quy cạnh dài của ảnh về 640 px. FP đếm hộp dự đoán sai. Cột cuối đếm ảnh âm có ít nhất một hộp sai.")
txt("YOLO26n vẫn bỏ sót 70 trong số 89 biển nhỏ. Kết quả này cho thấy hạn chế của cấu hình 320 px khi mục tiêu ở xa. F1 trong bảng 2 đo phát hiện trên ảnh, còn F1 cảnh báo video cần được đo riêng sau khi bám vết và kiểm tra vùng vỉa hè.")
heading("3. Độ tin cậy của chênh lệch",True)
txt("Các ảnh cùng nguồn có thể giống nhau. Vì vậy, mỗi lần lấy mẫu lại chọn 73 nhóm nguồn có hoàn lại và giữ tất cả ảnh thuộc mỗi nhóm. Hai mô hình được chấm trên cùng mẫu ở từng lần lặp. Khoảng 95% dùng phân vị 2,5% và 97,5% của 2.000 chênh lệch ghép cặp.")
cr=[]
for t,name in [('ap','mAP50–95'),('small_recall','Recall biển nhỏ')]:
    r=ci['metrics'][t]
    cr.append([name,pct(a['A_ssdlite'][t]),pct(a['A_26n'][t]),pct(r['delta']),"["+pct(r['ci95'][0])+" đến "+pct(r['ci95'][1])+"]"])
table("Bảng 4. Chênh lệch theo thứ tự SSDLite trừ YOLO26n",
      ["Chỉ số","SSD (%)","YOLO (%)","Hiệu","Khoảng 95%"],cr,[1.5,1,1.1,.8,2.05])
note("Hiệu và hai cận tính bằng điểm phần trăm từ số chưa làm tròn. Cả hai chỉ số có đủ 2.000 lần lấy mẫu hợp lệ. SSD và YOLO lần lượt chỉ SSDLite và YOLO26n.")
txt("Cả hai khoảng đều nằm dưới 0, ủng hộ YOLO26n trên bộ xác thực này. Kết quả phản ánh sự thay đổi khi lấy mẫu theo nguồn ảnh. Mỗi mô hình chỉ có một lần huấn luyện nên chưa đánh giá được biến thiên giữa các seed.")
heading("4. Độ trễ suy luận và lựa chọn mô hình")
txt("Hai mô hình chạy xen kẽ trên Intel Core i5-10300H với ONNX Runtime CPU 1.30.0, hai luồng nội bộ và batch 1. Mỗi mô hình chạy làm nóng 10 lần rồi đo trên 137 ảnh. Thời gian chỉ bao gồm lệnh suy luận và các phép toán bên trong đồ thị ONNX.")
table("Bảng 5. Độ trễ trên CPU máy tính và kích thước tệp ONNX",
      ["Mô hình","Số lượt","Trung vị (ms)","P95 (ms)","Tệp (MiB)"],
      [[name,tim[k]['n'],f(tim[k]['median_ms']),f(tim[k]['p95_ms']),f(tim[k]['bytes']/1048576)] for k,name in models.items()],[1.3,1,1.4,1.1,1.05])
note("Phép đo loại thời gian đọc ảnh, tiền xử lý, giải mã bên ngoài đồ thị, bám vết và lưu hồ sơ. Kết quả trên Raspberry Pi 4 còn thiếu.")
txt("Đồ án ưu tiên khảo sát tiếp họ YOLO vì khả năng phát hiện tốt hơn trong phép đối chứng này. SSDLite có tệp nhỏ hơn và suy luận nhanh hơn trong lần đo trên laptop. Bằng chứng hiện tại chưa đủ để chọn mô hình triển khai trên thiết bị biên.")
txt("Lượt YOLO26n nhóm A dùng 320 px. Nhóm B huấn luyện ở 960 px với cách tăng cường ảnh khác. So sánh hai nhóm chưa tách được ảnh hưởng riêng của độ phân giải.")
note("Nguồn số liệu của mục 26.6.9 gồm runs.csv, valid_A.csv, bootstrap_320_onnx.json và timing_320.json. Tập kiểm thử 153 ảnh được giữ riêng.")
doc.save(D/'Doi_chung_320.docx')
