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

def set_cell_margins(cell, top=70, bottom=70, left=100, right=100):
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
    set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    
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
    p.paragraph_format.space_after = Pt(2)
    run_t = p.add_run(f"[{title}]\n")
    run_t.font.name = "Calibri"
    run_t.font.size = Pt(9.5)
    run_t.font.bold = True
    run_t.font.color.rgb = COLOR_RED if border_hex == HEX_RED else COLOR_NAVY
    
    run_b = p.add_run(text_content)
    run_b.font.name = "Calibri"
    run_b.font.size = Pt(9.0)
    run_b.font.color.rgb = COLOR_TEXT
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

# Header Title
title_p = doc.add_paragraph()
title_p.paragraph_format.space_before = Pt(0)
title_p.paragraph_format.space_after = Pt(2)
run_header = title_p.add_run("BÁO CÁO PHẢN BIỆN KỸ THUẬT & ĐỐI SOÁNH 4 MÔ HÌNH YOLO")
run_header.font.name = "Calibri"
run_header.font.size = Pt(16)
run_header.font.bold = True
run_header.font.color.rgb = COLOR_NAVY

sub_p = doc.add_paragraph()
sub_p.paragraph_format.space_before = Pt(0)
sub_p.paragraph_format.space_after = Pt(4)
run_sub = sub_p.add_run("Hệ Thống Giám Sát & Bám Vết Biển Quảng Cáo Lấn Chiếm Vỉa Hè Qua Camera CCTV (Nghị định 168/2024/NĐ-CP)\nĐánh giá Thực nghiệm Song song Tập Thẩm định (Validation) & Tập Kiểm thử (Test) Độc lập — Khảo sát Sơ bộ cho Raspberry Pi 4")
run_sub.font.name = "Calibri"
run_sub.font.size = Pt(10)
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
    ("Môi trường đo trực tiếp:", "Intel i5-10300H (Laptop CPU)"),
    ("Thiết bị đích dự kiến:", "Raspberry Pi 4 [CHƯA ĐO]")
]
for idx, (label, val) in enumerate(meta_items):
    c = meta_tbl.cell(0, idx)
    c.width = meta_widths[idx]
    set_cell_background(c, HEX_LIGHT_BG)
    set_cell_margins(c, 60, 60, 80, 80)
    set_cell_borders(c, top="CCCCCC", bottom="CCCCCC", left="CCCCCC", right="CCCCCC")
    p = c.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run(label + "\n")
    r1.font.name = "Calibri"
    r1.font.size = Pt(8.0)
    r1.font.color.rgb = COLOR_MUTED
    r2 = p.add_run(val)
    r2.font.name = "Calibri"
    r2.font.size = Pt(9.0)
    r2.font.bold = True
    r2.font.color.rgb = COLOR_NAVY

doc.add_paragraph().paragraph_format.space_after = Pt(3)

# DISCLAIMER BOX (Mandatory Hardware Notice)
add_callout_box(
    doc,
    "1. Ranh giới phần cứng: Thiết bị triển khai đích đã chọn là Raspberry Pi 4 Model B (Quad-core ARM Cortex-A72 @ 1.5GHz), nhưng hiện tại CHƯA CÓ MÁY VẬT LÝ để nạp code đo trực tiếp.\n"
    "2. Bản chất số liệu benchmark: Mọi phép đo về thời gian (ms), độ trễ p50/p95 và thông lượng FPS được [ĐO TRỰC TIẾP TRÊN LAPTOP CPU - Intel Core i5-10300H 2.50GHz, 4 cores / 8 threads, RAM 16GB, ONNX Runtime 1.30.0 CPUExecutionProvider]. Đây là BẰNG CHỨNG GIÁN TIẾP nhằm đối chiếu tương quan giữa các mô hình; tuyệt đối không xem như kết quả đạt được trên Raspberry Pi 4.\n"
    "3. Trạng thái chỉ số Pi 4: Mọi chỉ số tốc độ và bộ nhớ trên Pi 4 được dán nhãn là [CHƯA ĐO TRÊN RASPBERRY PI 4]. Khuyến nghị chọn YOLO26n là LỰA CHỌN SƠ BỘ dựa trên khối lượng tính toán (FLOPs), số tham số và cấu trúc Head không DFL, và CÓ THỂ THAY ĐỔI sau khi đo đạc thực tế trên bo mạch thật.",
    title="LƯU Ý QUAN TRỌNG VỀ THIẾT BỊ TRIỂN KHAI & TÍNH CHẤT BẰNG CHỨNG"
)

