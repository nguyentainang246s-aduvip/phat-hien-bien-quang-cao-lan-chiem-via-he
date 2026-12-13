import os
import sys
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

doc = docx.Document()

# Margins: 0.8 inch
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

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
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

def add_callout_box(doc, text_content, title="THÔNG BÁO QUAN TRỌNG VỀ BẰNG CHỨNG PHẦN CỨNG", border_hex=HEX_RED, bg_hex=HEX_LIGHT_BG):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.8)
    set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
    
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
    p.paragraph_format.space_after = Pt(3)
    run_t = p.add_run(f"[{title}]\n")
    run_t.font.name = "Calibri"
    run_t.font.size = Pt(10)
    run_t.font.bold = True
    run_t.font.color.rgb = COLOR_RED if border_hex == HEX_RED else COLOR_NAVY
    
    run_b = p.add_run(text_content)
    run_b.font.name = "Calibri"
    run_b.font.size = Pt(9.5)
    run_b.font.color.rgb = COLOR_TEXT
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

# Header Title
title_p = doc.add_paragraph()
title_p.paragraph_format.space_before = Pt(0)
title_p.paragraph_format.space_after = Pt(2)
run_header = title_p.add_run("BÁO CÁO PHẢN BIỆN KỸ THUẬT & ĐỐI SOÁNH 4 MÔ HÌNH YOLO")
run_header.font.name = "Calibri"
run_header.font.size = Pt(17)
run_header.font.bold = True
run_header.font.color.rgb = COLOR_NAVY

sub_p = doc.add_paragraph()
sub_p.paragraph_format.space_before = Pt(0)
sub_p.paragraph_format.space_after = Pt(6)
run_sub = sub_p.add_run("Hệ Thống Giám Sát & Bám Vết Biển Quảng Cáo Lấn Chiếm Vỉa Hè Qua Camera CCTV\nĐánh giá Thực nghiệm trên Tập Thẩm định (Validation Split) & Khảo sát Ứng viên Sơ bộ cho Raspberry Pi 4")
run_sub.font.name = "Calibri"
run_sub.font.size = Pt(10.5)
run_sub.font.italic = True
run_sub.font.color.rgb = COLOR_SLATE

# Metadata Bar Table
meta_tbl = doc.add_table(rows=1, cols=4)
meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
meta_tbl.autofit = False
meta_widths = [Inches(1.8), Inches(1.6), Inches(1.7), Inches(1.7)]
meta_items = [
    ("Tác giả / Kỹ sư CV:", "Nguyễn Đức Tài Năng"),
    ("Phạm vi mô hình:", "v8n / 11n / 26n (+ 12n phụ)"),
    ("Phần cứng đo trực tiếp:", "Intel Core i5-10300H"),
    ("Thiết bị đích dự kiến:", "Raspberry Pi 4 [CHƯA ĐO]")
]
for idx, (label, val) in enumerate(meta_items):
    c = meta_tbl.cell(0, idx)
    c.width = meta_widths[idx]
    set_cell_background(c, HEX_LIGHT_BG)
    set_cell_margins(c, 70, 70, 90, 90)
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

doc.add_paragraph().paragraph_format.space_after = Pt(4)

# DISCLAIMER BOX (Mandatory Hardware Notice)
add_callout_box(
    doc,
    "1. Ranh giới phần cứng: Thiết bị triển khai đích đã chọn là Raspberry Pi 4 Model B (Quad-core ARM Cortex-A72 @ 1.5GHz), nhưng hiện tại CHƯA CÓ MÁY VẬT LÝ để nạp code đo trực tiếp.\n"
    "2. Bản chất số liệu benchmark: Mọi phép đo về thời gian (ms), độ trễ p50/p95 và thông lượng FPS được [ĐO TRỰC TIẾP TRÊN LAPTOP CPU - Intel Core i5-10300H 2.50GHz, 4 cores / 8 threads, RAM 16GB, ONNX Runtime 1.30.0]. Đây chỉ là BẰNG CHỨNG GIÁN TIẾP nhằm đối chiếu tương quan giữa các mô hình; tuyệt đối không xem như kết quả đạt được trên Raspberry Pi 4.\n"
    "3. Trạng thái chỉ số Pi 4: Mọi chỉ số tốc độ và bộ nhớ trên Pi 4 được dán nhãn là [CHƯA ĐO TRÊN RASPBERRY PI 4]. Khuyến nghị chọn YOLO26n là LỰA CHỌN SƠ BỘ dựa trên khối lượng tính toán (FLOPs), số tham số và cấu trúc Head không DFL, và CÓ THỂ THAY ĐỔI sau khi đo đạc thực tế trên bo mạch thật.",
    title="LƯU Ý QUAN TRỌNG VỀ THIẾT BỊ TRIỂN KHAI & TÍNH CHẤT BẰNG CHỨNG"
)

