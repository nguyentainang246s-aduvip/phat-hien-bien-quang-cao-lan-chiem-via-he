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
doc.core_properties.title="Kết quả thực nghiệm phát hiện biển trên vỉa hè"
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
    if style is None and len(doc.tables)>0:p.paragraph_format.space_before=Pt(3)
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
    caption.paragraph_format.space_after=Pt(4)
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


from tables import build
tabs=build(json.loads((D/'summary.json').read_bytes()))
def show(i):table(*tabs[i-1])
s.page_width=Inches(8.27)
s.page_height=Inches(11.69)
s.left_margin=s.right_margin=Inches(.885)
s.top_margin=s.bottom_margin=Inches(.9)
doc.styles['Normal'].paragraph_format.line_spacing=1.08
txt("Phát hiện biển quảng cáo trên vỉa hè",style="Title")
txt("Kết quả thực nghiệm trước khi chọn mô hình triển khai",style="Heading 1")
txt("YOLO12n đạt F1 cảnh báo toàn khung cao nhất trên sáu video mô phỏng. YOLO26n dẫn đầu về mAP50–95 và tốc độ phát hiện trên ảnh ở cả hai cỡ đánh giá của nhóm B. Hai mô hình chỉ chênh nhau một biển trên sáu clip. Chưa có số đo trên Raspberry Pi 4.")
heading("1. Dữ liệu và thiết kế thí nghiệm")
txt("Bộ v14_final gồm 1.030 ảnh huấn luyện, 137 ảnh xác thực và 153 ảnh kiểm thử. Phần này chỉ báo cáo kết quả phát triển. Mỗi lượt dùng trọng số khởi tạo từ COCO, AdamW, seed 42 và tối đa 100 epoch. Cả sáu lượt dừng sau 25 epoch không cải thiện.")
show(1)
note("Cột “Tốt nhất” ghi epoch được chọn theo tiêu chí của từng quy trình. Hai lượt YOLO26n có trọng số sau huấn luyện khác nhau. Nhóm B thay đổi cả cỡ ảnh lẫn phép tăng cường dữ liệu.")
heading("2. Đối chứng YOLO26n với SSDLite320 MobileNetV3-Large")
show(2)
note("mAP50–95 tính theo %. P50 là trung vị thời gian chạy đồ thị ONNX trên CPU i5-10300H, hai luồng nội bộ. Mỗi mô hình chạy 10 lần làm nóng và 137 lần đo xen kẽ.")
txt("YOLO26n phát hiện đúng nhiều hơn 85 biển, có ít hơn 17 hộp sai và tốn thêm 0,85 ms ở trung vị. Với hiệu YOLO26n trừ SSDLite, khoảng 95% của chênh lệch mAP50–95 là 14,14 đến 20,99 điểm phần trăm. Khoảng tương ứng của Recall biển nhỏ là 7,21 đến 28,40 điểm phần trăm.")
txt("Kết quả ủng hộ việc tiếp tục khảo sát họ YOLO. Khác biệt về hàm mất mát, trung bình trượt trọng số và cách chọn checkpoint giới hạn kết luận ở hai quy trình đã thử.")
note("Nguồn • Giao thức 26.3 và dữ liệu mục 26.6.9 gồm runs.csv, valid_A.csv, timing_320.json và bootstrap_320_onnx.json. Bảng được đánh số riêng trong phụ lục.")
heading("3. Phát hiện trên ảnh của bốn mô hình YOLO",True)
txt("Nhóm B được huấn luyện ở cỡ 960 px. Mỗi tệp ONNX được chấm ở 640 và 960 px trên cùng 395 biển. mAP dùng COCOeval. Precision (P), Recall (R) và F1 dùng điểm từ 0,25 và ghép một-một ở IoU từ 0,50. Các tỷ lệ ở bảng 3 và 4 tính theo %.")
show(3)
show(4)
note("¹ Số ảnh âm có ít nhất một hộp sai trên 9 ảnh âm. TP nhỏ đếm biển có cạnh ngắn dưới 16 px khi quy cạnh dài ảnh về 640 px. Mẫu số 89 giữ nguyên ở cả hai cỡ.")
txt("Ở 960 px, YOLO26n đạt mAP50–95 cao hơn YOLO11n khoảng 0,09 điểm phần trăm. YOLO11n phát hiện đúng nhiều hơn 9 biển nhỏ và đạt F1 cao nhất. Chỉ số mAP và tỷ lệ phát hiện ở một ngưỡng cụ thể trả lời hai câu hỏi khác nhau.")
show(5)
note("Đơn vị là điểm phần trăm. Bootstrap ghép cặp lấy lại 73 nhóm nguồn có hoàn lại, 2.000 lần, seed 42. Mỗi khoảng dùng hai phân vị 2,5% và 97,5% cho từng cặp.")
txt("Chỉ hai cặp mAP có khoảng 95% nằm hẳn về một phía của 0. Cả sáu khoảng của Recall biển nhỏ đều chứa 0. Một seed huấn luyện chưa cho biết mức dao động giữa các lần học.")
note("Nguồn • valid_B.csv của mục 26.6.9 và ci95_B.csv của mục 26.6.4. Phân tích khoảng tin cậy nhóm B chỉ thực hiện ở cỡ cơ sở 640 px.")
heading("4. Cảnh báo trên sáu video có nhãn đối chiếu",True)
txt("Sáu video do AI tạo dài tổng cộng 60 giây. Bộ nhãn v1.1 có 43 biển cần cảnh báo và 2 biển bình thường. Với nguồn 24 FPS, hệ thống lấy một khung trong 12 khung. F1 được tính từ tổng số TP, FP và FN của cả bộ. Phép đo chính xử lý toàn khung.")
show(6)
show(7)
note("TP nhỏ tính trên 9 biển nhỏ trong video. Cột cuối đếm lượt suy luận theo cỡ đầu vào. Trung vị thời gian xác nhận trên các TP là 3,0 giây ở cả tám cấu hình. Thời gian này loại các biển bị bỏ sót.")
txt("Ở chế độ toàn khung, YOLO12n và YOLO26n có 35 TP và 7 FN chung. Chỉ YOLO12n phát hiện thêm biển vàng ở video 6 (V6_OBJ_5) trong cặp này. YOLOv8n có 36 TP như YOLO12n và thêm một cảnh báo dư ở video 2.")
heading("Độ nhạy của thứ hạng theo từng clip")
show(8)
txt("YOLO12n đứng đầu một mình ở 4/6 phép tính. Khi bỏ clip 2, YOLOv8n dẫn đầu. Khi bỏ clip 6, YOLO11n, YOLO12n và YOLO26n đồng hạng. Sáu phép tính dùng lại cùng dữ liệu và chỉ mô tả mức phụ thuộc vào thành phần mẫu.")
note("Nguồn • objects.csv và per_clip.csv của mục 26.6.5. Bảng 8 là phân tích bổ sung từ dự đoán đã lưu, không huấn luyện lại và không thay đổi tiêu chí lựa chọn.")
heading("5. Những biển thay đổi khi cắt ROI",True)
txt("Cùng một giá trị F1 có thể che khuất thay đổi ở từng biển. Bảng 9 ghép theo mã nhãn trong cùng video. “Tìm lại” đếm biển chuyển từ FN sang TP. “Mất đi” đếm chiều ngược lại. Cảnh báo dư được tính riêng.")
show(9)
txt("YOLO26n tìm lại hai biển ở video 6 cùng một biển ở mỗi video 3 và 4. Mô hình bỏ sót biển Bún hẹp ở video 5 và thêm một cảnh báo dư trong cùng clip. YOLO12n tìm lại một biển ở video 4 nhưng mất một biển ở video 6 nên F1 giữ nguyên.")
txt("Hai biển bị bỏ sót trong cả tám cấu hình là biển xanh phía sau ở video 1 (V1_OBJ_6) và biển trắng sau bảng bún ở video 4 (V4_OBJ_4). Cạnh ngắn tương ứng là 31 và 10,5 px ở cỡ tham chiếu 640. Chỉ biển thứ hai thuộc nhóm nhỏ.")
heading("6. Bảy cảnh hồi quy và tình huống che khuất")
txt("Bảy cảnh mô phỏng dùng 16 biển mục tiêu trong vùng, ghép theo mốc tham chiếu ở IoU từ 0,30. Phép kiểm tra này dùng quy tắc riêng nên các số đếm được trình bày tách biệt với sáu clip ở bảng 6 và 7.")
show(10)
note("¹ Hai số lần lượt ứng với toàn khung và cắt ROI. “Hộp trên xe” đếm hộp phát hiện ở vị trí xe đã rà. “Xác nhận xe” đếm trường hợp xe bị xác nhận nhầm thành biển.")
txt("Cả tám cấu hình đều sinh hộp trên xe tải. Không cấu hình nào xác nhận xe là biển. Hệ thống bắt lại biển cam Sửa xe ở khung 133 và giữ nguyên ID trước và sau che khuất. Với YOLO26n toàn khung, khoảng cách giữa hai quan sát thật của biển là 3,5 giây.")
txt("Trong mỗi cấu hình, một trong hai nhãn bình thường của bộ sáu clip không ghép được với đối tượng theo dõi. Cỡ mẫu này chưa đủ để suy ra tỷ lệ báo sai theo camera mỗi ngày hoặc hiệu quả trên CCTV thực địa.")
note("Nguồn • signs.csv và roi_changes.csv của mục 26.6.10, regression.csv và truck.csv của mục 26.6.5. Các vị trí cảnh báo dư được giữ theo nhãn đã khóa.")
heading("7. Hiệu năng CPU và giới hạn triển khai",True)
txt("Máy đo dùng Intel Core i5-10300H, ONNX Runtime 1.30.0 CPU, batch 1 và bốn luồng nội bộ. Mỗi cặp mô hình và cỡ ảnh chạy 20 lượt làm nóng, sau đó đo 3 vòng trên 137 ảnh. Bảng 11 trình bày kết quả của nhóm B.")
show(11)
note("¹ Mỗi ô ghi P50 / P95 theo ms trên 411 lượt. P50 là trung vị. P95 là phân vị thứ 95. Tốc độ ảnh tính từ thời gian trung bình. Số MiB thể hiện dung lượng tệp ONNX.")
txt("YOLO26n có trung vị thấp nhất ở cả hai cỡ. Khi tăng lên 960 px, trung vị tăng từ 46,07 lên 110,64 ms. Số biển nhỏ tìm thấy tăng từ 46 lên 64 trên 89 biển. Đây là lý do để khảo sát cơ chế tăng cỡ ảnh theo nhu cầu.")
show(12)
note("P50 và P95 dùng 57 bước AI sau khởi động của ba lượt chạy video 2 trước bản vá. RSS là mức bộ nhớ tiến trình lớn nhất quan sát được. Hai cột cuối là trung vị tổng thời gian dựng tracker và gọi bám vết lần đầu trước và sau bản vá.")
txt("YOLO26n có trung vị xử lý video thấp nhất. YOLOv8n có P95 thấp nhất và chỉ chạy 640 px trong 60 bước. YOLO26n có 3 bước ở 960 px. Sau bản vá, mỗi tracker mở một phiên ONNX thay vì hai. Dấu vết xử lý khớp ở 104 lượt chạy lại, gồm 2.048 bước.")
heading("8. Điều kiện còn thiếu trước khi chốt")
txt("Chưa có phép đo Raspberry Pi 4. Giao thức yêu cầu ba lượt 30 phút cho mỗi ứng viên trên thiết bị đích. SSDLite mới có kết quả ảnh và còn thiếu tích hợp với bộ bám vết, đánh giá video và kiểm tra cảnh xe.")
txt("Ở mốc này, chưa chọn mô hình triển khai. Bản demo giữ nguyên. Đợt huấn luyện này dành 153 ảnh kiểm thử cho bước đánh giá sau khi khóa cấu hình. Tập này kế thừa ảnh từng dùng trong nghiên cứu trước. Các chỉ số video mô phỏng chỉ mô tả những tình huống đã kiểm tra.")
note("Nguồn • detector.csv và pipeline.csv của mục 26.6.6, comparison.csv và replay.json của mục 26.6.7, selection.json của mục 26.6.9. Cần đo lại thông lượng nếu công bố tốc độ của phiên bản sau bản vá.")
doc.save(D/'Tong_hop_thuc_nghiem.docx')