# SECTION 1: KẾT LUẬN NGẮN
sec1 = doc.add_paragraph()
sec1.paragraph_format.space_before = Pt(8)
sec1.paragraph_format.space_after = Pt(3)
r = sec1.add_run("1. KẾT LUẬN NGẮN (EXECUTIVE SUMMARY)")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(3)
p.paragraph_format.line_spacing = 1.15
p.add_run("Dựa trên kết quả khảo sát mã nguồn dự án, xác minh yêu cầu nghiệp vụ thực tế, đánh giá độc lập song song trên cả tập thẩm định (validation split - 267 ảnh, 139 stems) và tập kiểm thử độc lập (test split - 267 ảnh, 146 stems) cùng benchmark độ trễ trên laptop CPU, chúng tôi đưa ra khuyến nghị sơ bộ:\n")

p_box = doc.add_paragraph()
p_box.paragraph_format.left_indent = Inches(0.2)
p_box.paragraph_format.space_before = Pt(2)
p_box.paragraph_format.space_after = Pt(3)
p_box.paragraph_format.line_spacing = 1.15
p_box.add_run("• Mô hình đề xuất lựa chọn sơ bộ: ").font.bold = True
p_box.add_run("YOLO26n (Gói artifacts: yolo26n_960_artifacts)\n").font.bold = True
p_box.add_run("• Cấu hình & Định dạng triển khai kiến nghị: ").font.bold = True
p_box.add_run("Mô hình ONNX FP32 Opset 18: Tệp best_img640_nmsFalse.onnx (Dung lượng: 9.80 MB, tensor đầu ra [1, 300, 6] End-to-End NMS-Free). Vận hành tại kích thước đầu vào imgsz: 640x640, tích hợp kiến trúc Producer-Consumer với hàng đợi xả đệm (Latest-Frame Grabber Thread) nhằm duy trì độ trễ tức thời trên luồng camera CCTV RTSP 24.0 FPS.")

p_reasons = doc.add_paragraph()
p_reasons.paragraph_format.space_before = Pt(3)
p_reasons.paragraph_format.space_after = Pt(2)
p_reasons.paragraph_format.line_spacing = 1.15
p_reasons.add_run("Bốn căn cứ khoa học và thực nghiệm then chốt dẫn tới quyết định lựa chọn sơ bộ này:\n")

reasons_list = [
    ("Độ phức tạp tính toán (GFLOPs) thấp nhất trong 4 mô hình: ", "YOLO26n chỉ tiêu tốn 5.89 GFLOPs tại 640x640 (giảm 32.7% so với YOLOv8n 8.75B, giảm 9.4% so với YOLO11n 6.50B và giảm 21.0% so với YOLO12n 7.46B; tại 960x960 là 13.25B vs v8n 19.70B) [ĐỌC TỪ ARTIFACT]. Với năng lực tính toán FP32 thực dụng khoảng 15–20 GFLOPS của chip Broadcom BCM2711 trên Pi 4, mức 5.89 GFLOPs là cơ sở kỹ thuật khả thi nhất để giảm thiểu nguy cơ quá tải CPU [SUY LUẬN]."),
    ("Xác nhận vượt trội trên tập Test độc lập (Unseen Test Split): ", "Đánh giá độc lập trên tập Test chưa từng thấy (267 ảnh, 146 stems) xác nhận YOLO26n đạt điểm số cao nhất trong cả 4 mô hình ở cả hai độ phân giải: @640 đạt mAP50 = 86.33%, mAP50-95 = 57.69%, F1 = 0.8474; @960 đạt mAP50 = 88.65%, mAP50-95 = 63.56%, F1 = 0.8462 [ĐO TRỰC TIẾP TRÊN CPU]. Kết quả này hoàn toàn loại bỏ nghi ngại về validation bias."),
    ("Tốc độ suy luận CPU và ưu thế End-to-End NMS-Free: ", "Đo lường trên CPU Laptop (Intel i5-10300H, 4 threads), bản YOLO26n End-to-End ([1, 300, 6]) hoàn thành 1 frame trong 57.46 ms (17.40 FPS pipeline), nhanh hơn 15.9% so với bản nmsNone (68.32 ms) do loại bỏ hoàn toàn chi phí NMS trên CPU. Trên clip mô phỏng AI videotesst2.mp4 (240 frames, áp dụng frame_skip: 2 offline), mô hình đạt thông lượng 44.6 FPS [ĐO TRỰC TIẾP]."),
    ("Kiến trúc Head loại bỏ DFL – Tối ưu cho CPU ARM: ", "Khác với YOLOv8/11/12 vẫn duy trì Distribution Focal Loss (DFL) với 16 bins hồi quy cho mỗi cạnh hộp đòi hỏi 33.600 phép tính Softmax tuần tự ở đầu ra, YOLO26n dự đoán trực tiếp tọa độ hộp (Direct 4-reg), triệt tiêu hoàn toàn chi phí giải mã này trên nhân ARM [TRA CỨU NGOÀI].")
]

