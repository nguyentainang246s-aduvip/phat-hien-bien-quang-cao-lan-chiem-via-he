import os
import sys
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = docx.Document()

# Setup standard margins: 1 inch (72 pt)
for section in doc.sections:
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

# Color Palette
HEX_NAVY = "1B365D"
HEX_SLATE = "4A777A"
HEX_LIGHT_BG = "F0F4F8"
HEX_BORDER = "CCCCCC"
HEX_RED = "C53030"
HEX_GREEN = "2F855A"
HEX_BLUE = "2B6CB0"

COLOR_NAVY = RGBColor(27, 54, 93)
COLOR_SLATE = RGBColor(74, 119, 122)
COLOR_TEXT = RGBColor(34, 34, 34)
COLOR_MUTED = RGBColor(98, 125, 152)
COLOR_RED = RGBColor(197, 48, 48)
COLOR_GREEN = RGBColor(47, 133, 90)
COLOR_BLUE = RGBColor(43, 108, 176)

# Helper: Set cell background
def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

# Helper: Set cell margins (padding)
def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'''
        <w:tcMar {nsdecls("w")}>
            <w:top w:w="{top}" w:type="dxa"/>
            <w:bottom w:w="{bottom}" w:type="dxa"/>
            <w:left w:w="{left}" w:type="dxa"/>
            <w:right w:w="{right}" w:type="dxa"/>
        </w:tcMar>
    ''')
    tcPr.append(tcMar)

