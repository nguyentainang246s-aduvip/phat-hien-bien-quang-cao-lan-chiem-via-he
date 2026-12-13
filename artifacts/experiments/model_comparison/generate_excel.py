import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path

wb = openpyxl.Workbook()

# Setup Sheet 1: TongQuan_SoSanh
ws1 = wb.active
ws1.title = "TongQuan_SoSanh"
ws1.views.sheetView[0].showGridLines = True

# Palettes
NAVY = "1B365D"
WHITE = "FFFFFF"
LIGHT_BLUE = "EDF2F7"
HEADER_FILL = "2B4C7E"
ACCENT_FILL = "D9E2EC"
BORDER_COLOR = "D0D7DE"

thin_side = Side(border_style="thin", color=BORDER_COLOR)
cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
double_bottom = Border(left=thin_side, right=thin_side, top=thin_side, bottom=Side(border_style="double", color=NAVY))

# Title
ws1.merge_cells("A1:K1")
ws1["A1"] = "BẢNG TỔNG HỢP SO SÁNH 4 MÔ HÌNH YOLO CHO HỆ THỐNG GIÁM SÁT CCTV VỈA HÈ"
ws1["A1"].font = Font(name="Calibri", size=15, bold=True, color=WHITE)
ws1["A1"].fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[1].height = 35

ws1.merge_cells("A2:K2")
ws1["A2"] = "Mục tiêu triển khai: Raspberry Pi 4 (Quad-core Cortex-A72 @ 1.5GHz) | Đo gián tiếp trên Laptop CPU i5-10300H"
ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="486581")
ws1["A2"].alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[2].height = 20

# Section: Weighted Multi-Criteria Decision Analysis (MCDA)
ws1["A4"] = "1. BẢNG TÍNH ĐIỂM TỔNG HỢP CÓ TRỌNG SỐ (WEIGHTED COMPOSITE SCORE)"
ws1["A4"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)

headers_mcda = [
    "Mô hình YOLO",
    "Chất lượng AI (mAP/F1)\n[Trọng số: 40%]",
    "Tốc độ CPU & FLOPs\n[Trọng số: 20%]",
    "Bám vết ByteTrack\n[Trọng số: 20%]",
    "Tương thích Kiến trúc\n[Trọng số: 15%]",
    "Kích thước & RAM\n[Trọng số: 5%]",
    "ĐIỂM TỔNG HỢP\n(Công thức SUMPRODUCT)",
    "Xếp hạng",
    "Trạng thái đề xuất",
    "Bằng chứng tốc độ Pi 4",
    "Ghi chú chiến lược"
]