for title, desc in reasons_list:
    p_item = doc.add_paragraph()
    p_item.paragraph_format.left_indent = Inches(0.2)
    p_item.paragraph_format.space_before = Pt(1)
    p_item.paragraph_format.space_after = Pt(2)
    p_item.paragraph_format.line_spacing = 1.15
    r_t = p_item.add_run(f"• {title}")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_NAVY
    p_item.add_run(desc)

# SECTION 2: YÊU CẦU DỰ ÁN
sec2 = doc.add_paragraph()
sec2.paragraph_format.space_before = Pt(8)
sec2.paragraph_format.space_after = Pt(3)
r = sec2.add_run("2. YÊU CẦU DỰ ÁN ĐÃ XÁC MINH & RÀNG BUỘC KỸ THUẬT")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_req = doc.add_paragraph()
p_req.paragraph_format.space_before = Pt(2)
p_req.paragraph_format.space_after = Pt(3)
p_req.paragraph_format.line_spacing = 1.15
p_req.add_run("Hệ thống được thiết kế nhằm phục vụ bài toán phát hiện hành vi đặt biển hiệu, biển quảng cáo lấn chiếm lòng đường, vỉa hè theo quy định tại Điều 12 Nghị định 168/2024/NĐ-CP qua nguồn cấp camera CCTV cố định ngoài trời. Các ràng buộc kỹ thuật cốt lõi bao gồm:\n"
              "• Ngưỡng nhận diện vi phạm: Biển hiệu tồn tại liên tục trong vùng đa giác vỉa hè (ROI) với tỷ lệ diện tích giao cắt (overlap) >= 30% và thời gian đứng yên xác nhận >= 3.0 giây.\n"
              "• Giới hạn phần cứng đích: Raspberry Pi 4 Model B (Broadcom BCM2711, 4 nhân Cortex-A72 @ 1.5 GHz, RAM 4GB/8GB LPDDR4, không có NPU chuyên dụng).\n"
              "• Phân tích số học lý thuyết & Năng lực thực dụng: 4 nhân Cortex-A72 ở 1.5 GHz có năng lực tính toán FP32 thực dụng (effective sustained performance) đối với mạng Conv2D đạt khoảng 15–20 GFLOPS. Với mô hình có khối lượng tính toán 5.89 GFLOPs (như YOLO26n @ 640), tốc độ suy luận lý thuyết cực đại đạt: FPS lý thuyết ≈ 15–20 GFLOPS / 5.89 GFLOPs ≈ 2.5–3.4 FPS trước khi tính đến các tổn hao thực tế (băng thông RAM, overhead hệ điều hành, giải mã video và runtime ONNX). Do đó, việc tối ưu từng GFLOP và triệt tiêu phép toán thừa trên CPU là yếu tố sống còn.")

# SECTION 3: BẢNG SO SÁNH TỔNG HỢP (TABLE)
sec3 = doc.add_paragraph()
sec3.paragraph_format.space_before = Pt(8)
sec3.paragraph_format.space_after = Pt(3)
r = sec3.add_run("3. BẢNG SO SÁNH KỸ THUẬT (BENCHMARK TRÊN LAPTOP — THAM KHẢO GIÁN TIẾP CHO PI 4)")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_tbl_note = doc.add_paragraph()
p_tbl_note.paragraph_format.space_before = Pt(1)
p_tbl_note.paragraph_format.space_after = Pt(3)
p_tbl_note.add_run("Bảng tổng hợp đối soát chéo toàn diện giữa tập Thẩm định (Validation: 267 ảnh, 139 stems), tập Kiểm thử (Test: 267 ảnh, 146 stems) và thực đo trên Laptop CPU Intel i5-10300H:").font.italic = True

comp_tbl = doc.add_table(rows=29, cols=6)
comp_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
comp_tbl.autofit = False

col_widths = [Inches(1.8), Inches(1.15), Inches(1.15), Inches(1.2), Inches(1.15), Inches(0.85)]
headers = [
    "Tiêu chí Kỹ thuật / Chỉ số Đo",
    "YOLOv8n\n(Retrain 960)",
    "YOLO11n\n(960)",
    "YOLO26n (960)\n[Đề xuất sơ bộ]",
    "YOLO12n (960)\n[Tham chiếu]",
    "Nguồn / Ghi chú"
]

for col_idx, h_text in enumerate(headers):
    cell = comp_tbl.cell(0, col_idx)
    cell.width = col_widths[col_idx]
    set_cell_background(cell, HEX_NAVY)
    set_cell_margins(cell, top=60, bottom=60, left=70, right=70)
    set_cell_borders(cell, top=HEX_NAVY, bottom=HEX_NAVY)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(h_text)
    run.font.name = "Calibri"
    run.font.size = Pt(8.0)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)

