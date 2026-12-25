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
doc.core_properties.title="Chọn cấu hình laptop • 26.6.11"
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


from tables import tables
import csv
s.page_width=Inches(8.27)
s.page_height=Inches(11.69)
s.left_margin=s.right_margin=Inches(.885)
s.top_margin=s.bottom_margin=Inches(.9)
def read(f):return json.loads((D/f).read_bytes())
with (D/'events.csv').open(encoding='utf-8-sig') as stream:
    tabs=tables(read('results.json'),read('sensitivity.json'),read('fixed_scenes.json'),list(csv.DictReader(stream)))
def show(i):table(*tabs[i-1])
txt("Lựa chọn cấu hình cho bản demo trên laptop",style="Title")
txt("Giữ YOLO26n v13_clean đang chạy, xử lý toàn khung, kiểm tra đa giác vỉa hè và tự chuyển từ 640 lên 960 px. Với nguồn 24 FPS, bỏ qua hai khung giữa hai lần suy luận. Cấu hình này đã có sẵn trong dự án.")
heading("1. Cảnh báo trên video có nhãn")
txt("Hai phiên bản dùng cùng bộ bám vết, đa giác và ngưỡng xác nhận. Demo chỉ trọng số hiện hành. B_26n là YOLO26n huấn luyện trên v14_final ở 960 px. Sáu clip mô phỏng dài tổng cộng 60 giây, có 43 biển cần cảnh báo và 2 biển bình thường.")
show(1)
note("P là Precision, R là Recall. TP nhỏ đếm số biển đúng trong 9 biển có cạnh ngắn dưới 16 px khi quy cạnh dài ảnh về 640 px. Mỗi cấu hình sử dụng 480 lượt suy luận trên sáu clip.")
txt("Toàn khung, Demo nhận đúng thêm 5 biển so với B_26n và có 1 cảnh báo dư ở video 6. Với hệ thống hỗ trợ người duyệt, ưu tiên giữ khả năng phát hiện và chuyển cảnh báo dư sang bước kiểm tra của người dùng.")
txt("Cắt ROI giúp B_26n đạt 38 TP. Với Demo, F1 giữ nguyên nhưng số biển nhỏ đúng giảm từ 8 xuống 7 và cảnh báo dư chuyển sang video 5. Vì vậy, chỉ bật cắt ROI khi đã kiểm tra trên góc camera cụ thể.")
heading("2. Chọn nhịp xử lý và cỡ đầu vào")
show(2)
note("Dấu gạch biểu thị chưa chạy cấu hình đó trên bảy cảnh. Nhịp 8 Hz tương ứng bỏ 2 khung và 2 Hz tương ứng bỏ 11 khung ở nguồn 24 FPS. Bảy cảnh dùng mốc tham chiếu riêng.")
txt("Chạy cố định 640 px cho cùng F1 trên sáu clip ở cả bốn tổ hợp. Trên bảy cảnh hồi quy, Demo toàn khung chỉ đạt 15/16 khi cố định 640. Cho phép chuyển sang 960 giúp xác nhận thêm biển đỏ phía xa 01.7 tại khung 94.")
note("Nguồn • video.csv, objects.csv, stress.csv và fixed_scenes.json của mục 26.6.11.")
heading("3. Phát hiện trên ảnh xác thực",True)
txt("Hai mô hình được chạy lại trên cùng 137 ảnh và 395 biển. mAP50–95 tính theo % bằng COCOeval. F1 sử dụng ngưỡng điểm 0,25 và ghép một-một ở IoU từ 0,50. Các phép đo ảnh và video có đơn vị đánh giá khác nhau.")
show(3)
note("P50 là trung vị thời gian tiền xử lý, chạy ONNX và giải mã kết quả, loại thời gian đọc ảnh. Máy i5-10300H, bốn luồng nội bộ, batch 1. Mỗi cỡ làm nóng 20 ảnh rồi đo xen kẽ trên 137 ảnh.")
txt("Ở 640 px, Demo phát hiện thêm 10 biển nhỏ và giảm 20 hộp sai. Ở 960 px, lợi thế về biển nhỏ là 12 biển. B_26n có trung vị thấp hơn khoảng 2–3 ms trong lần đo này. Các phép đo ngắn có thể chịu ảnh hưởng của tải nền.")
heading("4. Ảnh xác thực có thể cùng nguồn với ảnh cũ")
txt("Không ảnh nào trong 137 ảnh xác thực trùng mã SHA-256 với tệp ảnh train của v13_clean. Tuy nhiên, các ảnh khác nhau có thể cùng cảnh. Đối chiếu mã băm tệp train với bảng nhóm nguồn ước tính của dự án cho thấy 34 ảnh xác thực thuộc 20 nhóm có liên hệ.")
show(4)
note("Sau khi loại 34 ảnh khỏi phép tính, còn 53 nhóm nguồn, 103 ảnh, 272 biển và 75 biển nhỏ. Các tệp dữ liệu gốc được giữ nguyên.")
txt("Trên phần còn lại, Demo vẫn đạt mAP50–95 và F1 cao hơn ở cả hai cỡ. Đây là kiểm tra độ nhạy bổ sung. Việc ghép nhóm chỉ bao phủ các ảnh có thể truy vết trong bảng nguồn, chưa bảo đảm độc lập hoàn toàn với dữ liệu cũ.")
txt("Kết quả trên ảnh xác thực và sáu clip đã dùng trong phát triển chỉ hỗ trợ quyết định tạm thời cho laptop. Để kết luận về khả năng tổng quát hóa, cần dữ liệu từ camera chưa tham gia quá trình phát triển.")
note("Nguồn • images.csv, sensitivity.json, bảng nhóm nguồn của đợt kiểm toán v13_7 và tệp dự đoán lưu trong traces.zip.")
heading("5. Xe tải che biển và kiểm tra hồ sơ",True)
txt("Trong cảnh 03, xe tải đi qua trước biển cam Sửa xe. Mỗi tổ hợp chạy một lần ở nhịp lấy mẫu 8 Hz bằng chế độ giám sát không giao diện, với cơ sở dữ liệu SQLite và thư mục ảnh riêng. Thời điểm được tính trên trục thời gian của video.")
show(5)
note("Khung xác nhận và thời điểm chỉ tính cho biển cam 03.1. Hai cột cuối đếm hồ sơ và ảnh của toàn cảnh. Mỗi hồ sơ có ảnh gốc, ảnh cắt và ảnh chú thích.")
txt("Ở cả hai chế độ, Demo xác nhận biển cam tại giây 3,0. B_26n xác nhận tại giây 8,5. Khi xử lý toàn khung, B_26n còn thiếu biển 03.4. Các hồ sơ lưu được đều ghép với vị trí biển tham chiếu. Không ghi nhận hồ sơ gán nhầm cho xe trong bốn lần chạy.")
txt("Bốn phiên tạo 15 hồ sơ lặp theo cấu hình và 45 ảnh. Mỗi ảnh đọc được và khớp mã băm trong cơ sở dữ liệu. Cả bốn cơ sở dữ liệu đều qua kiểm tra toàn vẹn. Kết quả này chưa loại trừ hiện tượng xuất hiện hộp phát hiện tạm thời trên xe.")
heading("6. Cấu hình được giữ lại")
txt("Dùng tệp ONNX hiện hành, suy luận CPU ở 640 px và cho phép xác nhận ở 960 px. Giữ xác nhận 3 giây và kiểm tra vị trí trong đa giác. Mặc định xử lý toàn khung, bỏ qua 2 khung giữa các lượt suy luận.")
txt("Khi thử B_26n, chỉ chỉ định trọng số cho phiên thử và cách ly hồ sơ. Để quay lại, dừng phiên thử và mở bản demo bằng cấu hình hiện hành. Tài liệu đi kèm có lệnh kiểm tra mã băm và hướng dẫn chạy riêng.")
heading("7. Giới hạn của quyết định")
txt("Bản demo nằm ngoài nhóm ứng viên đăng ký ở mục 26.3. Phép so sánh bổ sung này không thay đổi bảng xếp hạng của nhóm B. Chưa chọn mô hình triển khai Pi 4, chưa đo trên phần cứng đó và chưa dùng 153 ảnh kiểm thử cho quyết định này.")
note("Nguồn • events.csv, anchors.csv và các phiên giám sát lưu trong results.json. Dữ liệu video do AI tạo, nhãn v1.1 đã được người dùng duyệt.")
doc.save(D/'Cau_hinh_laptop.docx')
