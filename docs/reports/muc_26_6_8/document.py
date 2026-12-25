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
data=json.loads((D/"evidence.json").read_text("utf8"))
models=data["models"]
names=list(models)
def model(k):
    return "YOLO"+k[2:]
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
doc.core_properties.title="Đánh giá và lựa chọn mô hình phát hiện biển quảng cáo"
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

txt("Đánh giá và lựa chọn mô hình phát hiện biển",style="Title")
txt("YOLO12n đạt F1 cảnh báo cao nhất trên sáu video mô phỏng khi xử lý toàn khung. YOLO26n có độ trễ phát hiện thấp nhất trên CPU máy tính. Hai kết quả này là cơ sở để ưu tiên đo hai mô hình trên Raspberry Pi 4 trước khi quyết định triển khai.")
heading("1. Huấn luyện và đánh giá trên ảnh")
txt("Bốn mô hình dùng cùng bộ v14_final, gồm 1.030 ảnh huấn luyện, 137 ảnh xác thực và 153 ảnh kiểm thử dành cho lần đánh giá cuối. Mỗi mô hình được huấn luyện một lần trên Tesla T4 ở cỡ 960, batch 8, với AdamW và hạt giống ngẫu nhiên 42.")
tr=[]
im=[]
for k,m in models.items():
    t=m["train"]
    tr.append([model(k),t["epochs"],t["best"],f(t["minutes"]),f(t["peak_MiB"],0),f(m["detector"]["640"]["onnx_mib"])])
    a,b=[m["images"][s] for s in ("640","960")]
    im.append([model(k),pct(a["ap"]),pct(b["ap"]),a["small_tp"]+"/89",b["small_tp"]+"/89",pct(b["f1"])])
table("Bảng 1. Chi phí huấn luyện và kích thước mô hình",["Mô hình","Epoch đã chạy","Epoch tốt nhất","Thời gian (phút)","VRAM đỉnh (MiB)","ONNX (MiB)"],tr,[1.1,1,1,1.1,1.15,.95])
note("Nguồn dữ liệu của bảng 1 và 2 là runs_B.csv và onnx_cpu.csv, mục 26.6.3.")
table("Bảng 2. Kết quả ONNX trên 137 ảnh xác thực có 395 biển",["Mô hình","mAP¹ 640 (%)","mAP¹ 960 (%)","Biển nhỏ đúng 640","Biển nhỏ đúng 960","F1 ảnh 960 (%)"],im,[1.07,1,1,1.16,1.16,1.02])
note("¹ mAP50–95 theo COCOeval cho một lớp. F1 và số biển nhỏ đúng dùng ngưỡng điểm 0,25 và IoU 0,50. Có 89 biển có cạnh ngắn dưới 16 px khi quy về cỡ 640.")
txt("Ở cỡ 960, YOLO26n đạt mAP50–95 cao hơn YOLO11n khoảng 0,09 điểm phần trăm, nhưng phát hiện đúng ít hơn 9 biển nhỏ. Nếu mục tiêu là tìm biển nhỏ ở xa, YOLO11n là ứng viên cần giữ lại để so sánh.")
txt("Ở cỡ 640, chênh lệch mAP50–95 giữa YOLO26n và YOLOv8n là 1,10 điểm phần trăm. Khoảng tin cậy 95% từ 2.000 lần lấy mẫu lại theo 73 nhóm nguồn là [−1,18 đến 3,53] điểm phần trăm. Khoảng này chứa 0 nên chưa đủ căn cứ kết luận YOLO26n vượt trội so với YOLOv8n.")
note("Nguồn đối chiếu là ci95_B.csv, mục 26.6.4. Khoảng tin cậy này chỉ áp dụng cho ảnh ở cỡ 640.")

heading("2. Chất lượng cảnh báo trên video",True)
txt("Sáu video do AI tạo có tổng thời lượng 60 giây. Bộ nhãn v1.1 gồm 43 biển cần cảnh báo và 2 biển không cần cảnh báo. Hệ thống ghép một đối tượng với tối đa một vết theo dõi và tính cảnh báo xác nhận dư là FP. F1 gộp bằng 2TP/(2TP + FP + FN).")
txt("Phép đo chính xử lý toàn khung và kiểm tra vùng vỉa hè đã vẽ. Mỗi giây video có hai lần suy luận. Cấu hình dùng cỡ cơ sở 640, tự chuyển sang 960 khi cần và yêu cầu tối thiểu 3 giây quan sát để xác nhận.")
rows=[]
roi=[]
for k,m in models.items():
    v=m["video"]["full"]
    rows.append([model(k),v["tp"],v["fp"],v["fn"],pct(v["precision"]),pct(v["recall"]),pct(v["f1"])])
    b=m["video"]["crop"]
    roi.append([model(k),b["tp"],b["fp"],b["fn"],pct(b["f1"]),f((float(b["f1"])-float(v["f1"]))*100),m["regression"]["full"]["inside_hit"]+"/16",m["regression"]["crop"]["inside_hit"]+"/16"])