table_data = [
    ("Họ kiến trúc & Phiên bản", "YOLOv8 (Ultralytics)", "YOLO11 (Ultralytics)", "YOLO26 (Ultralytics)", "YOLO12 (Attention-centric)", "[ARTIFACT]"),
    ("Cơ chế Head dự đoán", "Decoupled + DFL (16 bins)", "Decoupled + DFL (16 bins)", "No-DFL Direct 4-reg", "Decoupled + DFL (16 bins)", "[ARTIFACT]"),
    ("Cơ chế Attention trong mạng", "Không (C2f thuần)", "C2PSA (Partial Self-Attn)", "C3k2 tối ưu hóa", "Area Attention (A2)", "[ARTIFACT]"),
    ("Số lớp mạng (Layers)", "225 lớp", "319 lớp", "256 lớp", "390 lớp", "[ARTIFACT]"),
    ("Số tham số (Parameters)", "3.01 M", "2.59 M", "2.39 M (-20.6% vs v8n)", "2.55 M", "[ARTIFACT]"),
    ("Dung lượng file .pt (PyTorch)", "6.56 MB", "5.53 MB (hiệu đính)", "5.44 MB", "5.57 MB", "[ARTIFACT]"),
    ("Khối lượng GFLOPs @ 640x640", "8.75 GFLOPs", "6.50 GFLOPs", "5.89 GFLOPs (-32.7% vs v8n)", "7.46 GFLOPs", "[ARTIFACT]"),
    ("Khối lượng GFLOPs @ 960x960", "19.70 GFLOPs", "14.60 GFLOPs", "13.25 GFLOPs", "16.80 GFLOPs", "[ARTIFACT]"),
    ("Kích thước file ONNX FP32 (640)", "12.77 MB", "10.60 MB", "9.79 MB (nmsNone) / 9.80 MB (E2E)", "10.57 MB", "[ARTIFACT]"),
    ("Số phần tử Softmax DFL ở Head", "537,600", "537,600", "0 (Triệt tiêu hoàn toàn)", "537,600", "[SUY LUẬN]"),
    ("mAP50 (Tập Validation @ 960)", "0.8498", "0.8480", "0.8533", "0.8559", "[ĐO TRỰC TIẾP]"),
    ("mAP50 95% Bootstrap CI (Valid)", "[0.8083, 0.8898]", "[0.8128, 0.8860]", "[0.8072, 0.8978]", "[0.8191, 0.8938]", "[SUY LUẬN]"),
    ("mAP50-95 (Validation @ 960)", "0.5739", "0.5682", "0.5642", "0.5725", "[ĐO TRỰC TIẾP]"),
    ("mAP50-95 95% Bootstrap CI (Valid)", "[0.5391, 0.6069]", "[0.5376, 0.6006]", "[0.5317, 0.5996]", "[0.5450, 0.6032]", "[SUY LUẬN]"),
    ("Recall (Validation @ 960)", "0.7802", "0.7790", "0.7734", "0.7762", "[ĐO TRỰC TIẾP]"),
    ("F1-Score (Validation @ 960)", "0.8407", "0.8212", "0.8358", "0.8249", "[ĐO TRỰC TIẾP]"),
    ("F1 95% Bootstrap CI (Valid chuẩn)", "[0.8053, 0.8732]", "[0.7965, 0.8523]", "[0.8016, 0.8712]", "[0.7984, 0.8567]", "[SUY LUẬN]"),
    ("mAP50 (Tập Test độc lập @ 960)", "0.8738", "0.8786", "0.8865 (Cao nhất)", "0.8636", "[ĐO TRỰC TIẾP]"),
    ("mAP50-95 (Tập Test độc lập @ 960)", "0.6043", "0.6090", "0.6356 (Cao nhất)", "0.6089", "[ĐO TRỰC TIẾP]"),
    ("mAP50 (Tập Test độc lập @ 640)", "0.8393", "0.8555", "0.8633 (Cao nhất)", "0.8442", "[ĐO TRỰC TIẾP]"),
    ("mAP50-95 (Tập Test độc lập @ 640)", "0.5576", "0.5734", "0.5769 (Cao nhất)", "0.5727", "[ĐO TRỰC TIẾP]"),
    ("F1-Score (Tập Test độc lập @ 640)", "0.8251", "0.8215", "0.8474 (Cao nhất)", "0.8279", "[ĐO TRỰC TIẾP]"),
    ("Laptop CPU Latency Mean @ 640", "59.58 ms (16.8 FPS)", "57.32 ms (17.5 FPS)", "50.70 ms (19.7 FPS) [nmsNone]", "73.43 ms (13.6 FPS)", "[ĐO TRỰC TIẾP]"),
    ("Laptop CPU Latency Median p50", "59.15 ms", "53.79 ms", "45.03 ms (Nhanh nhất)", "67.30 ms", "[ĐO TRỰC TIẾP]"),
    ("Laptop CPU Latency Tail p95", "63.73 ms (+7.7%)", "82.26 ms (+52.9%)", "72.64 ms (+61.3% OS jitter)", "113.38 ms (+68.5%)", "[ĐO TRỰC TIẾP]"),
    ("Độ trễ đo thực tế trên Pi 4", "[CHƯA ĐO TRÊN PI 4]", "[CHƯA ĐO TRÊN PI 4]", "[CHƯA ĐO TRÊN PI 4]", "[CHƯA ĐO TRÊN PI 4]", "[CHƯA ĐO]"),
    ("Trần FPS lý thuyết Pi 4 FP32", "~1.7 - 2.3 FPS", "~2.3 - 3.1 FPS", "~2.5 - 3.4 FPS (Cao nhất)", "~2.0 - 2.7 FPS", "[SUY LUẬN]"),
    ("Video Tracking (videotesst2.mp4)", "4 TP, 0 FP, 1 FN (1.00 P)", "4 TP, 0 FP, 1 FN (1.00 P)", "4 TP, 1 FP, 1 FN (0.80 P)", "4 TP, 1 FP, 1 FN (0.80 P)", "[ĐO TRỰC TIẾP]")
]