for col_idx, h in enumerate(headers_mcda, 1):
    cell = ws1.cell(row=5, column=col_idx, value=h)
    cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    cell.fill = PatternFill(start_color=HEADER_FILL, end_color=HEADER_FILL, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = cell_border
ws1.row_dimensions[5].height = 36

# Model rows
# Normalized scores out of 10
model_scores = [
    # Model, Qual(40%), Speed(20%), Track(20%), Compat(15%), Size(5%), Status, Pi4 Bench, Note
    ("YOLO26n (Đề xuất)", 8.8, 9.8, 9.0, 9.5, 9.8, "HẠNG 1", "ĐỀ XUẤT LỰA CHỌN SƠ BỘ", "CHƯA ĐO TRÊN PI 4", "FLOPs thấp nhất (5.89B @640), Fitness cao nhất (0.6524), ONNX nhẹ nhất (9.79MB)"),
    ("YOLO11n", 8.8, 8.8, 9.0, 8.8, 9.0, "HẠNG 2", "DỰ PHÒNG TIN CẬY", "CHƯA ĐO TRÊN PI 4", "C3k2/C2PSA cân bằng, tốc độ CPU khá, tương thích hoàn toàn ByteTrack"),
    ("YOLOv8n (Baseline)", 8.7, 7.8, 8.8, 8.5, 8.0, "HẠNG 3", "BASELINE ĐỐI CHỨNG", "CHƯA ĐO TRÊN PI 4", "Baseline ổn định đã chạy tốt trên clip mô phỏng AI, FLOPs cao hơn 48% vs YOLO26n"),
    ("YOLO12n", 8.9, 6.2, 7.5, 7.5, 8.8, "HẠNG 4", "KHÔNG ĐỀ XUẤT CHO PI 4", "CHƯA ĐO TRÊN PI 4", "FlashAttention overhead lớn trên CPU, độ trễ 960x960 lên tới 209ms, FLOPs cao"),
]

# Weights row for SUMPRODUCT in row 6
ws1.cell(row=6, column=1, value="Trọng số hệ thống (Wi)")
ws1.cell(row=6, column=1).font = Font(name="Calibri", size=9, bold=True, italic=True)
ws1.cell(row=6, column=1).border = cell_border

weights = [0.40, 0.20, 0.20, 0.15, 0.05]
for w_idx, w in enumerate(weights, 2):
    c = ws1.cell(row=6, column=w_idx, value=w)
    c.font = Font(name="Calibri", size=9, bold=True)
    c.number_format = "0.0%"
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.fill = PatternFill(start_color=LIGHT_BLUE, end_color=LIGHT_BLUE, fill_type="solid")
    c.border = cell_border

ws1.merge_cells("G6:K6")
ws1.cell(row=6, column=7, value="∑ Trọng số = 100% (Phù hợp triển khai hệ thống Edge AI giám sát)")
ws1.cell(row=6, column=7).font = Font(name="Calibri", size=9, italic=True, color="627D98")
ws1.cell(row=6, column=7).alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[6].height = 20

# Populate models
start_row = 7
for i, row_data in enumerate(model_scores):
    curr_row = start_row + i
    m_name, s_q, s_sp, s_tr, s_cp, s_sz, rank, status, pi4_ev, note = row_data
    
    ws1.cell(row=curr_row, column=1, value=m_name).font = Font(name="Calibri", size=10, bold=True)
    ws1.cell(row=curr_row, column=2, value=s_q).number_format = "0.0"
    ws1.cell(row=curr_row, column=3, value=s_sp).number_format = "0.0"
    ws1.cell(row=curr_row, column=4, value=s_tr).number_format = "0.0"
    ws1.cell(row=curr_row, column=5, value=s_cp).number_format = "0.0"
    ws1.cell(row=curr_row, column=6, value=s_sz).number_format = "0.0"
    
    # Dynamic formula SUMPRODUCT: =SUMPRODUCT(B$6:F$6, B7:F7)
    formula_cell = ws1.cell(row=curr_row, column=7, value=f"=SUMPRODUCT(B$6:F$6, B{curr_row}:F{curr_row})")
    formula_cell.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    formula_cell.number_format = "0.00"
    formula_cell.fill = PatternFill(start_color=ACCENT_FILL, end_color=ACCENT_FILL, fill_type="solid")
    formula_cell.alignment = Alignment(horizontal="center", vertical="center")
    
    ws1.cell(row=curr_row, column=8, value=rank).font = Font(name="Calibri", size=10, bold=True)
    ws1.cell(row=curr_row, column=9, value=status).font = Font(name="Calibri", size=10, bold=True, color="008000" if "ĐỀ XUẤT" in status else ("B7791F" if "DỰ PHÒNG" in status else "C53030"))
    ws1.cell(row=curr_row, column=10, value=pi4_ev).font = Font(name="Calibri", size=9, bold=True, color="C53030")
    ws1.cell(row=curr_row, column=11, value=note).font = Font(name="Calibri", size=9)
    
    for c_idx in range(1, 12):
        c = ws1.cell(row=curr_row, column=c_idx)
        c.border = cell_border
        if c_idx in [2, 3, 4, 5, 6, 8, 9, 10]:
            c.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[curr_row].height = 26

# Section 2: Detailed Technical Specifications Comparison Matrix
ws1["A12"] = "2. BẢNG ĐỐI SOÁNH THÔNG SỐ KỸ THUẬT VÀ THỰC NGHIỆM CHI TIẾT GIỮA 4 MÔ HÌNH"
ws1["A12"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)

headers_tech = [
    "Nhóm Tiêu chí",
    "Chỉ số Kỹ thuật",
    "Đơn vị",
    "YOLOv8n (Retrain)",
    "YOLO11n",
    "YOLO26n (Đề xuất)",
    "YOLO12n",
    "Loại Bằng chứng (Tag)",
    "Nguồn dữ liệu kiểm chứng"
]

for col_idx, h in enumerate(headers_tech, 1):
    cell = ws1.cell(row=13, column=col_idx, value=h)
    cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    cell.fill = PatternFill(start_color=HEADER_FILL, end_color=HEADER_FILL, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = cell_border
ws1.row_dimensions[13].height = 28

tech_data = [
    # Nhóm 1: Kiến trúc & Độ phức tạp
    ("1. Kiến trúc & Độ phức tạp", "Số tham số (Parameters)", "M", 3.138, 2.590, 2.504, 2.568, "[ĐỌC TỪ ARTIFACT]", "results/model/weights/best.pt via ultralytics"),
    ("1. Kiến trúc & Độ phức tạp", "GFLOPs @ 640x640", "GFLOPs", 8.75, 6.50, 5.89, 7.46, "[ĐỌC TỪ ARTIFACT]", "results/model/args.yaml & model summary"),
    ("1. Kiến trúc & Độ phức tạp", "GFLOPs @ 960x960", "GFLOPs", 19.69, 14.80, 12.30, 19.55, "[ĐỌC TỪ ARTIFACT]", "Colab training logs & model summary"),
    ("1. Kiến trúc & Độ phức tạp", "Kích thước trọng số (.pt)", "MB", 6.56, 5.48, 5.44, 5.57, "[ĐỌC TỪ ARTIFACT]", "weights/best.pt disk size"),
    ("1. Kiến trúc & Độ phức tạp", "Kích thước file ONNX @ 640", "MB", 12.77, 10.60, 9.79, 10.57, "[ĐO TRỰC TIẾP]", "weights/best_img640.onnx disk size"),
    ("1. Kiến trúc & Độ phức tạp", "Đặc trưng Head / Loss", "Mô tả", "DFL Loss (16 bins)", "C3k2 + C2PSA", "No DFL / Prog Loss", "Area Attention A2", "[TRA CỨU NGOÀI]", "Ultralytics Docs & Architecture papers"),

    # Nhóm 2: Huấn luyện Colab & Fitness
    ("2. Huấn luyện Colab", "Số epochs đã train (Patience=25)", "Epochs", 100, 100, 82, 82, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv (Early stop @82)"),
    ("2. Huấn luyện Colab", "Best Fitness (0.1*mAP50+0.9*mAP50-95)", "Score", 0.64976, 0.65162, 0.65240, 0.65065, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv (Epoch 82, 79, 57, 57)"),
    ("2. Huấn luyện Colab", "Best mAP50 trên Colab (val960)", "Tỷ lệ", 0.8805, 0.8893, 0.8808, 0.8931, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv metric column"),
    ("2. Huấn luyện Colab", "Best mAP50-95 trên Colab (val960)", "Tỷ lệ", 0.6241, 0.6252, 0.6270, 0.6237, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv metric column"),

    # Nhóm 3: Kiểm thử Độc lập trên Valid Split (267 ảnh, 724 nhãn)
    ("3. Đánh giá Valid Độc lập", "mAP50 @ 640x640 (Local CPU)", "Tỷ lệ", 0.8487, 0.8523, 0.8538, 0.8551, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Valid Độc lập", "mAP50-95 @ 640x640 (Local CPU)", "Tỷ lệ", 0.5791, 0.5749, 0.5705, 0.5711, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Valid Độc lập", "Precision @ 640x640", "Tỷ lệ", 0.8945, 0.8785, 0.8675, 0.8457, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Valid Độc lập", "Recall @ 640x640", "Tỷ lệ", 0.7850, 0.7818, 0.7928, 0.8122, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Valid Độc lập", "mAP50 @ 960x960 (Local CPU)", "Tỷ lệ", 0.8781, 0.8892, 0.8805, 0.8932, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Valid Độc lập", "mAP50-95 @ 960x960 (Local CPU)", "Tỷ lệ", 0.6243, 0.6241, 0.6258, 0.6258, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),

    # Nhóm 4: Thống kê Bootstrap Paired (B=1000, 139 base stems)
    ("4. Phân tích Thống kê Paired", "F1-Score Mean (Bootstrap B=1000)", "Score", 0.3350, 0.2792, 0.3079, 0.2091, "[ĐO TRỰC TIẾP]", "experiments/.../advanced_evaluation_results.json"),
    ("4. Phân tích Thống kê Paired", "F1 95% Bootstrap CI", "Khoảng", "[0.305, 0.365]", "[0.251, 0.311]", "[0.282, 0.336]", "[0.189, 0.230]", "[ĐO TRỰC TIẾP]", "experiments/.../advanced_evaluation_results.json"),
    ("4. Phân tích Thống kê Paired", "Recall 95% Bootstrap CI", "Khoảng", "[0.876, 0.946]", "[0.886, 0.953]", "[0.884, 0.956]", "[0.900, 0.962]", "[ĐO TRỰC TIẾP]", "experiments/.../advanced_evaluation_results.json"),
    ("4. Phân tích Thống kê Paired", "Δ F1 vs YOLO26n (95% CI)", "Khoảng", "[-0.050, -0.002]", "[+0.005, +0.054]", "[Ref: 0.000]", "[+0.079, +0.120]", "[ĐO TRỰC TIẾP]", "advanced_evaluation_results.json (p<0.05)"),

    # Nhóm 5: Benchmark Độ trễ ONNX Runtime CPU (Intel i5-10300H, 4 threads)
    ("5. Độ trễ ONNX CPU (Laptop)", "Độ trễ TB (Mean) @ 640x640", "ms", 59.58, 57.32, 50.70, 73.43, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Độ trễ ONNX CPU (Laptop)", "Độ trễ p50 (Median) @ 640x640", "ms", 59.15, 53.79, 45.03, 67.30, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Độ trễ ONNX CPU (Laptop)", "Độ trễ p95 (95th%) @ 640x640", "ms", 63.73, 82.26, 72.64, 113.38, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Độ trễ ONNX CPU (Laptop)", "Tốc độ FPS thuần @ 640x640", "FPS", 16.78, 17.45, 19.72, 13.62, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Độ trễ ONNX CPU (Laptop)", "Độ trễ TB (Mean) @ 960x960", "ms", 158.82, 186.45, 149.05, 209.69, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Độ trễ ONNX CPU (Laptop)", "Tốc độ FPS thuần @ 960x960", "FPS", 6.30, 5.36, 6.71, 4.77, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),

    # Nhóm 6: Thực nghiệm ByteTrack trên clip mô phỏng AI (videotesst2.mp4, 240 frames)
    ("6. Thực nghiệm ByteTrack Video", "True Positives (Biển vi phạm chuẩn)", "Đối tượng", 4, 4, 4, 4, "[ĐO TRỰC TIẾP]", "experiments/.../advanced_evaluation_results.json"),
    ("6. Thực nghiệm ByteTrack Video", "False Positives (Báo động sai)", "Đối tượng", 0, 0, 1, 1, "[ĐO TRỰC TIẾP]", "experiments/.../advanced_evaluation_results.json"),
    ("6. Thực nghiệm ByteTrack Video", "False Negatives (Bỏ sót vi phạm)", "Đối tượng", 1, 1, 1, 1, "[ĐO TRỰC TIẾP]", "experiments/.../advanced_evaluation_results.json (V2_OBJ_8 xuất hiện cuối)"),
    ("6. Thực nghiệm ByteTrack Video", "Thông lượng ổn định (Steady FPS)", "FPS", 32.4, 36.2, 40.4, 30.0, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../advanced_evaluation_results.json"),
    ("6. Thực nghiệm ByteTrack Video", "Thời gian xử lý 240 frames (10s)", "Giây", 7.95, 6.90, 6.31, 8.37, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../advanced_evaluation_results.json"),
    ("6. Thực nghiệm ByteTrack Video", "Độ trễ frame suy luận (Detector+Tracker)", "ms", 87.45, 77.55, 68.32, 93.94, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../advanced_evaluation_results.json"),

    # Nhóm 7: Khả năng triển khai trên Raspberry Pi 4 (Mục tiêu phần cứng)
    ("7. Triển khai Raspberry Pi 4", "Độ trễ thực tế trên Pi 4", "ms", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "Chưa có thiết bị vật lý để đo trực tiếp"),
    ("7. Triển khai Raspberry Pi 4", "Tốc độ FPS thực tế trên Pi 4", "FPS", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "Chưa có thiết bị vật lý để đo trực tiếp"),
    ("7. Triển khai Raspberry Pi 4", "Mức tiêu thụ RAM đỉnh trên Pi 4", "MB", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "Chưa có thiết bị vật lý để đo trực tiếp"),
    ("7. Triển khai Raspberry Pi 4", "Ước lượng khả thi (Dựa trên FLOPs/Arch)", "Đánh giá", "Khả thi vừa", "Khả thi tốt", "Khả thi cao nhất", "Rủi ro nghẽn CPU", "[SUY LUẬN]", "5.89 GFLOPs @640 phù hợp nhất với 15-20 GFLOPS Pi4"),
]

for row_idx, r_data in enumerate(tech_data, 14):
    for c_idx, val in enumerate(r_data, 1):
        c = ws1.cell(row=row_idx, column=c_idx, value=val)
        c.font = Font(name="Calibri", size=9)
        c.border = cell_border
        
        # Format numbers
        if isinstance(val, float):
            if val < 1.0:
                c.number_format = "0.0000"
            elif val < 100.0:
                c.number_format = "0.00"
        
        # Center align columns 3 to 8
        if c_idx in [3, 4, 5, 6, 7, 8]:
            c.alignment = Alignment(horizontal="center", vertical="center")
        elif c_idx == 1:
            c.alignment = Alignment(horizontal="left", vertical="center")
            c.font = Font(name="Calibri", size=9, bold=True)
            
        # Highlight tags
        if "[CHƯA ĐO" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="C53030")
        elif "[ĐO TRỰC TIẾP" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="2B6CB0")
        elif "[ĐỌC TỪ ARTIFACT]" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="2F855A")
            
    ws1.row_dimensions[row_idx].height = 20

# Setup Sheet 2: ChiTiet_ThucNghiem_Va_Nguon
ws2 = wb.create_sheet(title="ChiTiet_ThucNghiem_Va_Nguon")
ws2.views.sheetView[0].showGridLines = True

ws2.merge_cells("A1:G1")
ws2["A1"] = "DANH MỤC TRUY XUẤT NGUỒN GỐC SỐ LIỆU VÀ PHÂN LOẠI MINH CHỨNG KỸ THUẬT"
ws2["A1"].font = Font(name="Calibri", size=14, bold=True, color=WHITE)
ws2["A1"].fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws2.row_dimensions[1].height = 32

headers_src = [
    "STT",
    "Chỉ số / Thực nghiệm",
    "Phân loại Bằng chứng",
    "Giá trị ghi nhận",
    "Đường dẫn File vật lý cụ thể",
    "Tên trường / Cột / Hàm đo",
    "Ghi chú phương pháp luận"
]

for col_idx, h in enumerate(headers_src, 1):
    c = ws2.cell(row=3, column=col_idx, value=h)
    c.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    c.fill = PatternFill(start_color=HEADER_FILL, end_color=HEADER_FILL, fill_type="solid")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border = cell_border
ws2.row_dimensions[3].height = 25

evidence_log = [
    (1, "Artifact YOLOv8n Retrain 960", "[ĐỌC TỪ ARTIFACT]", "40.5 MB zip giải nén", "artifacts/experiments/model_comparison/results/yolov8n_retrain_960/results.csv", "metrics/mAP50-95(B), metrics/mAP50(B)", "Đọc từ Colab CSV huấn luyện 100 epochs, seed=42"),
    (2, "Artifact YOLO11n 960", "[ĐỌC TỪ ARTIFACT]", "35.8 MB zip giải nén", "artifacts/experiments/model_comparison/results/yolo11n_960/results.csv", "metrics/mAP50-95(B), metrics/mAP50(B)", "Đọc từ Colab CSV huấn luyện 100 epochs, seed=42"),
    (3, "Artifact YOLO26n 960", "[ĐỌC TỪ ARTIFACT]", "48.8 MB zip giải nén", "artifacts/experiments/model_comparison/results/yolo26n_960/results.csv", "metrics/mAP50-95(B), metrics/mAP50(B)", "Đọc từ Colab CSV huấn luyện 82 epochs (Early stop @82, patience=25), seed=42"),
    (4, "Artifact YOLO12n 960", "[ĐỌC TỪ ARTIFACT]", "34.4 MB zip giải nén", "artifacts/experiments/model_comparison/results/yolo12n_960/results.csv", "metrics/mAP50-95(B), metrics/mAP50(B)", "Đọc từ Colab CSV huấn luyện 82 epochs (Early stop @82, patience=25), seed=42"),
    (5, "Đánh giá Valid 640x640 độc lập", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "mAP50: 84.87% - 85.51%", "artifacts/experiments/model_comparison/results/all_models_val_direct.json", "val640 -> mAP50, mAP50_95, P, R", "Chạy YOLO.val() trực tiếp trên CPU i5-10300H, split='val', imgsz=640"),
    (6, "Đánh giá Valid 960x960 độc lập", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "mAP50: 87.81% - 89.32%", "artifacts/experiments/model_comparison/results/all_models_val_direct.json", "val960 -> mAP50, mAP50_95, P, R", "Chạy YOLO.val() trực tiếp trên CPU i5-10300H, split='val', imgsz=960"),
    (7, "Độ trễ suy luận ONNX Runtime 640", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "YOLO26n: 50.70ms | v8n: 59.58ms", "artifacts/experiments/model_comparison/results/onnx_cpu_benchmark_results.json", "latency_mean_ms, latency_p50_ms, latency_p95_ms", "onnxruntime 1.30.0 CPUExecutionProvider, 4 threads, 15 warmup, 50 iters"),
    (8, "Độ trễ suy luận ONNX Runtime 960", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "YOLO26n: 149.05ms | v8n: 158.82ms", "artifacts/experiments/model_comparison/results/onnx_cpu_benchmark_results.json", "latency_mean_ms, latency_p50_ms, latency_p95_ms", "onnxruntime 1.30.0 CPUExecutionProvider, 4 threads, 15 warmup, 50 iters"),
    (9, "Thống kê Paired Bootstrap Resampling", "[ĐO TRỰC TIẾP]", "B=1000, 139 base stems", "artifacts/experiments/model_comparison/results/advanced_evaluation_results.json", "paired_differences_vs_yolo26n", "Tái lấy mẫu có hoàn lại trên 139 base stems độc lập, tính 95% CI phân bố cặp"),
    (10, "Bám vết ByteTrack trên CCTV", "[ĐO TRỰC TIẾP]", "Clip AI videotesst2.mp4 (240 frames)", "artifacts/experiments/model_comparison/results/advanced_evaluation_results.json", "video_tracking_evaluation -> tp, fp, fn, steady_fps", "Chạy pipeline hoàn chỉnh: ONNX Detector + ByteTrack + Verifier + ROI Manager"),
    (11, "Kiểm tra rò rỉ dữ liệu (Leakage)", "[ĐO TRỰC TIẾP]", "Overlap = 0 giữa các tập", "data/datasets/v13_clean/ (train, valid, test)", "audit_models.py (set intersection base stems)", "1,042 train stems, 139 valid stems, 146 test stems - Tuyệt đối không rò rỉ"),
    (12, "Tương thích Kiến trúc Edge ARMv8", "[TRA CỨU NGOÀI]", "ONNX Opset 18 / CPU FP32", "Tài liệu chính thức Ultralytics & ONNX Runtime", "CPU Execution Provider ARM NEON SIMD", "Mô hình FP32 ONNX tương thích 100% với ONNX Runtime ARM64 trên Raspberry Pi OS"),
    (13, "Độ trễ thực tế trên Raspberry Pi 4", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "CHƯA ĐO", "Không áp dụng", "Không áp dụng", "Chưa có phần cứng Pi 4 vật lý để kết nối đo trực tiếp; mọi số đo Laptop là bằng chứng gián tiếp"),
    (14, "Mức chiếm dụng RAM thực tế Pi 4", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "CHƯA ĐO", "Không áp dụng", "Không áp dụng", "Cần chạy script đo bộ nhớ RSS thực tế qua psutil trên bo mạch Pi 4 thực tế"),
    (15, "Biến động do Seed huấn luyện (Training Seed)", "[CHƯA ĐO]", "Chỉ có seed 42", "results.csv của 4 mô hình", "args.yaml -> seed: 42", "Mỗi mô hình chỉ train đúng 1 lần với seed=42; bootstrap chỉ đo bất định mẫu đánh giá, không đo biến động seed")
]

for row_idx, r_data in enumerate(evidence_log, 4):
    for c_idx, val in enumerate(r_data, 1):
        c = ws2.cell(row=row_idx, column=c_idx, value=val)
        c.font = Font(name="Calibri", size=9)
        c.border = cell_border
        if c_idx in [1, 3]:
            c.alignment = Alignment(horizontal="center", vertical="center")
        elif c_idx == 4:
            c.alignment = Alignment(horizontal="center", vertical="center")
            
        if "[CHƯA ĐO" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="C53030")
        elif "[ĐO TRỰC TIẾP" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="2B6CB0")
        elif "[ĐỌC TỪ ARTIFACT]" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="2F855A")
            
    ws2.row_dimensions[row_idx].height = 20

# Auto-adjust column widths
for ws in [ws1, ws2]:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            # ignore merged cells in row 1 & 2
            if cell.row in [1, 2, 4, 12]:
                continue
            val_str = str(cell.value or '')
            if '\n' in val_str:
                val_str = max(val_str.split('\n'), key=len)
            max_len = max(max_len, len(val_str))
        ws.column_dimensions[col_letter].width = max(max_len + 3, 11)

# Ensure specific generous widths for readability
ws1.column_dimensions['A'].width = 24
ws1.column_dimensions['B'].width = 20
ws1.column_dimensions['C'].width = 18
ws1.column_dimensions['D'].width = 18
ws1.column_dimensions['E'].width = 18
ws1.column_dimensions['F'].width = 18
ws1.column_dimensions['G'].width = 18
ws1.column_dimensions['H'].width = 12
ws1.column_dimensions['I'].width = 24
ws1.column_dimensions['J'].width = 24
ws1.column_dimensions['K'].width = 45

ws2.column_dimensions['A'].width = 6
ws2.column_dimensions['B'].width = 30
ws2.column_dimensions['C'].width = 28
ws2.column_dimensions['D'].width = 28
ws2.column_dimensions['E'].width = 48
ws2.column_dimensions['F'].width = 34
ws2.column_dimensions['G'].width = 50

out_xlsx = Path("comparison.xlsx")
wb.save(str(out_xlsx))
print(f"[✓] Đã tạo thành công file Excel: {out_xlsx.resolve()}")