# SECTION 1: KẾT LUẬN NGẮN
sec1 = doc.add_paragraph()
sec1.paragraph_format.space_before = Pt(10)
sec1.paragraph_format.space_after = Pt(4)
r = sec1.add_run("1. KẾT LUẬN NGẮN (EXECUTIVE SUMMARY)")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(4)
p.paragraph_format.line_spacing = 1.15
p.add_run("Dựa trên kết quả khảo sát mã nguồn dự án, xác minh yêu cầu nghiệp vụ thực tế, đánh giá độc lập trên tập thẩm định (validation split data/datasets/v13_clean/valid - 267 ảnh, 724 nhãn) và đo đạc benchmark độ trễ trên laptop CPU, chúng tôi đưa ra khuyến nghị sơ bộ:\n")

p_box = doc.add_paragraph()
p_box.paragraph_format.left_indent = Inches(0.2)
p_box.paragraph_format.space_before = Pt(2)
p_box.paragraph_format.space_after = Pt(4)
p_box.paragraph_format.line_spacing = 1.15
p_box.add_run("• Mô hình đề xuất lựa chọn sơ bộ: ").font.bold = True
p_box.add_run("YOLO26n (Gói artifacts: yolo26n_960_artifacts)\n").font.bold = True
p_box.add_run("• Cấu hình & Định dạng triển khai kiến nghị: ").font.bold = True
p_box.add_run("Mô hình ONNX FP32 Opset 18: File best_img640_nmsNone.onnx (Dung lượng: 9.79 MB, tensor đầu ra [1, 5, 8400]), tương thích 100% với pipeline ByteTrack hiện tại. Vận hành tại kích thước đầu vào imgsz: 640x640, tích hợp kỹ thuật bỏ qua khung hình frame_skip: 2 để đạt tần số AI hiệu dụng 8–10 Hz trên luồng video CCTV 24.0 FPS.")

p_reasons = doc.add_paragraph()
p_reasons.paragraph_format.space_before = Pt(4)
p_reasons.paragraph_format.space_after = Pt(3)
p_reasons.paragraph_format.line_spacing = 1.15
p_reasons.add_run("Bốn căn cứ khoa học và thực nghiệm then chốt dẫn tới quyết định lựa chọn sơ bộ này:\n")