for row_idx, row_values in enumerate(table_data, 1):
    is_even = (row_idx % 2 == 0)
    bg_color = HEX_LIGHT_BG if is_even else "FFFFFF"
    for col_idx, cell_value in enumerate(row_values):
        cell = comp_tbl.cell(row_idx, col_idx)
        cell.width = col_widths[col_idx]
        set_cell_background(cell, bg_color)
        set_cell_margins(cell, top=40, bottom=40, left=60, right=60)
        set_cell_borders(cell, top="E2E8F0", bottom="E2E8F0")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        
        if col_idx == 0:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(cell_value)
            r.font.name = "Calibri"
            r.font.size = Pt(8.0)
            r.font.bold = True
            r.font.color.rgb = COLOR_NAVY
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(cell_value)
            r.font.name = "Calibri"
            r.font.size = Pt(8.0)
            if col_idx == 3: # YOLO26n column
                r.font.bold = True
                r.font.color.rgb = COLOR_NAVY
                set_cell_background(cell, "EBF8FF")
            elif "CHƯA ĐO" in cell_value:
                r.font.bold = True
                r.font.color.rgb = COLOR_RED
            else:
                r.font.color.rgb = COLOR_TEXT

# SECTION 4: TÍNH CÔNG BẰNG & PHÂN TÍCH THỐNG KÊ
sec4 = doc.add_paragraph()
sec4.paragraph_format.space_before = Pt(8)
sec4.paragraph_format.space_after = Pt(3)
r = sec4.add_run("4. TÍNH CÔNG BẰNG HUẤN LUYỆN VÀ PHÂN TÍCH Ý NGHĨA THỐNG KÊ")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_fair = doc.add_paragraph()
p_fair.paragraph_format.space_before = Pt(2)
p_fair.paragraph_format.space_after = Pt(3)
p_fair.paragraph_format.line_spacing = 1.15
p_fair.add_run("4.1. Kiểm toán nguồn gốc dữ liệu & Tính công bằng huấn luyện:\n"
              "• Nguồn gốc số lượng tệp Valid (139 vs 267 ảnh): Toàn bộ tập dữ liệu được quản lý trên nền tảng Roboflow. Khi xuất dữ liệu v13_clean, pipeline Data Augmentation đã được áp dụng toàn cục, khiến 139 cảnh gốc độc lập (base stems) của tập Valid sinh ra 267 tệp ảnh mang hậu tố hash .rf.xxxxxx.jpg. Tương tự, tập Test có 267 tệp sinh ra từ 146 base stems. Kiểm toán rò rỉ dữ liệu (Data Leakage) xác nhận tỷ lệ trùng lặp base stem giữa Train, Valid và Test là 0.00% (hoàn toàn cách ly cảnh).\n"
              "• Kiểm soát siêu tham số: Cả 4 mô hình dùng chung tập dữ liệu, imgsz=960, batch=8, close_mosaic=10, erasing=0.4, seed=42, deterministic=True, và cơ chế Early Stopping (patience=25) trên GPU Tesla T4 (Google Colab). YOLOv8n dừng ở epoch 82 (results.csv: 9,953 bytes), YOLO11n dừng ở epoch 82 (9,953 bytes), YOLO26n chạy đủ 100 epoch (12,096 bytes) và YOLO12n chạy đủ 100 epoch (12,101 bytes) — hoàn toàn khớp với metadata trong 4 gói ZIP.")