table("Bảng 3. Cảnh báo toàn khung trên sáu video có nhãn",["Mô hình","TP","FP","FN","Precision (%)","Recall (%)","F1 (%)"],rows,[1.13,.55,.55,.55,1.36,1.2,.91])
note("Nguồn dữ liệu là video_B.csv và objects.csv, mục 26.6.5. Cả bốn mô hình đều có 2 TN.")
txt("YOLO12n và YOLO26n cùng xác nhận đúng 35 biển và cùng bỏ sót 7 biển. Khác biệt duy nhất là biển vàng xa bên phải trong video 6 (V6_OBJ_5), được YOLO12n xác nhận. F1 chênh 1,40 điểm phần trăm trên bộ video này. Số mẫu còn quá ít để suy rộng ra camera ngoài thực địa.")
table("Bảng 4. Ảnh hưởng của cắt ROI và kết quả trên bộ cảnh hồi quy riêng",["Mô hình","TP","FP","FN","F1 cắt (%)","ΔF1 (đpt)","Hồi quy toàn khung","Hồi quy cắt ROI"],roi,[1.04,.47,.47,.47,.8,.83,1.19,1])
note("TP, FP, FN và ΔF1 tính trên sáu video. ΔF1 là mức thay đổi theo điểm phần trăm so với bảng 3. Hai cột cuối đếm số biển có cảnh báo trên 16 vị trí trong bảy cảnh khác. Nguồn là video_B.csv, regression.csv và truck.csv, mục 26.6.5.")
txt("Cắt ROI có đệm 8% giúp YOLO26n xác nhận thêm 3 biển và phát sinh 1 cảnh báo dư. YOLO11n có thêm 2 cảnh báo dư. Đây là phép thử bổ sung. Giao thức giữ F1 toàn khung làm chỉ số chính cho cả bốn mô hình.")
txt("Trong cảnh xe tải che biển, cả bốn mô hình đều có lúc đặt hộp phát hiện lên xe. Không trường hợp nào tạo cảnh báo xác nhận nhầm xe trong hai chế độ ROI. Kết quả này chỉ phản ánh cảnh đã thử.")

heading("3. Hiệu năng CPU và điều kiện lựa chọn",True)
txt("Phép đo trên Intel Core i5-10300H dùng ONNX Runtime CPU, 4 luồng nội bộ, batch 1. Sau 20 lượt làm nóng, mỗi cấu hình chạy 3 vòng trên 137 ảnh. Thời gian tính từ chuẩn bị ảnh đến hết hậu xử lý, loại thời gian đọc ảnh từ ổ đĩa.")
a=[];b=[]
for k,m in models.items():
    l,h=[m["detector"][s] for s in ("640","960")]
    a.append([model(k)]+[f(r[z]) for r in [l,h] for z in ("total_ms_p50","total_ms_p95","detector_fps")])
    v=m["pipeline"]["full"]
    b.append([model(k),f(v["p50_ms"]),f(v["p95_ms"]),f(v["cpu_pc"],1),f(v["rss_max_mib"],1),f(m["startup_ms"]["before"]),f(m["startup_ms"]["after"])])
table("Bảng 5. Độ trễ và thông lượng phát hiện trên ảnh",["Mô hình","P50 640 (ms)","P95 640 (ms)","Ảnh/s 640","P50 960 (ms)","P95 960 (ms)","Ảnh/s 960"],a,[1.09,.88,.88,.77,.88,.88,.77])
note("P50 là trung vị, P95 là phân vị 95. Nguồn dữ liệu là detector.csv, mục 26.6.6.")
table("Bảng 6. Xử lý video toàn khung và thời gian khởi động tracker",["Mô hình","P50 (ms)","P95 (ms)","CPU (%)","RSS (MiB)","Khởi động trước (ms)","Khởi động sau (ms)"],b,[1.06,.72,.8,.7,.8,1.15,1.15])
note("P50, P95, CPU tiến trình và RSS lớn nhất lấy mẫu trên videotesst2.mp4 trước bản vá, mục 26.6.6, pipeline.csv. Hai cột cuối lấy trung vị 3 lượt dựng tracker cộng lần track đầu, mục 26.6.7, comparison.csv.")
txt("YOLO26n có trung vị thấp nhất trên video, còn YOLOv8n có P95 thấp nhất. Khi bỏ phiên ONNX tạm dùng để đọc tên lớp, thời gian khởi động YOLO26n giảm 41,67%. Kết quả đối chiếu 104 lượt phát lại khớp với 2.048 bước xử lý cũ. Phép đo này chưa chứng minh tăng tốc độ xử lý liên tục.")
heading("Kết luận lựa chọn")
txt("Theo giao thức 26.3, các mô hình phải đạt điều kiện triển khai trước khi xếp theo F1 toàn khung. Nếu cả bốn mô hình nhóm B cùng đạt trên Pi 4 và xét riêng nhóm này, YOLO12n sẽ đứng đầu. YOLO26n là ứng viên ưu tiên đo hiệu năng nhờ độ trễ thấp và tệp ONNX nhỏ nhất.")
txt("Chưa có đủ kết quả trên Pi 4 hoặc hai lượt đối chứng 320 của YOLO26n và SSDLite. Vì vậy, chưa chốt mô hình triển khai, chưa kết luận YOLO tốt hơn SSDLite và tiếp tục giữ riêng tập kiểm thử.")
note("Quy tắc lựa chọn nằm tại mục 26.3, phần 6. Kết quả áp dụng được lưu trong selection.json, mục 26.6.8.")
doc.save(D/"Lua_chon_mo_hinh.docx")