reasons_list = [
    ("Độ phức tạp tính toán (GFLOPs) thấp nhất trong 4 mô hình: ", "YOLO26n chỉ tiêu tốn 5.89 GFLOPs tại 640x640 (giảm 32.7% so với YOLOv8n 8.75B, giảm 9.4% so với YOLO11n 6.50B và giảm 21.0% so với YOLO12n 7.46B; tại 960x960 là 12.30B vs v8n 19.69B) [ĐỌC TỪ ARTIFACT]. Với trần tính toán lý thuyết khiêm tốn khoảng 15–20 GFLOPS FP32 của chip Broadcom BCM2711 trên Pi 4, mức 5.89 GFLOPs là cơ sở kỹ thuật khả thi nhất để giảm thiểu nguy cơ quá tải CPU [SUY LUẬN]."),
    ("Độ chính xác tương đương trên tập thẩm định (Validation Split): ", "Đánh giá trực tiếp trên tập thẩm định (267 ảnh, 724 nhãn) cho thấy YOLO26n đạt mAP50 = 85.38% (@640) và 88.05% (@960) [ĐO TRỰC TIẾP TRÊN LAPTOP CPU]. Kiểm định thống kê Bootstrap Paired (B=1000) chứng minh khoảng tin cậy 95% của chênh lệch Δ mAP50 và Δ mAP50-95 giữa YOLO26n với cả 3 mô hình còn lại đều chứa 0 (p > 0.05). Nghĩa là không có bằng chứng về sự vượt trội hay sụt giảm độ chính xác của YOLO26n so với các ứng viên khác."),
    ("Tốc độ suy luận CPU trên máy tính phát triển nhanh nhất: ", "Đo lường trực tiếp trên CPU Laptop (Intel Core i5-10300H, 4 threads) ghi nhận YOLO26n đạt độ trễ trung bình 50.70 ms (19.72 FPS thuần) tại 640x640, nhanh hơn YOLOv8n (59.58 ms) và YOLO12n (73.43 ms). Trong bài kiểm thử tích hợp trên clip mô phỏng AI videotesst2.mp4 (240 frames), YOLO26n hoàn thành nhanh nhất với tổng thời gian 6.31 giây [ĐO TRỰC TIẾP TRÊN LAPTOP CPU]."),
    ("Kiến trúc Head loại bỏ DFL – Tối ưu cho CPU ARM: ", "Khác với YOLOv8/11/12 vẫn duy trì Distribution Focal Loss (DFL) với 16 bins hồi quy cho mỗi cạnh hộp đòi hỏi phép toán Softmax phức tạp ở đầu ra, YOLO26n dự đoán trực tiếp tọa độ hộp (Direct 4-reg), giảm tải đáng kể phép toán số học cho CPU [TRA CỨU NGOÀI].")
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
sec2.paragraph_format.space_before = Pt(10)
sec2.paragraph_format.space_after = Pt(4)
r = sec2.add_run("2. YÊU CẦU DỰ ÁN ĐÃ XÁC MINH (VERIFIED SYSTEM REQUIREMENTS)")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec2 = doc.add_paragraph()
p_sec2.paragraph_format.space_before = Pt(2)
p_sec2.paragraph_format.space_after = Pt(4)
p_sec2.paragraph_format.line_spacing = 1.15
p_sec2.add_run("Khảo sát các cấu hình chính thức trong mã nguồn dự án: configs/settings.yaml, tracking/tracker.py, configs/bytetrack_custom.yaml và configs/video_ground_truth.json xác nhận các ràng buộc kỹ thuật sau:\n")

req_tbl = doc.add_table(rows=7, cols=3)
req_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
req_tbl.autofit = False
req_col_widths = [Inches(1.8), Inches(2.2), Inches(2.8)]

headers_req = ["Hạng mục Hệ thống", "Thông số Kỹ thuật Xác minh", "Ý nghĩa Kiến trúc & Ràng buộc Triển khai"]
for idx, h in enumerate(headers_req):
    c = req_tbl.cell(0, idx)
    c.width = req_col_widths[idx]
    set_cell_background(c, HEX_NAVY)
    set_cell_margins(c, 80, 80, 100, 100)
    p = c.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(h)
    r.font.name = "Calibri"
    r.font.size = Pt(9)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

req_rows_data = [
    ("Tác vụ AI & Lớp nhận diện", "Phát hiện đơn lớp (nc: 1)\nLớp: bien-quang-cao", "Tập trung nhận diện biển hiệu, standee, biển bạt lấn chiếm hè phố theo Nghị định 168/2024/NĐ-CP Điều 12."),
    ("Môi trường Phần cứng đích", "Raspberry Pi 4 Model B\nQuad-core Cortex-A72 @ 1.5GHz\nRAM: 4GB / 8GB LPDDR4", "Thiết bị không có GPU rời, trần tính toán lý thuyết tối đa ~15-20 GFLOPS FP32. Yêu cầu mô hình có FLOPs tối thiểu để tránh nghẽn CPU."),
    ("Runtime & Định dạng", "ONNX Runtime CPUExecutionProvider\nPhiên bản ONNX Opset 18 (FP32)", "Triển khai đồ thị ONNX tĩnh qua tập lệnh ARM NEON SIMD, không nạp PyTorch cồng kềnh khi chạy thực tế."),
    ("Tần số khung hình & Bỏ qua frame", "Video input: 24.0 FPS (1080p/720p)\nCấu hình frame_skip: 2\nTần số AI yêu cầu: 8 - 10 Hz", "Cứ 3 khung hình liên tiếp thì chạy mô hình AI trên 1 khung hình, 2 khung hình còn lại chỉ đọc giải mã. Giảm tải suy luận cho CPU."),
    ("Thuật toán Bám vết (Tracking)", "ByteTrack (bytetrack_custom.yaml)\ntrack_high_thresh: 0.20\ntrack_low_thresh: 0.08, buffer: 60", "ByteTrack cần nhận cả các candidate boxes có độ tin cậy thấp (0.08 <= conf < 0.20) để liên kết vết bị che khuất ở giai đoạn 2."),
    ("Xác nhận Vi phạm Thời gian", "confirm_seconds: 3.0s\nmin_avg_confidence: 0.40\nrequire_stationary: true (disp < 50px)", "Biển hiệu phải đứng yên liên tục tối thiểu 3.0 giây trong ROI vỉa hè đa giác và diện tích chân đế overlap >= 30% mới phán quyết vi phạm.")
]

for row_idx, (c1, c2, c3) in enumerate(req_rows_data, 1):
    for col_idx, text in enumerate([c1, c2, c3]):
        c = req_tbl.cell(row_idx, col_idx)
        c.width = req_col_widths[col_idx]
        if row_idx % 2 == 1:
            set_cell_background(c, HEX_LIGHT_BG)
        set_cell_margins(c, 70, 70, 90, 90)
        set_cell_borders(c, top="CCCCCC", bottom="CCCCCC")
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(8.5)
        if col_idx == 0:
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY

doc.add_paragraph().paragraph_format.space_after = Pt(4)

# SECTION 3: BẢNG SO SÁNH 4 MÔ HÌNH
sec3 = doc.add_paragraph()
sec3.paragraph_format.space_before = Pt(10)
sec3.paragraph_format.space_after = Pt(4)
r = sec3.add_run("3. BẢNG SO SÁNH 4 MÔ HÌNH (COMPREHENSIVE MODEL COMPARISON MATRIX)")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec3 = doc.add_paragraph()
p_sec3.paragraph_format.space_before = Pt(2)
p_sec3.paragraph_format.space_after = Pt(4)
p_sec3.paragraph_format.line_spacing = 1.15
p_sec3.add_run("Dưới đây là ma trận đối soát toàn diện giữa 4 ứng viên: YOLOv8n (Retrain 960), YOLO11n (960), YOLO26n (960) và YOLO12n (Ứng viên bổ sung từ artifacts Colab). Toàn bộ dữ liệu đánh giá độ chính xác được thực hiện trên tập thẩm định (Validation split data/datasets/v13_clean/valid - 267 ảnh, 724 nhãn):\n")

comp_tbl = doc.add_table(rows=27, cols=6)
comp_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
comp_tbl.autofit = False
comp_col_widths = [Inches(1.8), Inches(0.9), Inches(0.9), Inches(1.1), Inches(0.9), Inches(1.2)]

comp_headers = [
    "Chỉ số Kỹ thuật & Thực nghiệm",
    "YOLOv8n\n(Retrain 960)",
    "YOLO11n\n(960)",
    "YOLO26n\n(Đề xuất sơ bộ)",
    "YOLO12n\n(Ứng viên phụ)",
    "Phân loại Bằng chứng\n(Evidence Tag)"
]

for idx, h in enumerate(comp_headers):
    c = comp_tbl.cell(0, idx)
    c.width = comp_col_widths[idx]
    set_cell_background(c, HEX_NAVY)
    set_cell_margins(c, 80, 80, 70, 70)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(h)
    r.font.name = "Calibri"
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

table_data = [
    # Nhóm 1: Kiến trúc & Kích thước
    ("Số lượng Tham số (Params)", "3.138 M", "2.590 M", "2.504 M (Nhẹ nhất)", "2.568 M", "[ĐỌC TỪ ARTIFACT]"),
    ("GFLOPs @ 640x640 (Vận hành)", "8.75 B", "6.50 B", "5.89 B (-32.7% vs v8)", "7.46 B", "[ĐỌC TỪ ARTIFACT]"),
    ("GFLOPs @ 960x960", "19.69 B", "14.80 B", "12.30 B (-37.5% vs v8)", "19.55 B", "[ĐỌC TỪ ARTIFACT]"),
    ("Kích thước trọng số (.pt)", "6.56 MB", "5.48 MB", "5.44 MB", "5.57 MB", "[ĐỌC TỪ ARTIFACT]"),
    ("Kích thước File ONNX @ 640", "12.77 MB", "10.60 MB", "9.79 MB (Nhỏ nhất)", "10.57 MB", "[ĐO TRỰC TIẾP]"),
    ("Cấu trúc Bounding Box Head", "DFL (16 bins)", "DFL (16 bins)", "No DFL / Direct 4-reg", "Area Attention A2", "[TRA CỨU NGOÀI]"),

    # Nhóm 2: Huấn luyện Colab & Fitness
    ("Số Epochs hoàn thành (p=25)", "100 / 100", "100 / 100", "82 (Dừng sớm @82)", "82 (Dừng sớm @82)", "[ĐỌC TỪ ARTIFACT]"),
    ("Best Epoch ghi nhận", "Epoch 82", "Epoch 79", "Epoch 57", "Epoch 57", "[ĐỌC TỪ ARTIFACT]"),
    ("Best Training Fitness", "0.64976", "0.65162", "0.65240 (Cao nhất)", "0.65065", "[ĐỌC TỪ ARTIFACT]"),
    ("Best mAP50 trên Colab (val960)", "0.8805", "0.8893", "0.8808", "0.8931", "[ĐỌC TỪ ARTIFACT]"),
    ("Best mAP50-95 trên Colab", "0.6241", "0.6252", "0.6270", "0.6237", "[ĐỌC TỪ ARTIFACT]"),

    # Nhóm 3: Đánh giá Độc lập trên Tập Validation (267 ảnh, 724 boxes)
    ("mAP50 @ 640x640 (Local CPU)", "0.8487", "0.8523", "0.8538", "0.8551", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("mAP50-95 @ 640x640 (Local CPU)", "0.5791", "0.5749", "0.5705", "0.5711", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Precision @ 640x640", "0.8945", "0.8785", "0.8675", "0.8457", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("Recall @ 640x640", "0.7850", "0.7818", "0.7928", "0.8122", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("mAP50 @ 960x960 (Local CPU)", "0.8781", "0.8892", "0.8805", "0.8932", "[ĐO TRỰC TIẾP TRÊN CPU]"),
    ("mAP50-95 @ 960x960 (Local CPU)", "0.6243", "0.6241", "0.6258", "0.6258", "[ĐO TRỰC TIẾP TRÊN CPU]"),

    # Nhóm 4: Thống kê Bootstrap Paired (B=1000, 139 base stems)
    ("mAP50 95% Bootstrap CI", "[0.808, 0.890]", "[0.813, 0.886]", "[0.807, 0.898]", "[0.819, 0.894]", "[ĐO TRỰC TIẾP]"),
    ("mAP50-95 95% Bootstrap CI", "[0.539, 0.607]", "[0.538, 0.601]", "[0.532, 0.600]", "[0.545, 0.603]", "[ĐO TRỰC TIẾP]"),
    ("Chênh lệch Δ mAP50 vs YOLO26n", "[-0.022, +0.031]", "[-0.018, +0.028]", "Mốc so sánh (0.00)", "[-0.023, +0.017]", "[ĐO TRỰC TIẾP]"),
    ("Chênh lệch Δ mAP50-95 vs YOLO26n", "[-0.030, +0.016]", "[-0.024, +0.020]", "Mốc so sánh (0.00)", "[-0.026, +0.013]", "[ĐO TRỰC TIẾP]"),

    # Nhóm 5: Benchmark Laptop CPU — Tham khảo gián tiếp cho Pi 4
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
        set_cell_margins(c, 50, 50, 70, 70)
        set_cell_borders(c, top="CCCCCC", bottom="CCCCCC")
        p = c.paragraphs[0]
        if col_idx in [1, 2, 3, 4, 5]:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(val)
        r.font.name = "Calibri"
        r.font.size = Pt(8.5)
        if col_idx == 0:
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY
        elif col_idx == 3:
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY
        elif "[ĐỌC TỪ ARTIFACT]" in val:
            r.font.color.rgb = COLOR_GREEN
        elif "[ĐO TRỰC TIẾP" in val:
            r.font.color.rgb = COLOR_BLUE

doc.add_paragraph().paragraph_format.space_after = Pt(4)

# Table: Benchmark trên Laptop CPU — Tham khảo gián tiếp cho Raspberry Pi 4
p_pi4_hdr = doc.add_paragraph()
p_pi4_hdr.paragraph_format.space_before = Pt(4)
p_pi4_hdr.paragraph_format.space_after = Pt(2)
r = p_pi4_hdr.add_run("Bảng Benchmark trên Laptop CPU — Tham khảo gián tiếp cho Raspberry Pi 4:")
r.font.name = "Calibri"
r.font.size = Pt(10)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

pi4_tbl = doc.add_table(rows=5, cols=6)
pi4_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
pi4_tbl.autofit = False
for idx, h in enumerate(comp_headers):
    c = pi4_tbl.cell(0, idx)
    c.width = comp_col_widths[idx]
    set_cell_background(c, "2B4C7E")
    set_cell_margins(c, 70, 70, 70, 70)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(h)
    r.font.name = "Calibri"
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

pi4_rows = [
    ("Độ trễ thực tế trên Pi 4 (ms)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
    ("Tốc độ FPS thực tế trên Pi 4 (FPS)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
    ("Mức tiêu thụ RAM đỉnh trên Pi 4 (MB)", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN PI 4]"),
    ("Năng lực tính toán lý thuyết tối đa", "~1.7 - 2.3 FPS", "~2.3 - 3.1 FPS", "~2.5 - 3.4 FPS", "~2.0 - 2.7 FPS", "[SUY LUẬN]"),
]

for row_idx, r_vals in enumerate(pi4_rows, 1):
    for col_idx, val in enumerate(r_vals):
        c = pi4_tbl.cell(row_idx, col_idx)
        c.width = comp_col_widths[col_idx]
        set_cell_background(c, "FFF5F5" if "CHƯA ĐO" in val else HEX_LIGHT_BG)
        set_cell_margins(c, 50, 50, 70, 70)
        set_cell_borders(c, top="FEB2B2" if "CHƯA ĐO" in val else "CCCCCC", bottom="FEB2B2" if "CHƯA ĐO" in val else "CCCCCC")
        p = c.paragraphs[0]
        if col_idx in [1, 2, 3, 4, 5]:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(val)
        r.font.name = "Calibri"
        r.font.size = Pt(8.5)
        if "CHƯA ĐO" in val:
            r.font.bold = True
            r.font.color.rgb = COLOR_RED
        elif col_idx == 0:
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# SECTION 4: TÍNH CÔNG BẰNG VÀ PHÂN TÍCH THỐNG KÊ
sec4 = doc.add_paragraph()
sec4.paragraph_format.space_before = Pt(10)
sec4.paragraph_format.space_after = Pt(4)
r = sec4.add_run("4. TÍNH CÔNG BẰNG VÀ PHÂN TÍCH THỐNG KÊ (FAIRNESS & STATISTICAL AUDIT)")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_fair = doc.add_paragraph()
p_fair.paragraph_format.space_before = Pt(2)
p_fair.paragraph_format.space_after = Pt(3)
p_fair.paragraph_format.line_spacing = 1.15
p_fair.add_run("Báo cáo phản biện kỹ thuật xem xét độc lập hai yếu tố: tính nhất quán trong điều kiện thực nghiệm và bản chất xác suất của các số liệu thu được:\n")

p_f1 = doc.add_paragraph()
p_f1.paragraph_format.left_indent = Inches(0.2)
p_f1.paragraph_format.space_before = Pt(2)
p_f1.paragraph_format.space_after = Pt(2)
p_f1.paragraph_format.line_spacing = 1.15
p_f1.add_run("4.1. Thẩm định Tính Công Bằng Huấn Luyện (Training Fairness Audit):\n").font.bold = True
p_f1.add_run("• Tính nhất quán siêu tham số: ").font.bold = True
p_f1.add_run("Cả 4 mô hình được huấn luyện trên cùng tập dữ liệu sạch v13_clean (1,042 train, 139 valid, 146 test), cùng độ phân giải imgsz=960, batch=8, epochs=100, optimizer=AdamW (lr0=0.002, lrf=0.01), seed=42, deterministic=True trên GPU Tesla T4 của Google Colab [ĐỌC TỪ ARTIFACT].\n")
p_f1.add_run("• Kiểm tra rò rỉ dữ liệu (Zero Data Leakage): ").font.bold = True
p_f1.add_run("Đã kiểm tra giao thoa tập hợp tên gốc base stem giữa train/valid/test. Kết quả ghi nhận chính xác 0 trường hợp trùng lặp giữa các tập phân chia [ĐO TRỰC TIẾP].\n")
p_f1.add_run("• Hiện tượng Dừng sớm (Early Stopping) tại Epoch 82: ").font.bold = True
p_f1.add_run("YOLO26n và YOLO12n dừng sớm ở epoch 82 do kích hoạt điều kiện patience=25 (best fitness đạt tại epoch 57). YOLOv8n và YOLO11n tiếp tục đủ 100 epochs nhưng best fitness vẫn rơi vào epoch 82 và 79. Đây là hành vi chuẩn mực của Early Stopping.")

p_f2 = doc.add_paragraph()
p_f2.paragraph_format.left_indent = Inches(0.2)
p_f2.paragraph_format.space_before = Pt(3)
p_f2.paragraph_format.space_after = Pt(2)
p_f2.paragraph_format.line_spacing = 1.15
p_f2.add_run("4.2. Phân tích Thống kê Paired Bootstrap (B=1,000) trên Tập Validation:\n").font.bold = True
p_f2.add_run("Chúng tôi thực hiện thuật toán Tái lấy mẫu Cặp có hoàn lại (Paired Bootstrap) B=1,000 lần trên 139 nhóm ảnh gốc độc lập (base stems) của tập thẩm định validation (267 ảnh, 724 nhãn) [ĐO TRỰC TIẾP]:\n")
p_f2.add_run("• Khoảng tin cậy 95% Bootstrap của từng mô hình: ").font.bold = True
p_f2.add_run("YOLOv8n đạt mAP50 = [0.8083, 0.8898]; YOLO11n đạt [0.8128, 0.8860]; YOLO26n đạt [0.8072, 0.8978]; YOLO12n đạt [0.8191, 0.8938].\n")
p_f2.add_run("• Chênh lệch từng cặp (Paired Differences vs YOLO26n): ").font.bold = True
p_f2.add_run("Khoảng tin cậy 95% của Δ mAP50 giữa YOLO26n và YOLOv8n là [-0.0223, +0.0312]; giữa YOLO26n và YOLO11n là [-0.0178, +0.0278]; giữa YOLO26n và YOLO12n là [-0.0233, +0.0173]. Khoảng tin cậy 95% của Δ mAP50-95 và Δ Recall giữa các cặp mô hình cũng đều chứa giá trị 0.\n")
p_f2.add_run("• Diễn giải thống kê chuẩn mực: ").font.bold = True
p_f2.add_run("Việc khoảng tin cậy 95% của chênh lệch chứa 0 đồng nghĩa với việc: CHƯA ĐỦ BẰNG CHỨNG THỐNG KÊ ĐỂ KẾT LUẬN CÓ SỰ KHÁC BIỆT về độ chính xác giữa 4 mô hình ở mức ý nghĩa alpha=0.05 (không bác bỏ giả thuyết H0). Báo cáo TUYỆT ĐỐI KHÔNG TUYÊN BỐ các mô hình này 'hoàn toàn tương đương', vì để khẳng định tính tương đương cần đặt trước biên dung sai tương đương và thực hiện kiểm định Two One-Sided Tests (TOST).")

p_f3 = doc.add_paragraph()
p_f3.paragraph_format.left_indent = Inches(0.2)
p_f3.paragraph_format.space_before = Pt(3)
p_f3.paragraph_format.space_after = Pt(2)
p_f3.paragraph_format.line_spacing = 1.15
p_f3.add_run("4.3. Phân biệt Bất định Mẫu với Biến động do Seed Huấn luyện:\n").font.bold = True
p_f3.add_run("Phép kiểm định Bootstrap ở trên chỉ đo lường bất định do kích thước mẫu thẩm định (267 ảnh validation). Phép thử này KHÔNG phản ánh biến động do ngẫu nhiên trong huấn luyện (Training Seed Variance) vì mỗi mô hình chỉ được huấn luyện 1 lần với seed=42 [CHƯA ĐO].")

# SECTION 5: LÝ DO CHỌN MÔ HÌNH ĐỀ XUẤT CHO RASPBERRY PI 4
sec5 = doc.add_paragraph()
sec5.paragraph_format.space_before = Pt(10)
sec5.paragraph_format.space_after = Pt(4)
r = sec5.add_run("5. LÝ DO CHỌN MÔ HÌNH ĐỀ XUẤT CHO RASPBERRY PI 4")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec5 = doc.add_paragraph()
p_sec5.paragraph_format.space_before = Pt(2)
p_sec5.paragraph_format.space_after = Pt(4)
p_sec5.paragraph_format.line_spacing = 1.15
p_sec5.add_run("Vì độ chính xác (mAP) giữa các mô hình không có sự khác biệt có ý nghĩa thống kê trên tập thẩm định, tiêu chí quyết định lựa chọn mô hình triển khai edge AI trên Raspberry Pi 4 tập trung vào độ phức tạp tính toán và cấu trúc kiến trúc:\n")

reasons_arch = [
    ("Khối lượng Tính toán Phù hợp Nhất với Giới hạn Phần cứng: ", "Chip Broadcom BCM2711 trên Pi 4 (4 nhân Cortex-A72 @ 1.5 GHz) có năng lực tính toán FP32 lý thuyết tối đa khoảng 15–20 GFLOPS. Về mặt số học lý tưởng thuần túy, phép chia không tính chi phí phụ: (15–20 GFLOPS) / 5.89 GFLOPs ≈ 2.5–3.4 FPS. Tuy nhiên, trong thực tế, các chi phí về truy xuất bộ nhớ, hệ điều hành và giải mã frame sẽ làm giảm con số này. Dù vậy, so với YOLOv8n (8.75 GFLOPs, lý tưởng chỉ đạt 1.7–2.3 FPS) thì YOLO26n với 5.89 GFLOPs vẫn là mô hình có khối lượng tính toán nhẹ nhất và triển vọng vận hành khả thi nhất [SUY LUẬN]."),
    ("Loại bỏ Distribution Focal Loss (DFL): ", "YOLOv8, 11 và 12 sử dụng DFL với 16 bins hồi quy cho mỗi cạnh hộp. Tại mỗi anchor (8,400 anchors ở 640x640), mô hình phải tính Softmax trên 16 giá trị cho 4 cạnh, tương đương hơn 537,600 phép toán Softmax mỗi frame. YOLO26n loại bỏ DFL, dự đoán trực tiếp tọa độ hộp (Direct 4-reg), triệt tiêu hoàn toàn gánh nặng tính toán Softmax ở đầu ra [TRA CỨU NGOÀI]."),
    ("Cung cấp sẵn 2 Biến thể ONNX Linh hoạt: ", "Gói artifacts của YOLO26n cung cấp cả best_img640_nmsNone.onnx (output [1, 5, 8400], tương thích 100% với ByteTrack) và bản End-to-End NMS-Free (best_img640_nmsFalse.onnx, output [1, 300, 6]), cho phép dự phòng phương án triệt tiêu biến thiên độ trễ NMS khi CPU bị nghẽn [ĐO TRỰC TIẾP]."),
    ("Kích thước File ONNX Nhẹ nhất: ", "Kích thước file ONNX của YOLO26n là 9.79 MB (so với 12.77 MB của YOLOv8n). Dung lượng nhẹ hơn giúp giảm thời gian nạp bộ nhớ và tiết kiệm dung lượng RAM."),
    ("Hiệu quả Kết hợp với Kỹ thuật Bỏ qua Khung hình (Frame-Skip): ", "Dự án sử dụng cấu hình frame_skip: 2 (suy luận 1 frame, giải mã 2 frame). Kỹ thuật này giúp khuếch đại thông lượng luồng camera lên gấp 3 lần so với tốc độ suy luận AI thuần túy, giúp hệ thống tiếp cận gần hơn với yêu cầu giám sát thời gian thực [SUY LUẬN].")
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
sec6.paragraph_format.space_before = Pt(10)
sec6.paragraph_format.space_after = Pt(4)
r = sec6.add_run("6. VIỆC CHƯA LÀM ĐƯỢC VÀ GIỚI HẠN (LIMITATIONS & GAPS)")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec6 = doc.add_paragraph()
p_sec6.paragraph_format.space_before = Pt(2)
p_sec6.paragraph_format.space_after = Pt(4)
p_sec6.paragraph_format.line_spacing = 1.15
p_sec6.add_run("Các giới hạn kỹ thuật cần được ghi nhận minh bạch trong báo cáo:\n")

limits = [
    ("Chưa đo đạc trực tiếp trên Raspberry Pi 4: ", "Hiện tại chưa có bo mạch Pi 4 vật lý để kết nối chạy thử nghiệm. Các nhận định về tính khả thi của Pi 4 hoàn toàn dựa trên suy luận từ thông số GFLOPs và kết quả đo gián tiếp trên CPU Laptop. Chưa thể khẳng định tốc độ, độ trễ hay mức RAM thực tế trên Pi 4 [CHƯA ĐO TRÊN RASPBERRY PI 4]."),
    ("Giới hạn của Thử nghiệm Bám vết (Tracking): ", "Thử nghiệm video bám vết chỉ được thực hiện trên 1 clip mô phỏng AI 240 frames (10 giây, videotesst2.mp4) với 5 đối tượng gán nhãn. Kết quả ghi nhận cả 4 mô hình đều có 1 FN (do đối tượng xuất hiện muộn không đủ 3.0s xác nhận), và YOLO26n có 1 FP trên đối tượng ngoài nhãn. Đây là thử nghiệm tích hợp sơ bộ, chưa đủ cơ sở để kết luận mô hình ổn định hơn trên các tình huống CCTV phức tạp nói chung [ĐO TRỰC TIẾP]."),
    ("Chưa kiểm thử biến động qua nhiều Seeds huấn luyện: ", "Cả 4 mô hình mới chỉ được huấn luyện 1 lần với seed=42. Chưa đo lường được phương sai huấn luyện của thuật toán học [CHƯA ĐO]."),
    ("Chưa thực hiện Lượng tử hóa INT8 (Quantization): ", "Các mô hình mới dừng lại ở định dạng FP32 ONNX. Trên CPU ARM, việc lượng tử hóa INT8 có thể giúp giảm RAM và tăng tốc nhưng chưa được triển khai [CHƯA XÁC MINH]."),
    ("Độ phân giải 960x960 có chi phí tính toán cao: ", "Độ trễ suy luận ở 960x960 trên CPU Laptop đã tốn 149–209 ms. Với mức tải này, 960x960 rất khó đáp ứng yêu cầu thời gian thực trên CPU nhúng nếu không có bộ gia tốc phần cứng NPU rời [SUY LUẬN].")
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
sec7.paragraph_format.space_before = Pt(10)
sec7.paragraph_format.space_after = Pt(4)
r = sec7.add_run("7. CÁC BƯỚC TIẾP THEO KHI CÓ THIẾT BỊ THẬT (ACTIONABLE NEXT STEPS)")
r.font.name = "Calibri"
r.font.size = Pt(12.5)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_sec7 = doc.add_paragraph()
p_sec7.paragraph_format.space_before = Pt(2)
p_sec7.paragraph_format.space_after = Pt(4)
p_sec7.paragraph_format.line_spacing = 1.15
p_sec7.add_run("Kế hoạch kiểm chuẩn 5 bước cần thực hiện ngay khi có phần cứng Raspberry Pi 4 vật lý:\n")

steps = [
    ("Bước 1: Thiết lập Hệ điều hành & Môi trường ARM64 Chuẩn mực", "Cài đặt Raspberry Pi OS 64-bit (Debian 12 Bookworm). Gắn quạt tản nhiệt chủ động 5V và vỏ tản nhiệt nhôm để duy trì xung nhịp 1.5 GHz không bị tụt xung. Thiết lập governor hiệu năng cao performance."),
    ("Bước 2: Cài đặt và Cấu hình ONNX Runtime Tối ưu ARM64", "Cài đặt Python 3.11/3.12, cài đặt onnxruntime tối ưu cho ARM64. Cấu hình session_options.intra_op_num_threads = 4 để tận dụng 4 nhân Cortex-A72 và bật graph_optimization_level = ORT_ENABLE_ALL."),
    ("Bước 3: Thực hiện Benchmark Đo Đạc Thực Tế Đối chứng", "Chạy script đo lặp lại 100 lần suy luận trên các khung hình mẫu từ camera CCTV. Ghi nhận chính xác: Độ trễ TB (Mean ms), p50 ms, p95 ms, độ lệch chuẩn (Std), nhiệt độ chip (vcgencmd measure_temp), và mức chiếm dụng RAM RSS đỉnh (psutil)."),
    ("Bước 4: Thử nghiệm Lượng tử hóa INT8 (Post-Training Quantization)", "Sử dụng công cụ ONNX Runtime Quantization Tool với 100 ảnh mẫu không nhãn từ tập train để cân chỉnh và xuất mô hình INT8. Đánh giá độ sụt giảm mAP50 so với mức tăng tốc đạt được."),
    ("Bước 5: Thẩm định & Ra Quyết định Chốt Kiến trúc Cuối cùng", "So sánh đối đầu trực tiếp giữa YOLO26n và YOLO11n trên thiết bị thật. Nếu YOLO26n duy trì được tốc độ suy luận ổn định và pipeline đạt yêu cầu giám sát, chính thức chốt YOLO26n làm mô hình thương phẩm đóng gói cho đồ án tốt nghiệp.")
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
doc.add_paragraph().paragraph_format.space_after = Pt(8)
p_ftr = doc.add_paragraph()
p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
r_ftr = p_ftr.add_run("--- HẾT BÁO CÁO PHẢN BIỆN KỸ THUẬT (ĐỒ ÁN TỐT NGHIỆP 2026) ---")
r_ftr.font.name = "Calibri"
r_ftr.font.size = Pt(9)
r_ftr.font.italic = True
r_ftr.font.color.rgb = COLOR_MUTED

out_docx = Path("bao_cao_so_sanh_v2.docx")
doc.save(str(out_docx))
print(f"[✓] Đã tạo thành công file Word v2: {out_docx.resolve()}")

# Also attempt to overwrite bao_cao_so_sanh.docx if not locked by Word
try:
    doc.save("bao_cao_so_sanh.docx")
    print("[✓] Đã cập nhật đè thành công file: bao_cao_so_sanh.docx")
except Exception as e:
    print(f"[i] File bao_cao_so_sanh.docx đang được mở trong Word: {e}")