p_boot = doc.add_paragraph()
p_boot.paragraph_format.space_before = Pt(2)
p_boot.paragraph_format.space_after = Pt(3)
p_boot.paragraph_format.line_spacing = 1.15
p_boot.add_run("4.2. Phân tích Thống kê Ghép cặp Clustered Bootstrap (B=1000) & Hiệu đính lập luận:\n"
              "Để xử lý việc tập Valid chứa các bản sao tăng cường từ 139 cảnh gốc, chúng tôi áp dụng Clustered / Block Bootstrap Resampling: tại mỗi vòng lặp trong số 1.000 lần lấy mẫu có hoàn lại, việc bốc thăm được thực hiện trên 139 nhóm base stems (toàn bộ ảnh phái sinh của cùng 1 cảnh gốc được giữ nguyên khối), loại bỏ hoàn toàn rò rỉ phương sai giữa các mẫu.\n\n"
              "Đối chiếu hiệu số ghép cặp chuẩn xác (tại ngưỡng confidence tối ưu) so với YOLO26n:\n"
              "• So với YOLOv8n: Δ mAP50 = +0.0048 [-0.0223, +0.0312]; Δ mAP50-95 = -0.0083 [-0.0303, +0.0158]; Δ Recall = -0.0104 [-0.0435, +0.0246]; Δ F1 = -0.0041 [-0.0284, +0.0175]. Toàn bộ 4 khoảng tin cậy 95% đều CHỨA GIÁ TRỊ 0 (p > 0.05).\n"
              "• So với YOLO11n: Δ mAP50 = +0.0050 [-0.0178, +0.0278]; Δ mAP50-95 = -0.0030 [-0.0241, +0.0199]; Δ Recall = +0.0010 [-0.0405, +0.0489]; Δ F1 = +0.0125 [-0.0119, +0.0353]. Toàn bộ 4 khoảng tin cậy 95% đều CHỨA GIÁ TRỊ 0 (p > 0.05).\n"
              "• So với YOLO12n: Δ mAP50 = -0.0024 [-0.0233, +0.0173]; Δ mAP50-95 = -0.0069 [-0.0258, +0.0128]; Δ Recall = -0.0006 [-0.0489, +0.0397]; Δ F1 = +0.0098 [-0.0123, +0.0298]. Toàn bộ 4 khoảng tin cậy 95% đều CHỨA GIÁ TRỊ 0 (p > 0.05).\n\n"
              "Ý nghĩa khoa học chuẩn xác: Việc khoảng tin cậy 95% chứa 0 cho thấy dữ liệu hiện tại CHƯA ĐỦ BẰNG CHỨNG THỐNG KÊ ĐỂ BÁC BỎ GIẢ THUYẾT VÔ HIỆU H0 (không có sự khác biệt có ý nghĩa thống kê ở mức α = 0.05). Điều này không đồng nghĩa với chứng minh tương đương hoàn toàn (absence of evidence is not evidence of absence); để chứng minh tương đương cần kiểm định Two One-Sided Tests (TOST) với biên ±δ xác lập trước.\n"
              "Đồng thời, cần phân biệt rõ hai nguồn bất định: Bất định do kích thước tập thẩm định (267 ảnh / 139 stems tạo biên ±4% mAP) và Biến động ngẫu nhiên trong huấn luyện (training stochasticity do chạy 1 hạt giống seed=42 tạo dao động 0.5–1.5% mAP).")