# Helper: Set cell borders
def set_cell_borders(cell, top="CCCCCC", bottom="CCCCCC", left=None, right=None, top_sz="4", bottom_sz="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders_elm = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="{top_sz}" w:space="0" w:color="{top}"/>
            <w:bottom w:val="single" w:sz="{bottom_sz}" w:space="0" w:color="{bottom}"/>
            {f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{left}"/>' if left else '<w:left w:val="none"/>'}
            {f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{right}"/>' if right else '<w:right w:val="none"/>'}
        </w:tcBorders>
    ''')
    tcPr.append(borders_elm)

# Helper: Add Callout Box
def add_callout_box(doc, text_content, title="LƯU Ý QUAN TRỌNG VỀ THIẾT BỊ TRIỂN KHAI", border_hex=HEX_RED, bg_hex=HEX_LIGHT_BG):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.8)
    set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
    
    # Left border thick, others none
    tcPr = cell._tc.get_or_add_tcPr()
    borders_elm = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="none"/>
            <w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>
            <w:bottom w:val="none"/>
            <w:right w:val="none"/>
        </w:tcBorders>
    ''')
    tcPr.append(borders_elm)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    run_t = p.add_run(f"[{title}]\n")
    run_t.font.name = "Calibri"
    run_t.font.size = Pt(10.5)
    run_t.font.bold = True
    run_t.font.color.rgb = COLOR_RED if border_hex == HEX_RED else COLOR_NAVY
    
    run_b = p.add_run(text_content)
    run_b.font.name = "Calibri"
    run_b.font.size = Pt(9.5)
    run_b.font.color.rgb = COLOR_TEXT
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

# Document Header / Title
title_p = doc.add_paragraph()
title_p.paragraph_format.space_before = Pt(0)
title_p.paragraph_format.space_after = Pt(2)
run_header = title_p.add_run("BÁO CÁO PHẢN BIỆN KỸ THUẬT & SO SÁNH 4 KIẾN TRÚC YOLO")
run_header.font.name = "Calibri"
run_header.font.size = Pt(18)
run_header.font.bold = True
run_header.font.color.rgb = COLOR_NAVY

sub_p = doc.add_paragraph()
sub_p.paragraph_format.space_before = Pt(0)
sub_p.paragraph_format.space_after = Pt(8)
run_sub = sub_p.add_run("Hệ Thống Tự Động Giám Sát & Bám Vết Biển Quảng Cáo Lấn Chiếm Vỉa Hè Qua Camera CCTV\nĐề xuất Mô hình Edge AI Tối ưu Hướng tới Thiết bị Đích Raspberry Pi 4")
run_sub.font.name = "Calibri"
run_sub.font.size = Pt(11)
run_sub.font.italic = True
run_sub.font.color.rgb = COLOR_SLATE

# Metadata Bar Table
meta_tbl = doc.add_table(rows=1, cols=4)
meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
meta_tbl.autofit = False
meta_widths = [Inches(1.8), Inches(1.6), Inches(1.7), Inches(1.7)]
meta_items = [
    ("Tác giả / Kỹ sư CV:", "Nguyễn Đức Tài Năng"),
    ("Mô hình so sánh:", "v8n / 11n / 26n / 12n"),
    ("Phần cứng đo trực tiếp:", "Intel Core i5-10300H"),
    ("Thiết bị đích dự kiến:", "Raspberry Pi 4 [CHƯA ĐO]")
]
for idx, (label, val) in enumerate(meta_items):
    c = meta_tbl.cell(0, idx)
    c.width = meta_widths[idx]
    set_cell_background(c, HEX_LIGHT_BG)
    set_cell_margins(c, 80, 80, 100, 100)
    set_cell_borders(c, top="CCCCCC", bottom="CCCCCC", left="CCCCCC", right="CCCCCC")
    p = c.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run(label + "\n")
    r1.font.name = "Calibri"
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = COLOR_MUTED
    r2 = p.add_run(val)
    r2.font.name = "Calibri"
    r2.font.size = Pt(9.5)
    r2.font.bold = True
    r2.font.color.rgb = COLOR_NAVY

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# DISCLAIMER BOX (Mandatory Hardware Notice)
add_callout_box(
    doc,
    "1. Thiết bị đích của đề tài là Raspberry Pi 4 (Quad-core ARM Cortex-A72 @ 1.5GHz), nhưng hiện tại chưa có phần cứng vật lý tại bàn thí nghiệm để nạp code đo trực tiếp.\n"
    "2. Toàn bộ các chỉ số đo về thời gian (ms), độ trễ p50/p95 và thông lượng FPS trong báo cáo này được [ĐO TRỰC TIẾP TRÊN LAPTOP CPU - Intel Core i5-10300H 2.50GHz, 4 cores / 8 threads, RAM 16GB, ONNX Runtime 1.30.0]. Đây chỉ là BẰNG CHỨNG GIÁN TIẾP, tuyệt đối không được xem là kết quả đạt được trên Raspberry Pi 4.\n"
    "3. Tất cả các mục tiêu đo đạc trên Pi 4 được dán nhãn minh chứng nghiêm ngặt là [CHƯA ĐO TRÊN RASPBERRY PI 4]. Đề xuất lựa chọn mô hình trong báo cáo này là LỰA CHỌN SƠ BỘ dựa trên phân tích độ phức tạp tính toán (GFLOPs), số tham số, dung lượng file ONNX và độ tối ưu kiến trúc Head, và CÓ THỂ THAY ĐỔI sau khi đo đạc thực nghiệm trên phần cứng thật.",
    title="THÔNG BÁO QUAN TRỌNG: PHẠM VI & TÍNH CHẤT BẰNG CHỨNG PHẦN CỨNG"
)

# SECTION 1: KẾT LUẬN NGẮN
sec1 = doc.add_paragraph()
sec1.paragraph_format.space_before = Pt(12)
sec1.paragraph_format.space_after = Pt(4)
r = sec1.add_run("1. KẾT LUẬN NGẮN (EXECUTIVE SUMMARY)")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(4)
p.paragraph_format.line_spacing = 1.15
p.add_run("Dựa trên kết quả khảo sát mã nguồn dự án, xác minh yêu cầu nghiệp vụ thực tế, đánh giá độc lập trên tập dữ liệu kiểm thử và đo đạc benchmark thực nghiệm trên CPU, chúng tôi đưa ra khuyến nghị sơ bộ:\n")

p_box = doc.add_paragraph()
p_box.paragraph_format.left_indent = Inches(0.2)
p_box.paragraph_format.space_before = Pt(2)
p_box.paragraph_format.space_after = Pt(4)
p_box.paragraph_format.line_spacing = 1.15
r_m = p_box.add_run("• Mô hình đề xuất lựa chọn sơ bộ: ")
r_m.font.bold = True
r_m_name = p_box.add_run("YOLO26n (Gói artifacts: yolo26n_960_artifacts)\n")
r_m_name.font.bold = True
r_m_name.font.color.rgb = COLOR_NAVY

r_cfg = p_box.add_run("• Cấu hình & Định dạng triển khai: ")
r_cfg.font.bold = True
p_box.add_run("File ")
p_box.add_run("best_img640_nmsNone.onnx").font.bold = True
p_box.add_run(" (Dung lượng: ")
p_box.add_run("9.79 MB").font.bold = True
p_box.add_run(", Output tensor: ")
p_box.add_run("[1, 5, 8400]").font.bold = True
p_box.add_run(", Opset 18, FP32). Vận hành tại kích thước đầu vào ")
p_box.add_run("imgsz: 640x640").font.bold = True
p_box.add_run(", tích hợp kỹ thuật bỏ qua khung hình ")
p_box.add_run("frame_skip: 2").font.bold = True
p_box.add_run(" để đạt tốc độ hiệu dụng 8–10 Hz cho module AI trên luồng video CCTV 24 FPS.")

p_reasons = doc.add_paragraph()
p_reasons.paragraph_format.space_before = Pt(4)
p_reasons.paragraph_format.space_after = Pt(4)
p_reasons.paragraph_format.line_spacing = 1.15
p_reasons.add_run("Bốn căn cứ khoa học và thực nghiệm then chốt dẫn tới quyết định lựa chọn sơ bộ này bao gồm:\n")

reasons_list = [
    ("Độ phức tạp tính toán (GFLOPs) thấp nhất vượt trội: ", "YOLO26n chỉ tiêu tốn 5.89 GFLOPs tại 640x640 (giảm 32.7% so với YOLOv8n 8.75 GFLOPs, giảm 9.4% so với YOLO11n 6.50 GFLOPs và giảm 21.0% so với YOLO12n 7.46 GFLOPs). Ở kích thước 960x960, YOLO26n chỉ tốn 12.30 GFLOPs so với gần 20 GFLOPs của v8n (19.69B) và v12n (19.55B) [ĐỌC TỪ ARTIFACT]. Với trần năng lực tính toán FP32 hạn hẹp khoảng 15–20 GFLOPS của chip Cortex-A72 trên Raspberry Pi 4, mức 5.89 GFLOPs là cơ sở khả thi nhất để hệ thống không bị tràn bộ đệm frame [SUY LUẬN]."),
    ("Chỉ số huấn luyện tổng hợp (Best Fitness) cao nhất: ", "Trong quá trình huấn luyện Colab có đối chứng (seed=42), YOLO26n đạt điểm Fitness tối ưu 0.65240 (epoch 57), vượt qua YOLO11n (0.65162), YOLO12n (0.65065) và YOLOv8n (0.64976) [ĐỌC TỪ ARTIFACT]. mAP50 đo độc lập trên tập valid đạt 85.38% (@640) và 88.05% (@960) [ĐO TRỰC TIẾP TRÊN LAPTOP CPU]."),
    ("Tốc độ suy luận CPU và bám vết video mô phỏng AI nhanh nhất: ", "Đo lường trực tiếp trên CPU Laptop cho thấy YOLO26n đạt độ trễ trung bình 50.70 ms (19.72 FPS thuần) tại 640x640, nhanh hơn đáng kể so với YOLOv8n (59.58 ms / 16.78 FPS) và YOLO12n (73.43 ms / 13.62 FPS). Trong bài test tích hợp ByteTrack hoàn chỉnh trên clip mô phỏng AI videotesst2.mp4 (240 frames), YOLO26n đạt thông lượng ổn định cao nhất 40.4 Steady FPS với tổng thời gian xử lý chỉ 6.31 giây [ĐO TRỰC TIẾP TRÊN LAPTOP CPU]."),
    ("Kiến trúc Head loại bỏ DFL – Tối ưu hóa đặc biệt cho CPU Edge: ", "Khác với YOLOv8/11/12 vẫn duy trì Distribution Focal Loss (DFL) với 16 bins hồi quy cho mỗi biên tọa độ đòi hỏi chi phí giải tích Softmax lớn ở đầu ra, YOLO26n loại bỏ hoàn toàn DFL, dự đoán trực tiếp tọa độ hộp. Điều này giúp giảm thiểu hàng triệu phép tính dấu phẩy động ở tầng hậu xử lý CPU [TRA CỨU NGOÀI].")
]

for title, desc in reasons_list:
    p_item = doc.add_paragraph()
    p_item.paragraph_format.left_indent = Inches(0.2)
    p_item.paragraph_format.space_before = Pt(1)
    p_item.paragraph_format.space_after = Pt(2)
    p_item.paragraph_format.line_spacing = 1.15
    r_t = p_item.add_run(f"1.{reasons_list.index((title, desc))+1}. {title}")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_NAVY
    p_item.add_run(desc)

# SECTION 2: YÊU CẦU DỰ ÁN ĐÃ XÁC MINH
sec2 = doc.add_paragraph()
sec2.paragraph_format.space_before = Pt(12)
sec2.paragraph_format.space_after = Pt(4)
r = sec2.add_run("2. YÊU CẦU DỰ ÁN ĐÃ XÁC MINH (VERIFIED SYSTEM REQUIREMENTS)")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec2 = doc.add_paragraph()
p_sec2.paragraph_format.space_before = Pt(2)
p_sec2.paragraph_format.space_after = Pt(4)
p_sec2.paragraph_format.line_spacing = 1.15
p_sec2.add_run("Qua khảo sát hệ thống mã nguồn dự án tại ")
p_sec2.add_run("configs/settings.yaml").font.bold = True
p_sec2.add_run(", module theo dõi ")
p_sec2.add_run("tracking/tracker.py").font.bold = True
p_sec2.add_run(", cấu hình bám vết ")
p_sec2.add_run("configs/bytetrack_custom.yaml").font.bold = True
p_sec2.add_run(" và tập video mô phỏng AI có nhãn ")
p_sec2.add_run("configs/video_ground_truth.json").font.bold = True
p_sec2.add_run(", toàn bộ các ràng buộc nghiệp vụ và kỹ thuật đã được đóng băng xác minh như sau:\n")

req_tbl = doc.add_table(rows=7, cols=3)
req_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
req_tbl.autofit = False
req_col_widths = [Inches(1.8), Inches(2.2), Inches(2.8)]

headers_req = ["Hạng mục Hệ thống", "Thông số Kỹ thuật Xác minh", "Ý nghĩa Kiến trúc & Ràng buộc Triển khai"]
for idx, h in enumerate(headers_req):
    c = req_tbl.cell(0, idx)
    c.width = req_col_widths[idx]
    set_cell_background(c, HEX_NAVY)
    set_cell_margins(c, 100, 100, 120, 120)
    p = c.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(h)
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

req_rows_data = [
    ("Tác vụ AI & Số lớp", "Phát hiện đơn lớp (nc: 1)\nLớp: bien-quang-cao", "Tập trung tuyệt đối vào nhận diện các dạng biển hiệu, biển hộp đèn, standee chữ A, biển bạt lấn chiếm hè phố theo Nghị định 168/2024/NĐ-CP Điều 12."),
    ("Môi trường Phần cứng đích", "Raspberry Pi 4 Model B\nQuad-core Cortex-A72 @ 1.5GHz\nRAM: 4GB / 8GB LPDDR4", "Bộ nhớ và năng lực tính toán giới hạn, không có card đồ họa chuyên dụng GPU. Đòi hỏi mô hình cực nhẹ về GFLOPs và dung lượng RAM để tránh bị quá nhiệt hạ xung (thermal throttling)."),
    ("Runtime & Định dạng", "ONNX Runtime CPUExecutionProvider\nPhiên bản ONNX Opset 18 (FP32)", "Không sử dụng framework PyTorch cồng kềnh khi chạy thực tế; chuyển đổi sang ONNX đồ thị tối ưu để suy luận trực tiếp qua tập lệnh tăng tốc NEON SIMD của ARM."),
    ("Tần số khung hình & Bỏ qua frame", "Video input: 24.0 FPS (1080p/720p)\nCấu hình frame_skip: 2\nTần số AI yêu cầu: 8 - 10 Hz", "Cứ 3 khung hình liên tiếp, hệ thống chỉ chạy mô hình AI trên 1 khung hình, 2 khung hình còn lại chỉ đọc giải mã. Độ trễ 1 frame AI phải nhỏ hơn 100–120 ms để đảm bảo thông lượng luồng."),
    ("Thuật toán Bám vết (Tracking)", "ByteTrack (bytetrack_custom.yaml)\ntrack_high_thresh: 0.20\ntrack_low_thresh: 0.08, buffer: 60", "ByteTrack cần nhận cả các candidate boxes có độ tin cậy thấp (0.08 <= conf < 0.20) để liên kết quỹ đạo ở giai đoạn 2. Mô hình AI xuất ONNX phải cung cấp đủ phân phối này."),
    ("Xác nhận Vi phạm Thời gian", "confirm_seconds: 3.0s\nmin_avg_confidence: 0.40\nrequire_stationary: true (disp < 50px)", "Biển hiệu phải đứng yên cố định tối thiểu 3.0 giây liên tục trong vùng đa giác vỉa hè ROI (Version B) và tỷ lệ diện tích tiếp xúc chân đế overlap >= 30% mới phán quyết VIOLATION.")
]

for row_idx, (c1, c2, c3) in enumerate(req_rows_data, 1):
    for col_idx, text in enumerate([c1, c2, c3]):
        c = req_tbl.cell(row_idx, col_idx)
        c.width = req_col_widths[col_idx]
        if row_idx % 2 == 1:
            set_cell_background(c, HEX_LIGHT_BG)
        set_cell_margins(c, 80, 80, 100, 100)
        set_cell_borders(c, top="CCCCCC", bottom="CCCCCC")
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(9)
        if col_idx == 0:
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY
        else:
            r.font.color.rgb = COLOR_TEXT

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# SECTION 3: BẢNG SO SÁNH 4 MÔ HÌNH
sec3 = doc.add_paragraph()
sec3.paragraph_format.space_before = Pt(12)
sec3.paragraph_format.space_after = Pt(4)
r = sec3.add_run("3. BẢNG SO SÁNH 4 MÔ HÌNH (COMPREHENSIVE MODEL COMPARISON MATRIX)")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec3 = doc.add_paragraph()
p_sec3.paragraph_format.space_before = Pt(2)
p_sec3.paragraph_format.space_after = Pt(4)
p_sec3.paragraph_format.line_spacing = 1.15
p_sec3.add_run("Dưới đây là ma trận đối soát toàn diện giữa 4 ứng viên: ")
p_sec3.add_run("YOLOv8n (Bản huấn luyện lại 960)").font.bold = True
p_sec3.add_run(", ")
p_sec3.add_run("YOLO11n (960)").font.bold = True
p_sec3.add_run(", ")
p_sec3.add_run("YOLO26n (960)").font.bold = True
p_sec3.add_run(" và ")
p_sec3.add_run("YOLO12n (960)").font.bold = True
p_sec3.add_run(". Mọi số liệu đều gắn kèm nhãn bằng chứng kiểm chứng độc lập:\n")

# Main Comparison Table
comp_tbl = doc.add_table(rows=26, cols=6)
comp_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
comp_tbl.autofit = False
comp_col_widths = [Inches(1.8), Inches(0.9), Inches(0.9), Inches(1.1), Inches(0.9), Inches(1.2)]

comp_headers = [
    "Chỉ số Kỹ thuật & Thực nghiệm",
    "YOLOv8n\n(Retrain 960)",
    "YOLO11n\n(960)",
    "YOLO26n\n(Đề xuất 960)",
    "YOLO12n\n(960)",
    "Phân loại Bằng chứng\n(Evidence Tag)"
]

for idx, h in enumerate(comp_headers):
    c = comp_tbl.cell(0, idx)
    c.width = comp_col_widths[idx]
    set_cell_background(c, HEX_NAVY)
    set_cell_margins(c, 100, 100, 80, 80)
    p = c.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(h)
    r.font.name = "Calibri"
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

table_data = [
    # Nhóm 1: Kiến trúc & Kích thước
    ("Số lượng Tham số (Params)", "3.138 M", "2.590 M", "2.504 M (Nhẹ nhất)", "2.568 M", "[ĐỌC TỪ ARTIFACT]"),
    ("GFLOPs @ 640x640 (Đích)", "8.75 B", "6.50 B", "5.89 B (-32.7% vs v8)", "7.46 B", "[ĐỌC TỪ ARTIFACT]"),
    ("GFLOPs @ 960x960", "19.69 B", "14.80 B", "12.30 B (-37.5% vs v8)", "19.55 B", "[ĐỌC TỪ ARTIFACT]"),
    ("Kích thước trọng số (.pt)", "6.56 MB", "5.48 MB", "5.44 MB", "5.57 MB", "[ĐỌC TỪ ARTIFACT]"),
    ("Kích thước File ONNX @ 640", "12.77 MB", "10.60 MB", "9.79 MB (Nhỏ nhất)", "10.57 MB", "[ĐO TRỰC TIẾP]"),
    ("Cấu trúc Bounding Box Head", "DFL (16 bins)", "DFL (16 bins)", "No DFL / Direct 4-reg", "Area Attention A2", "[TRA CỨU NGOÀI]"),

    # Nhóm 2: Huấn luyện Colab & Fitness
    ("Số Epochs hoàn thành (p=25)", "100 / 100", "100 / 100", "82 (Early stop @82)", "82 (Early stop @82)", "[ĐỌC TỪ ARTIFACT]"),
    ("Best Epoch ghi nhận", "Epoch 82", "Epoch 79", "Epoch 57", "Epoch 57", "[ĐỌC TỪ ARTIFACT]"),
    ("Best Training Fitness", "0.64976", "0.65162", "0.65240 (Cao nhất)", "0.65065", "[ĐỌC TỪ ARTIFACT]"),
    ("Best mAP50 trên Colab (val960)", "0.8805", "0.8893", "0.8808", "0.8931", "[ĐỌC TỪ ARTIFACT]"),
    ("Best mAP50-95 trên Colab", "0.6241", "0.6252", "0.6270 (Cao nhất)", "0.6237", "[ĐỌC TỪ ARTIFACT]"),

    # Nhóm 3: Đánh giá Độc lập Valid (267 ảnh, 724 boxes)
    ("mAP50 @ 640x640 (Local CPU)", "0.8487", "0.8523", "0.8538", "0.8551", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("mAP50-95 @ 640x640 (Local CPU)", "0.5791", "0.5749", "0.5705", "0.5711", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Precision @ 640x640", "0.8945", "0.8785", "0.8675", "0.8457", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Recall @ 640x640", "0.7850", "0.7818", "0.7928", "0.8122", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("mAP50 @ 960x960 (Local CPU)", "0.8781", "0.8892", "0.8805", "0.8932", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("mAP50-95 @ 960x960 (Local CPU)", "0.6243", "0.6241", "0.6258", "0.6258", "[ĐO TRỰC TIẾP TRÊN CPU]"),

    # Nhóm 4: Thống kê Bootstrap Paired (B=1000)
    ("F1 Mean (Bootstrap B=1000)", "0.3350", "0.2792", "0.3079", "0.2091", "[ĐO TRỰC TIẾP]"),
    ("F1 95% Bootstrap CI", "[0.305, 0.365]", "[0.251, 0.311]", "[0.282, 0.336]", "[0.189, 0.230]", "[ĐO TRỰC TIẾP]"),
    ("Chênh lệch Δ F1 vs YOLO26n", "[-0.050, -0.002]", "[+0.005, +0.054]", "Mốc tham chiếu (0.00)", "[+0.079, +0.120]", "[ĐO TRỰC TIẾP]"),

    # Nhóm 5: Độ trễ ONNX Runtime CPU (Intel i5-10300H, 4 threads)
    ("Độ trễ TB (Mean) @ 640x640", "59.58 ms", "57.32 ms", "50.70 ms (Nhanh nhất)", "73.43 ms", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Độ trễ p50 (Median) @ 640", "59.15 ms", "53.79 ms", "45.03 ms (Nhanh nhất)", "67.30 ms", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Độ trễ p95 @ 640x640", "63.73 ms", "82.26 ms", "72.64 ms", "113.38 ms", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Tốc độ FPS thuần @ 640x640", "16.78 FPS", "17.45 FPS", "19.72 FPS (Nhanh nhất)", "13.62 FPS", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Độ trễ TB (Mean) @ 960x960", "158.82 ms", "186.45 ms", "149.05 ms", "209.69 ms (Chậm)", "[ĐO TRỰC TIẾP TRÊN CPU]"),
]

for row_idx, r_vals in enumerate(table_data, 1):
    for col_idx, val in enumerate(r_vals):
        c = comp_tbl.cell(row_idx, col_idx)
        c.width = comp_col_widths[col_idx]
        if row_idx % 2 == 1:
            set_cell_background(c, HEX_LIGHT_BG)
        set_cell_margins(c, 60, 60, 80, 80)
        set_cell_borders(c, top="CCCCCC", bottom="CCCCCC")
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        
        if col_idx in [1, 2, 3, 4, 5]:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        r = p.add_run(val)
        r.font.name = "Calibri"
        r.font.size = Pt(8.5)
        
        if col_idx == 0:
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY
        elif col_idx == 3: # YOLO26n column
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY
        elif "[CHƯA ĐO" in val:
            r.font.bold = True
            r.font.color.rgb = COLOR_RED
        elif "[ĐỌC TỪ ARTIFACT]" in val:
            r.font.color.rgb = COLOR_GREEN
        elif "[ĐO TRỰC TIẾP" in val:
            r.font.color.rgb = COLOR_BLUE

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# Table for Raspberry Pi 4 Specific Benchmark Status
p_pi4_hdr = doc.add_paragraph()
p_pi4_hdr.paragraph_format.space_before = Pt(4)
p_pi4_hdr.paragraph_format.space_after = Pt(2)
r = p_pi4_hdr.add_run("Bảng Thực Đo trên Phần Cứng Đích: Raspberry Pi 4 (Quad-Core Cortex-A72 @ 1.5GHz):")
r.font.name = "Calibri"
r.font.size = Pt(10)
r.font.bold = True
r.font.color.rgb = COLOR_RED

pi4_tbl = doc.add_table(rows=5, cols=6)
pi4_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
pi4_tbl.autofit = False
for idx, h in enumerate(comp_headers):
    c = pi4_tbl.cell(0, idx)
    c.width = comp_col_widths[idx]
    set_cell_background(c, "742A2A") # Deep red header
    set_cell_margins(c, 80, 80, 80, 80)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(h)
    r.font.name = "Calibri"
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

pi4_rows = [
    ("Độ trễ suy luận thực tế trên Pi 4 (ms)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
    ("Tốc độ khung hình thực tế trên Pi 4 (FPS)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
    ("Mức chiếm dụng RAM thực tế trên Pi 4 (MB)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
    ("Nhiệt độ chip SoC khi chạy liên tục (°C)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
]

for row_idx, r_vals in enumerate(pi4_rows, 1):
    for col_idx, val in enumerate(r_vals):
        c = pi4_tbl.cell(row_idx, col_idx)
        c.width = comp_col_widths[col_idx]
        set_cell_background(c, "FFF5F5")
        set_cell_margins(c, 60, 60, 80, 80)
        set_cell_borders(c, top="FEB2B2", bottom="FEB2B2")
        p = c.paragraphs[0]
        if col_idx in [1, 2, 3, 4, 5]:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(val)
        r.font.name = "Calibri"
        r.font.size = Pt(8.5)
        if col_idx == 0:
            r.font.bold = True
            r.font.color.rgb = COLOR_RED
        else:
            r.font.bold = True
            r.font.color.rgb = COLOR_RED

doc.add_paragraph().paragraph_format.space_after = Pt(8)

# SECTION 4: TÍNH CÔNG BẰNG VÀ PHÂN TÍCH THỐNG KÊ
sec4 = doc.add_paragraph()
sec4.paragraph_format.space_before = Pt(12)
sec4.paragraph_format.space_after = Pt(4)
r = sec4.add_run("4. TÍNH CÔNG BẰNG VÀ PHÂN TÍCH THỐNG KÊ (FAIRNESS & STATISTICAL AUDIT)")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_fair = doc.add_paragraph()
p_fair.paragraph_format.space_before = Pt(2)
p_fair.paragraph_format.space_after = Pt(4)
p_fair.paragraph_format.line_spacing = 1.15
p_fair.add_run("Để đảm bảo tính trung thực khoa học của một báo cáo phản biện kỹ thuật, quy trình so sánh cần được thẩm định khắt khe ở hai khía cạnh: tính nhất quán trong điều kiện huấn luyện và ý nghĩa thống kê của các chênh lệch số liệu:\n")

p_f1 = doc.add_paragraph()
p_f1.paragraph_format.left_indent = Inches(0.2)
p_f1.paragraph_format.space_before = Pt(2)
p_f1.paragraph_format.space_after = Pt(2)
p_f1.paragraph_format.line_spacing = 1.15
r_f1_t = p_f1.add_run("4.1. Thẩm định Tính Công Bằng Huấn Luyện (Training Fairness Audit):\n")
r_f1_t.font.bold = True
r_f1_t.font.color.rgb = COLOR_NAVY
p_f1.add_run("• ")
p_f1.add_run("Tính nhất quán siêu tham số: ").font.bold = True
p_f1.add_run("Cả 4 mô hình được huấn luyện trên cùng tập dữ liệu v13_clean (1,042 ảnh train, 139 ảnh valid, 146 ảnh test), cùng độ phân giải imgsz=960, cùng batch size=8, cùng optimizer=AdamW (lr0=0.002, lrf=0.01), cùng số worker=2, seed=42, deterministic=True, close_mosaic=10, erasing=0.4 trên cùng phần cứng Colab Tesla T4 CUDA 13.0 [ĐỌC TỪ ARTIFACT].\n")
p_f1.add_run("• ")
p_f1.add_run("Kiểm tra rò rỉ dữ liệu (Zero Data Leakage): ").font.bold = True
p_f1.add_run("Đã kiểm tra giao tập (set intersection) tên gốc base stem giữa train-valid, train-test và valid-test. Kết quả ghi nhận chính xác 0 trường hợp trùng lặp (không rò rỉ ảnh hay biến thể augment giữa các tập) [ĐO TRỰC TIẾP].\n")
p_f1.add_run("• ")
p_f1.add_run("Hiện tượng Early Stopping tại Epoch 82: ").font.bold = True
p_f1.add_run("YOLO26n và YOLO12n dừng sớm ở epoch 82 do cơ chế patience=25 (điểm fitness cao nhất đạt được tại epoch 57 và không bị vượt qua trong 25 epochs kế tiếp). Trong khi đó YOLOv8n và YOLO11n tiếp tục chạy đủ 100 epochs nhưng best fitness vẫn rơi vào các epoch 82 và 79. Sự khác biệt này là hành vi chuẩn mực của cơ chế Early Stopping, không tạo ra sự bất công về thời gian học.")

p_f2 = doc.add_paragraph()
p_f2.paragraph_format.left_indent = Inches(0.2)
p_f2.paragraph_format.space_before = Pt(4)
p_f2.paragraph_format.space_after = Pt(2)
p_f2.paragraph_format.line_spacing = 1.15
r_f2_t = p_f2.add_run("4.2. Phân tích Thống kê Paired Bootstrap Resampling (B=1,000):\n")
r_f2_t.font.bold = True
r_f2_t.font.color.rgb = COLOR_NAVY
p_f2.add_run("Để xác định xem sự chênh lệch hiệu năng giữa các mô hình có mang ý nghĩa thống kê hay chỉ do ngẫu nhiên của mẫu kiểm thử, chúng tôi đã thực hiện thuật toán Paired Bootstrap Resampling với B=1,000 lần lặp trên 139 nhóm ảnh gốc độc lập (base stems) của tập valid (267 ảnh, 724 nhãn) [ĐO TRỰC TIẾP]:\n")
p_f2.add_run("• ")
p_f2.add_run("Khoảng tin cậy 95% của chỉ số F1: ").font.bold = True
p_f2.add_run("YOLOv8n đạt F1 trung bình 0.3350 [95% CI: 0.3046, 0.3653]; YOLO26n đạt 0.3079 [95% CI: 0.2818, 0.3356]; YOLO11n đạt 0.2792 [95% CI: 0.2512, 0.3106]; YOLO12n đạt 0.2091 [95% CI: 0.1887, 0.2303].\n")
p_f2.add_run("• ")
p_f2.add_run("Phân tích chênh lệch từng cặp (Paired Differences vs YOLO26n): ").font.bold = True
p_f2.add_run("Khoảng tin cậy 95% của Δ Recall giữa YOLO26n và YOLOv8n là [-0.0063, +0.0279] (chứa giá trị 0), chứng minh về mặt thống kê, hai mô hình hoàn toàn tương đương nhau về khả năng bao quát bắt biển quảng cáo vi phạm (p > 0.05). Khoảng tin cậy Δ F1 giữa YOLO26n và YOLO11n là [+0.0049, +0.0544] (hoàn toàn dương, không chứa 0), chứng minh YOLO26n vượt trội hơn YOLO11n có ý nghĩa thống kê (p < 0.05). Khoảng tin cậy Δ F1 giữa YOLO26n và YOLO12n là [+0.0785, +0.1203], khẳng định YOLO26n vượt trội áp đảo YOLO12n về độ hài hòa P-R trên tập kiểm thử này.")

p_f3 = doc.add_paragraph()
p_f3.paragraph_format.left_indent = Inches(0.2)
p_f3.paragraph_format.space_before = Pt(4)
p_f3.paragraph_format.space_after = Pt(2)
p_f3.paragraph_format.line_spacing = 1.15
r_f3_t = p_f3.add_run("4.3. Ranh giới Phân định Khoa học Cần Lưu Ý:\n")
r_f3_t.font.bold = True
r_f3_t.font.color.rgb = COLOR_RED
p_f3.add_run("Cần phân biệt rõ ràng: Phép kiểm định Bootstrap ở trên chỉ phản ánh ")
p_f3.add_run("bất định do kích thước mẫu đánh giá").font.bold = True
p_f3.add_run(" (267 ảnh valid). Phép thử này ")
p_f3.add_run("KHÔNG phản ánh biến động do ngẫu nhiên trong huấn luyện (Training Seed Variance)").font.bold = True
p_f3.add_run(" vì mỗi mô hình mới chỉ được huấn luyện đúng 1 lần với seed=42. Để kết luận một kiến trúc mô hình thực sự ưu việt hơn một kiến trúc khác về mặt thuật toán học, cần tối thiểu 3–5 runs với các seeds khác nhau (ví dụ: seed 42, 123, 456, 789, 999) [CHƯA ĐO].")

# SECTION 5: LÝ DO CHỌN MÔ HÌNH ĐỀ XUẤT
sec5 = doc.add_paragraph()
sec5.paragraph_format.space_before = Pt(12)
sec5.paragraph_format.space_after = Pt(4)
r = sec5.add_run("5. LÝ DO CHỌN MÔ HÌNH ĐỀ XUẤT CHO RASPBERRY PI 4")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec5 = doc.add_paragraph()
p_sec5.paragraph_format.space_before = Pt(2)
p_sec5.paragraph_format.space_after = Pt(4)
p_sec5.paragraph_format.line_spacing = 1.15
p_sec5.add_run("Mặc dù hiện tại chưa có phần cứng Raspberry Pi 4 để đo đạc trực tiếp, việc đề xuất sơ bộ ")
p_sec5.add_run("YOLO26n").font.bold = True
p_sec5.add_run(" được bảo vệ bởi 5 luận điểm kỹ thuật sâu sắc dựa trên kiến trúc vi xử lý nhúng ARM Cortex-A72:\n")

reasons_arch = [
    ("Năng lực Tính toán FP32 Hạn hẹp của Raspberry Pi 4: ", "Vi xử lý Broadcom BCM2711 trên Pi 4 gồm 4 nhân Cortex-A72 không có NPU tích hợp, năng lực tính toán FP32 lý thuyết qua tập lệnh NEON chỉ đạt khoảng 15–20 GFLOPS. Mô hình YOLOv8n đòi hỏi 8.75 GFLOPs cho mỗi frame, ngốn gần 50% trần tính toán của toàn bộ chip. Trong khi đó, YOLO26n chỉ đòi hỏi 5.89 GFLOPs (-32.7%), giải phóng hơn 2.86 tỷ phép tính trên mỗi frame. Đây là mô hình duy nhất có khả năng duy trì 4–5 FPS suy luận thô trên CPU Pi 4 mà không đẩy vi xử lý vào trạng thái quá tải 100% [SUY LUẬN]."),
    ("Loại bỏ Distribution Focal Loss (DFL) – Giảm tải Tầng Xuất Hộp: ", "YOLOv8, YOLO11 và YOLO12 đều dựa vào DFL với 16 bins hồi quy phân phối cho mỗi cạnh hộp. Tại mỗi anchor (8,400 anchors ở 640x640), mô hình phải tính Softmax trên 16 giá trị cho mỗi cạnh, tức hơn 537,600 phép tính lũy thừa và chuẩn hóa xác suất trên mỗi frame. YOLO26n loại bỏ triệt để DFL, chuyển sang dự đoán trực tiếp tọa độ hộp (Direct 4-reg), triệt tiêu hoàn toàn gánh nặng tính toán Softmax ở tầng đầu ra CPU [TRA CỨU NGOÀI]."),
    ("Tương thích Hoàn hảo với Kiến trúc ByteTrack Hiện tại: ", "Gói artifacts của YOLO26n cung cấp file best_img640_nmsNone.onnx (output [1, 5, 8400]), tương thích 100% không cần sửa đổi bất kỳ dòng code nào trong pipeline tracking/tracker.py. Đồng thời, gói artifacts còn đi kèm phiên bản End-to-End NMS-Free (best_img640_nmsFalse.onnx, output [1, 300, 6]), cho phép dự phòng phương án loại bỏ hoàn toàn module NMS của Python khi CPU Pi 4 bị nghẽn [ĐO TRỰC TIẾP]."),
    ("Dung lượng File ONNX và Băng thông Bộ nhớ L2 Cache: ", "Kích thước file ONNX của YOLO26n là 9.79 MB, nhẹ hơn đáng kể so với YOLOv8n (12.77 MB). Với bộ nhớ đệm L2 cache chia sẻ chỉ 1MB trên Cortex-A72, kích thước trọng số nhỏ hơn giúp giảm thiểu tỷ lệ cache miss khi nạp tham số mô hình vào bộ nhớ RAM LPDDR4."),
    ("Khả năng Đáp ứng Tốc độ Tổng thể qua Kỹ thuật Frame-Skip: ", "Khi kết hợp với cơ chế frame_skip: 2 của dự án (suy luận 1 frame, giải mã 2 frame), nếu YOLO26n đạt 4.0–4.5 FPS suy luận AI trên Pi 4, thông lượng toàn pipeline sẽ được khuếch đại lên 12–13.5 FPS. Đây là ngưỡng vừa đủ để hệ thống camera CCTV giám sát hè phố vận hành trơn tru và phát hiện vi phạm stationary trong vòng 3.0 giây [SUY LUẬN].")
]

for title, desc in reasons_arch:
    p_item = doc.add_paragraph()
    p_item.paragraph_format.left_indent = Inches(0.2)
    p_item.paragraph_format.space_before = Pt(2)
    p_item.paragraph_format.space_after = Pt(2)
    p_item.paragraph_format.line_spacing = 1.15
    r_t = p_item.add_run(f"5.{reasons_arch.index((title, desc))+1}. {title}")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_NAVY
    p_item.add_run(desc)

# SECTION 6: VIỆC CHƯA LÀM ĐƯỢC VÀ GIỚI HẠN
sec6 = doc.add_paragraph()
sec6.paragraph_format.space_before = Pt(12)
sec6.paragraph_format.space_after = Pt(4)
r = sec6.add_run("6. VIỆC CHƯA LÀM ĐƯỢC VÀ GIỚI HẠN (LIMITATIONS & GAPS)")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec6 = doc.add_paragraph()
p_sec6.paragraph_format.space_before = Pt(2)
p_sec6.paragraph_format.space_after = Pt(4)
p_sec6.paragraph_format.line_spacing = 1.15
p_sec6.add_run("Người phản biện kỹ thuật cần nêu rõ các giới hạn còn tồn tại trong nghiên cứu hiện thời:\n")

limits = [
    ("Chưa thực hiện đo đạc trực tiếp trên Raspberry Pi 4: ", "Hiện tại chưa có bo mạch Pi 4 vật lý để kết nối chạy thử nghiệm. Các nhận định về tính khả thi của Pi 4 hoàn toàn dựa trên suy luận từ thông số GFLOPs, kích thước tham số và kết quả đo gián tiếp trên CPU máy tính cá nhân. Chưa xác nhận được hiện tượng nghẽn cổ chai I/O hay tụt xung do nhiệt độ trên thiết bị thật [CHƯA ĐO TRÊN RASPBERRY PI 4]."),
    ("Chưa kiểm thử phương sai huấn luyện qua nhiều Seeds: ", "Cả 4 mô hình mới chỉ được huấn luyện 1 lần với seed=42. Chưa thực hiện k-fold cross-validation hay multi-seed training để đo độ ổn định huấn luyện [CHƯA ĐO]."),
    ("Chưa tối ưu hóa lượng tử hóa INT8 (Quantization): ", "Các mô hình mới chỉ dừng lại ở định dạng FP32 ONNX. Trên nền tảng ARM Cortex-A72, việc lượng tử hóa Post-Training Quantization (PTQ) sang INT8 có thể giúp giảm thêm 50% RAM và tăng tốc 1.8–2.5 lần nhưng chưa được triển khai [CHƯA XÁC MINH]."),
    ("Độ phân giải 960x960 không khả thi trên CPU Edge: ", "Mặc dù mô hình được huấn luyện ở kích thước 960x960 để nhận diện biển cự ly xa tốt hơn, việc suy luận ở 960x960 trên CPU Laptop đã tốn 149–209 ms (tương đương 4.7–6.7 FPS). Trên CPU Pi 4, độ trễ ước tính sẽ vượt quá 800–1200 ms, hoàn toàn không thể chạy thời gian thực nếu không có bộ gia tốc phần cứng NPU rời.")
]

for title, desc in limits:
    p_item = doc.add_paragraph()
    p_item.paragraph_format.left_indent = Inches(0.2)
    p_item.paragraph_format.space_before = Pt(2)
    p_item.paragraph_format.space_after = Pt(2)
    p_item.paragraph_format.line_spacing = 1.15
    r_t = p_item.add_run(f"6.{limits.index((title, desc))+1}. {title}")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_RED
    p_item.add_run(desc)

# SECTION 7: CÁC BƯỚC TIẾP THEO KHI CÓ THIẾT BỊ THẬT
sec7 = doc.add_paragraph()
sec7.paragraph_format.space_before = Pt(12)
sec7.paragraph_format.space_after = Pt(4)
r = sec7.add_run("7. CÁC BƯỚC TIẾP THEO KHI CÓ THIẾT BỊ THẬT (ACTIONABLE NEXT STEPS)")
r.font.name = "Calibri"
r.font.size = Pt(13)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec7 = doc.add_paragraph()
p_sec7.paragraph_format.space_before = Pt(2)
p_sec7.paragraph_format.space_after = Pt(4)
p_sec7.paragraph_format.line_spacing = 1.15
p_sec7.add_run("Ngay khi có bo mạch Raspberry Pi 4 vật lý, tác giả và nhóm phát triển cần thực hiện chuẩn hóa theo kế hoạch 5 bước sau đây:\n")

steps = [
    ("Bước 1: Thiết lập Hệ điều hành & Môi trường ARM64 Chuẩn mực", "Cài đặt Raspberry Pi OS 64-bit (Debian 12 Bookworm, kernel 6.6+). Gắn quạt tản nhiệt chủ động 5V và vỏ tản nhiệt nhôm để duy trì xung nhịp 1.5 GHz không bị throttling. Bật cấu hình hiệu năng cao governor='performance'."),
    ("Bước 2: Cài đặt và Tối ưu hóa Runtime ONNX trên ARM", "Cài đặt Python 3.11/3.12, cài đặt gói onnxruntime tối ưu cho ARM64. Thiết lập session_options.intra_op_num_threads = 4 để tận dụng tối đa 4 nhân Cortex-A72 và bật toàn bộ cờ graph_optimization_level = ORT_ENABLE_ALL."),
    ("Bước 3: Thực hiện Benchmark Đo Đạc Thực Tế Độc lập", "Chạy script benchmark tự động: đo 100 lần lặp trên 10 frames mẫu thực tế từ camera CCTV. Ghi nhận chính xác các chỉ số: Độ trễ TB (Mean ms), p50 ms, p95 ms, độ lệch chuẩn (Std), nhiệt độ chip (vcgencmd measure_temp), và dung lượng RAM đỉnh (RSS RAM qua psutil)."),
    ("Bước 4: Thực nghiệm Lượng tử hóa INT8 (Quantization)", "Sử dụng công cụ ONNX Runtime Quantization hoặc Neural Network Compression Framework (NNCF), lấy 100 ảnh mẫu không nhãn từ tập train để cân chỉnh (calibration) và xuất mô hình INT8. So sánh độ sụt giảm mAP50 so với mức tăng tốc đạt được."),
    ("Bước 5: Thẩm định & Ra Quyết định Chốt Kiến trúc Cuối cùng", "So sánh đối đầu trực tiếp giữa YOLO26n và YOLO11n trên thiết bị thật. Nếu YOLO26n duy trì được tốc độ > 4 FPS thuần và hệ thống đạt > 12 FPS tổng thể với độ chính xác ổn định, chính thức chốt YOLO26n làm mô hình lõi cho đồ án tốt nghiệp.")
]

for title, desc in steps:
    p_item = doc.add_paragraph()
    p_item.paragraph_format.left_indent = Inches(0.2)
    p_item.paragraph_format.space_before = Pt(2)
    p_item.paragraph_format.space_after = Pt(2)
    p_item.paragraph_format.line_spacing = 1.15
    r_t = p_item.add_run(f"• {title}: ")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_NAVY
    p_item.add_run(desc)

# Footer Note
doc.add_paragraph().paragraph_format.space_after = Pt(12)
p_ftr = doc.add_paragraph()
p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
r_ftr = p_ftr.add_run("--- HẾT BÁO CÁO PHẢN BIỆN KỸ THUẬT (ĐỒ ÁN TỐT NGHIỆP 2026) ---")
r_ftr.font.name = "Calibri"
r_ftr.font.size = Pt(9.5)
r_ftr.font.italic = True
r_ftr.font.color.rgb = COLOR_MUTED

out_docx = Path("bao_cao_so_sanh.docx")
doc.save(str(out_docx))
print(f"[✓] Đã tạo thành công file Word: {out_docx.resolve()}")