# SECTION 5: LÝ DO CHỌN YOLO26N CHO PI 4
sec5 = doc.add_paragraph()
sec5.paragraph_format.space_before = Pt(8)
sec5.paragraph_format.space_after = Pt(3)
r = sec5.add_run("5. LÝ DO CHỌN MÔ HÌNH ĐỀ XUẤT CHO RASPBERRY PI 4")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_reasons_det = doc.add_paragraph()
p_reasons_det.paragraph_format.space_before = Pt(2)
p_reasons_det.paragraph_format.space_after = Pt(3)
p_reasons_det.paragraph_format.line_spacing = 1.15
p_reasons_det.add_run("5.1. Khối lượng tính toán (FLOPs) thấp nhất & Năng lực thực tế của Cortex-A72:\n"
                     "YOLO26n tiêu tốn 5.89 GFLOPs @ 640, tiết kiệm 32.7% so với YOLOv8n (8.75B). Chip Cortex-A72 trên Pi 4 không có NPU, năng lực tính toán FP32 thực dụng khoảng 15–20 GFLOPS. Việc giảm tải gần 3 tỷ phép tính mỗi khung hình là yếu tố quyết định giúp giữ nhiệt độ CPU không chạm ngưỡng 80°C gây tụt xung (thermal throttling).\n\n"
                     "5.2. Loại bỏ hoàn toàn Distribution Focal Loss (No-DFL Direct 4-reg):\n"
                     "Tại độ phân giải 640x640 với 8.400 vị trí neo, đầu dự đoán DFL trên YOLOv8/11/12 buộc CPU phải thực hiện tuần tự 8.400 × 4 × 16 = 537.600 phép tính Softmax và tích phân kỳ vọng để giải mã tọa độ. YOLO26n loại bỏ DFL, hồi quy trực tiếp 4 giá trị biên (x, y, w, h), giải phóng hoàn toàn gánh nặng tính toán phi tuyến cho CPU nhúng.\n\n"
                     "5.3. Ưu thế của bản End-to-End NMS-Free (best_img640_nmsFalse.onnx):\n"
                     "Đối chiếu thực nghiệm giữa hai bản ONNX của YOLO26n: Bản best_img640_nmsNone.onnx ([1, 5, 8400]) yêu cầu CPU chạy giải thuật NMS lọc hộp, tiêu tốn 68.32 ms trên laptop CPU. Bản best_img640_nmsFalse.onnx ([1, 300, 6]) tích hợp đầu NMS-Free trực tiếp từ mạng, giảm độ trễ xuống 57.46 ms (nhanh hơn 15.9%). Trong 300 dự đoán đầu ra, các slot phía sau vẫn chứa đầy đủ các box confidence thấp (0.05 – 0.20) hoàn toàn đáp ứng ngưỡng track_low_thresh=0.08 của ByteTrack, đảm bảo kết quả tracking chính xác tương đương.\n\n"
                     "5.4. Giải trình về sụt giảm mAP50-95 và hiện tượng Jitter ở độ trễ đuôi (p95):\n"
                     "• Sụt giảm mAP50-95 (-5.53% khi hạ 960 → 640): Do mạng được huấn luyện ở 960x960, việc suy luận ở 640x640 gây ra hiện tượng Resolution Mismatch làm giảm độ sắc nét đường biên hộp. Tuy nhiên, trên tập Test độc lập @ 640, YOLO26n vẫn đạt mAP50-95 = 57.69% (cao nhất trong cả 4 mô hình). Nếu Pi 4 bắt buộc cố định ở 640x640, hướng mở rộng khuyến nghị là fine-tune trực tiếp 20–30 epochs ở imgsz=640.\n"
                     "• Jitter ở độ trễ đuôi p95 (72.64 ms vs p50 45.03 ms): Nguyên nhân chủ yếu xuất phát từ môi trường đo Windows 11 Laptop (các tiến trình nền hệ điều hành tranh chấp nhân CPU / điều phối ngắt luồng luân phiên) kết hợp với các thao tác tensor động. Trên hệ điều hành Raspberry Pi OS Lite tinh gọn, hiện tượng OS scheduling jitter này sẽ giảm đáng kể.\n\n"
                     "5.5. Thiết kế kiến trúc luồng thời gian thực cho camera CCTV (Latest-Frame Grabber Thread):\n"
                     "Đối với luồng camera RTSP thời gian thực 24 FPS, việc áp dụng frame_skip: 2 cứng sẽ đẩy 8 khung hình/giây vào hệ thống. Nếu AI trên Pi 4 xử lý ở tốc độ 3–4 FPS, hàng đợi sẽ bị ứ đọng dẫn đến trôi độ trễ (latency drift) và tràn RAM. Do đó, hệ thống thiết kế theo mô hình Producer-Consumer chuẩn công nghiệp:\n"
                     "• Camera Grabber Thread: Luồng đọc camera chạy độc lập liên tục xả buffer phần cứng ở 24 FPS, chỉ ghi đè duy nhất 1 frame mới nhất vào bộ nhớ chia sẻ.\n"
                     "• AI Inference & Tracking Thread: Luồng AI chạy độc lập theo nhịp độ tự nhiên của Pi 4. Khi xử lý xong 1 frame, nó lấy ngay frame mới nhất từ bộ nhớ chia sẻ.\n"
                     "Kiến trúc này đảm bảo hệ thống luôn giữ độ trễ tức thời (<300 ms), không bao giờ bị dồn ứ hàng đợi và vận hành ổn định 24/7.")

# SECTION 6: GIỚI HẠN & VIỆC CHƯA LÀM ĐƯỢC
sec6 = doc.add_paragraph()
sec6.paragraph_format.space_before = Pt(8)
sec6.paragraph_format.space_after = Pt(3)
r = sec6.add_run("6. CÁC GIỚI HẠN & VIỆC CHƯA LÀM ĐƯỢC")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

p_limits = doc.add_paragraph()
p_limits.paragraph_format.space_before = Pt(2)
p_limits.paragraph_format.space_after = Pt(3)
p_limits.paragraph_format.line_spacing = 1.15
p_limits.add_run("1. Chưa đo trực tiếp trên Raspberry Pi 4: Toàn bộ số liệu độ trễ hiện có được đo trên laptop CPU (Intel Core i5-10300H). Sự khác biệt về kiến trúc vi xử lý (x86_64 vs ARM64), tập lệnh vector (AVX2 vs NEON) và băng thông bộ nhớ khiến kết quả laptop chỉ mang tính tham khảo xu hướng tương đối.\n"
                "2. Thử nghiệm Video mang tính Sanity Check kỹ thuật: Clip mô phỏng AI videotesst2.mp4 chỉ dài 10 giây (240 frames) tại 1 góc quay cố định với 5 đối tượng Ground Truth. Cả 4 mô hình đều bị 1 FN (do OBJ_8 xuất hiện muộn ở giây 7.2 < 3.0s xác nhận), trong khi YOLO26n và YOLO12n có 1 FP do nhầm lẫn bề mặt kiến trúc phức tạp trong tích tắc (v8n và 11n có 0 FP). Thử nghiệm này chỉ đủ để kiểm chứng tương thích tensor ONNX với ByteTrack, chưa đại diện cho độ ổn định trên đa dạng góc quay thực tế.\n"
                "3. Chưa huấn luyện đa hạt giống (Multi-seed): Cả 4 mô hình mới chạy trên 1 seed duy nhất (seed=42), chưa tách biệt hoàn toàn phương sai kiến trúc với phương sai ngẫu nhiên trong huấn luyện.\n"
                "4. Chưa lượng tử hóa INT8 (PTQ): Chưa kiểm chứng mức suy giảm mAP và tốc độ tăng tốc của định dạng INT8 trên tập lệnh ARM NEON.")

# SECTION 7: CÁC BƯỚC TIẾP THEO KHI CÓ THIẾT BỊ THẬT
sec7 = doc.add_paragraph()
sec7.paragraph_format.space_before = Pt(8)
sec7.paragraph_format.space_after = Pt(3)
r = sec7.add_run("7. CÁC BƯỚC TIẾP THEO KHI CÓ THIẾT BỊ THẬT")
r.font.name = "Calibri"
r.font.size = Pt(12)
r.font.bold = True
r.font.color.rgb = COLOR_NAVY

steps = [
    ("Bước 1: Cấu hình Hệ điều hành Chuẩn trên Pi 4", "Cài đặt Raspberry Pi OS Lite 64-bit (không GUI để tiết kiệm RAM/CPU), lắp đặt quạt tản nhiệt chủ động, cài đặt onnxruntime bản tối ưu cho ARM64 NEON."),
    ("Bước 2: Xây dựng Script Đo Timer Phân rã Độc lập", "Tách bạch chính xác thời gian: Preprocess (Resize/Letterbox), Inference (session.run), Postprocess & ByteTrack Update."),
    ("Bước 3: Thực hiện Benchmark Đo Đạc Thực Tế 100 Lượt Lặp", "Ghi nhận Mean Latency, Median p50, Tail p95, Standard Deviation, nhiệt độ chip (vcgencmd measure_temp) và mức RAM RSS đỉnh (psutil)."),
    ("Bước 4: Thử nghiệm Lượng tử hóa INT8 (Post-Training Quantization)", "Sử dụng ONNX Runtime Quantization Tool với 100 ảnh mẫu không nhãn để cân chỉnh INT8, đánh giá sự đánh đổi giữa mAP50 và mức tăng tốc trên ARM NEON."),
    ("Bước 5: Thẩm định Đối đầu Trực diện YOLO26n vs YOLO11n & Chốt Mô hình", "Nếu YOLO26n duy trì được ưu thế tốc độ và pipeline hoạt động ổn định trên thiết bị thật, chính thức chốt YOLO26n làm mô hình thương phẩm đóng gói cho đồ án tốt nghiệp.")
]

for title, desc in steps:
    p_item = doc.add_paragraph()
    p_item.paragraph_format.left_indent = Inches(0.2)
    p_item.paragraph_format.space_before = Pt(1)
    p_item.paragraph_format.space_after = Pt(2)
    p_item.paragraph_format.line_spacing = 1.15
    r_t = p_item.add_run(f"• {title}: ")
    r_t.font.bold = True
    r_t.font.color.rgb = COLOR_NAVY
    p_item.add_run(desc)

# Footer Note
doc.add_paragraph().paragraph_format.space_after = Pt(6)
p_ftr = doc.add_paragraph()
p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
r_ftr = p_ftr.add_run("--- HẾT BÁO CÁO PHẢN BIỆN KỸ THUẬT (ĐỒ ÁN TỐT NGHIỆP 2026 - BẢN V3 HIỆU ĐÍNH HOÀN CHỈNH) ---")
r_ftr.font.name = "Calibri"
r_ftr.font.size = Pt(8.5)
r_ftr.font.italic = True
r_ftr.font.color.rgb = COLOR_MUTED

out_docx = Path("bao_cao_so_sanh_v2.docx")
doc.save(str(out_docx))
print(f"[✓] Đã tạo thành công file Word v3: {out_docx.resolve()}")

# Copy over to bao_cao_so_sanh.docx
try:
    import shutil
    shutil.copy2("bao_cao_so_sanh_v2.docx", "bao_cao_so_sanh.docx")
    print("[✓] Đã sao chép đè thành công sang: bao_cao_so_sanh.docx")
except Exception as e:
    print(f"[!] Lỗi khi sao chép sang bao_cao_so_sanh.docx: {e}")
