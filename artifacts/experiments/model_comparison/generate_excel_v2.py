import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path

wb = openpyxl.Workbook()

# Sheet 1: TongQuan_SoSanh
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
LIGHT_GREEN = "E6FFFA"
LIGHT_YELLOW = "FEFCBF"

thin_side = Side(border_style="thin", color=BORDER_COLOR)
cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

# Title
ws1.merge_cells("A1:K1")
ws1["A1"] = "BẢNG ĐỐI SOÁNH KỸ THUẬT CÁC MÔ HÌNH YOLO CHO HỆ THỐNG CCTV VỈA HÈ"
ws1["A1"].font = Font(name="Calibri", size=15, bold=True, color=WHITE)
ws1["A1"].fill = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[1].height = 35

ws1.merge_cells("A2:K2")
ws1["A2"] = "Dữ liệu đánh giá: Tập thẩm định (Validation split data/datasets/v13_clean/valid - 267 ảnh, 724 nhãn) | Benchmark trên Laptop CPU i5-10300H (Tham khảo gián tiếp cho Pi 4)"
ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="486581")
ws1["A2"].alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[2].height = 20

# Section 1: Thang điểm Chuẩn hóa Khách quan (Objective Normalization Rubric)
ws1["A4"] = "1. BẢNG TÍNH ĐIỂM TỔNG HỢP CÓ TRỌNG SỐ & PHÂN TÍCH ĐỘ NHẠY (MCDA)"
ws1["A4"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)

headers_mcda = [
    "Mô hình YOLO",
    "Chất lượng AI (mAP50-95)\n[Trọng số: 40%]",
    "Khối lượng Tính toán (GFLOPs)\n[Trọng số: 20%]",
    "Độ trễ Tracking Laptop (ms)\n[Trọng số: 20%]",
    "Kiến trúc Edge (No-DFL)\n[Trọng số: 15%]",
    "Kích thước File ONNX (MB)\n[Trọng số: 5%]",
    "ĐIỂM TỔNG HỢP\n(=SUMPRODUCT)",
    "XẾP HẠNG\n(=RANK động)",
    "Trạng thái Đề xuất",
    "Trạng thái Đo trên Pi 4",
    "Ghi chú Phương pháp luận"
]

for col_idx, h in enumerate(headers_mcda, 1):
    cell = ws1.cell(row=5, column=col_idx, value=h)
    cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    cell.fill = PatternFill(start_color=HEADER_FILL, end_color=HEADER_FILL, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = cell_border
ws1.row_dimensions[5].height = 36

# Weights row for Kịch bản A (Cân bằng mặc định)
ws1.cell(row=6, column=1, value="Trọng số Kịch bản A (Cân bằng)")
ws1.cell(row=6, column=1).font = Font(name="Calibri", size=9, bold=True, italic=True)
ws1.cell(row=6, column=1).border = cell_border

weights_a = [0.40, 0.20, 0.20, 0.15, 0.05]
for w_idx, w in enumerate(weights_a, 2):
    c = ws1.cell(row=6, column=w_idx, value=w)
    c.font = Font(name="Calibri", size=9, bold=True)
    c.number_format = "0.0%"
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.fill = PatternFill(start_color=LIGHT_BLUE, end_color=LIGHT_BLUE, fill_type="solid")
    c.border = cell_border

ws1.merge_cells("G6:K6")
ws1.cell(row=6, column=7, value="∑ Trọng số = 100% | Thứ hạng tính hoàn toàn tự động bằng công thức =RANK()")
ws1.cell(row=6, column=7).font = Font(name="Calibri", size=9, italic=True, color="627D98")
ws1.cell(row=6, column=7).alignment = Alignment(horizontal="center", vertical="center")
ws1.row_dimensions[6].height = 20

# Formulas for normalized scores from raw metrics
# YOLO26n: mAP50-95=0.5705, GFLOPs=5.89, TrackInfer=68.32ms, Arch=10.0, Size=9.79MB
# YOLO11n: mAP50-95=0.5749, GFLOPs=6.50, TrackInfer=77.55ms, Arch=8.5, Size=10.60MB
# YOLOv8n: mAP50-95=0.5791, GFLOPs=8.75, TrackInfer=87.45ms, Arch=8.0, Size=12.77MB
# YOLO12n: mAP50-95=0.5711, GFLOPs=7.46, TrackInfer=93.94ms, Arch=7.0, Size=10.57MB

# Normalization formulas:
# AI Quality: (mAP50-95 / 0.60) * 10
# FLOPs Score: (Min_FLOPs / FLOPs) * 10  -> 5.89 / FLOPs * 10
# Track Latency Score: (Min_Latency / Latency) * 10 -> 68.32 / Latency * 10
# Size Score: (Min_Size / Size) * 10 -> 9.79 / Size * 10

models_data = [
    # Model, Qual, FLOPs_score, Track_score, Arch_score, Size_score, Status, Pi4 Status, Note
    ("YOLO26n (Ứng viên sơ bộ)", 9.51, 10.00, 10.00, 10.0, 10.00, "ĐỀ XUẤT SƠ BỘ", "CHƯA ĐO TRÊN PI 4", "FLOPs thấp nhất (5.89B), No-DFL, thời gian xử lý video 240 frames nhanh nhất"),
    ("YOLO11n", 9.58, 9.06, 8.81, 8.5, 9.24, "DỰ PHÒNG TIN CẬY", "CHƯA ĐO TRÊN PI 4", "Kiến trúc C3k2 cân bằng, 0 FP trên video test mẫu, độ tương thích cao"),
    ("YOLOv8n (Retrain)", 9.65, 6.73, 7.81, 8.0, 7.67, "BASELINE ĐỐI CHỨNG", "CHƯA ĐO TRÊN PI 4", "Mô hình baseline đang chạy thực tế, mAP50-95 cao nhất trên valid nhưng FLOPs cao hơn 48%"),
    ("YOLO12n (Ứng viên bổ sung)", 9.52, 7.90, 7.27, 7.0, 9.26, "THAM KHẢO ĐỐI SOÁNH", "CHƯA ĐO TRÊN PI 4", "Ứng viên bổ sung từ artifacts Colab; Area Attention có overhead lớn trên CPU"),
]

start_row = 7
for i, row_data in enumerate(models_data):
    curr_row = start_row + i
    m_name, s_q, s_sp, s_tr, s_cp, s_sz, status, pi4_ev, note = row_data
    
    ws1.cell(row=curr_row, column=1, value=m_name).font = Font(name="Calibri", size=10, bold=True)
    ws1.cell(row=curr_row, column=2, value=s_q).number_format = "0.00"
    ws1.cell(row=curr_row, column=3, value=s_sp).number_format = "0.00"
    ws1.cell(row=curr_row, column=4, value=s_tr).number_format = "0.00"
    ws1.cell(row=curr_row, column=5, value=s_cp).number_format = "0.00"
    ws1.cell(row=curr_row, column=6, value=s_sz).number_format = "0.00"
    
    # Formula SUMPRODUCT: =SUMPRODUCT(B$6:F$6, B7:F7)
    ws1.cell(row=curr_row, column=7, value=f"=SUMPRODUCT(B$6:F$6, B{curr_row}:F{curr_row})")
    c_tot = ws1.cell(row=curr_row, column=7)
    c_tot.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    c_tot.number_format = "0.00"
    c_tot.fill = PatternFill(start_color=ACCENT_FILL, end_color=ACCENT_FILL, fill_type="solid")
    
    # Dynamic Rank formula: =RANK(G7, G$7:G$10)
    c_rank = ws1.cell(row=curr_row, column=8, value=f'=RANK(G{curr_row}, G$7:G$10)')
    c_rank.font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    
    ws1.cell(row=curr_row, column=9, value=status).font = Font(name="Calibri", size=10, bold=True, color="008000" if "ĐỀ XUẤT" in status else ("B7791F" if "DỰ PHÒNG" in status else "627D98"))
    ws1.cell(row=curr_row, column=10, value=pi4_ev).font = Font(name="Calibri", size=9, bold=True, color="C53030")
    ws1.cell(row=curr_row, column=11, value=note).font = Font(name="Calibri", size=9)
    
    for c_idx in range(1, 12):
        c = ws1.cell(row=curr_row, column=c_idx)
        c.border = cell_border
        if c_idx in [2, 3, 4, 5, 6, 7, 8, 9, 10]:
            c.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[curr_row].height = 24

# Section: Sensitivity Analysis Table (Phân tích độ nhạy theo 3 kịch bản trọng số)
ws1["A12"] = "BẢNG PHÂN TÍCH ĐỘ NHẠY TRỌNG SỐ (SENSITIVITY ANALYSIS)"
ws1["A12"].font = Font(name="Calibri", size=11, bold=True, color=NAVY)

sens_headers = [
    "Kịch bản Trọng số Nghiệp vụ",
    "Trọng số AI",
    "Trọng số FLOPs",
    "Trọng số Track",
    "Trọng số Kiến trúc",
    "Trọng số Size",
    "Điểm YOLO26n",
    "Hạng YOLO26n",
    "Điểm YOLO11n",
    "Hạng YOLO11n",
    "Nhận xét Kiểm định Độ nhạy"
]
for col_idx, h in enumerate(sens_headers, 1):
    cell = ws1.cell(row=13, column=col_idx, value=h)
    cell.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
    cell.fill = PatternFill(start_color="4A777A", end_color="4A777A", fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = cell_border
ws1.row_dimensions[13].height = 28

scenarios = [
    ("Kịch bản 1: Cân bằng Mặc định", 0.40, 0.20, 0.20, 0.15, 0.05, 
     "=0.4*B7 + 0.2*C7 + 0.2*D7 + 0.15*E7 + 0.05*F7", "=RANK(G14, G14:G16)", 
     "=0.4*B8 + 0.2*C8 + 0.2*D8 + 0.15*E8 + 0.05*F8", "=RANK(I14, I14:I16)", 
     "YOLO26n dẫn đầu nhờ ưu thế FLOPs và độ trễ frame suy luận nhanh nhất"),
    
    ("Kịch bản 2: Ưu tiên Tối đa Tốc độ Edge", 0.15, 0.35, 0.25, 0.20, 0.05, 
     "=0.15*B7 + 0.35*C7 + 0.25*D7 + 0.20*E7 + 0.05*F7", "=RANK(G15, G14:G16)", 
     "=0.15*B8 + 0.35*C8 + 0.25*D8 + 0.20*E8 + 0.05*F8", "=RANK(I15, I14:I16)", 
     "Khoảng cách giữa YOLO26n và các mô hình còn lại gia tăng mạnh (FLOPs thấp nhất)"),
    
    ("Kịch bản 3: Ưu tiên Tối đa Độ chính xác AI", 0.60, 0.10, 0.15, 0.10, 0.05, 
     "=0.60*B7 + 0.10*C7 + 0.15*D7 + 0.10*E7 + 0.05*F7", "=RANK(G16, G14:G16)", 
     "=0.60*B8 + 0.10*C8 + 0.15*D8 + 0.10*E8 + 0.05*F8", "=RANK(I16, I14:I16)", 
     "Khoảng cách điểm số thu hẹp đáng kể (do mAP giữa các mô hình không khác biệt có ý nghĩa thống kê)")
]

for idx, sc in enumerate(scenarios, 14):
    ws1.cell(row=idx, column=1, value=sc[0]).font = Font(name="Calibri", size=9, bold=True)
    for c_i in range(2, 7):
        c = ws1.cell(row=idx, column=c_i, value=sc[c_i-1])
        c.number_format = "0%"
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.font = Font(name="Calibri", size=9)
        c.border = cell_border
        
    ws1.cell(row=idx, column=7, value=sc[6]).number_format = "0.00"
    ws1.cell(row=idx, column=8, value=sc[7]).font = Font(name="Calibri", size=9, bold=True)
    ws1.cell(row=idx, column=9, value=sc[8]).number_format = "0.00"
    ws1.cell(row=idx, column=10, value=sc[9]).font = Font(name="Calibri", size=9, bold=True)
    ws1.cell(row=idx, column=11, value=sc[10]).font = Font(name="Calibri", size=9, italic=True)
    
    for c_i in [1, 7, 8, 9, 10, 11]:
        c = ws1.cell(row=idx, column=c_i)
        c.border = cell_border
        if c_i in [7, 8, 9, 10]:
            c.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[idx].height = 22

# Section 2: Detailed Technical Specifications Comparison Matrix
ws1["A18"] = "2. BẢNG THÔNG SỐ KỸ THUẬT VÀ KẾT QUẢ ĐO ĐỐI SOÁNH CHI TIẾT"
ws1["A18"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)

headers_tech = [
    "Nhóm Tiêu chí",
    "Chỉ số Kỹ thuật",
    "Đơn vị",
    "YOLOv8n (Retrain)",
    "YOLO11n",
    "YOLO26n (Ứng viên sơ bộ)",
    "YOLO12n (Ứng viên bổ sung)",
    "Loại Bằng chứng (Tag)",
    "Nguồn dữ liệu kiểm chứng"
]

for col_idx, h in enumerate(headers_tech, 1):
    cell = ws1.cell(row=19, column=col_idx, value=h)
    cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
    cell.fill = PatternFill(start_color=HEADER_FILL, end_color=HEADER_FILL, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = cell_border
ws1.row_dimensions[19].height = 28

tech_data = [
    # Nhóm 1: Kiến trúc & Độ phức tạp
    ("1. Kiến trúc & Độ phức tạp", "Số tham số (Parameters)", "M", 3.138, 2.590, 2.504, 2.568, "[ĐỌC TỪ ARTIFACT]", "results/model/weights/best.pt via ultralytics"),
    ("1. Kiến trúc & Độ phức tạp", "GFLOPs @ 640x640", "GFLOPs", 8.75, 6.50, 5.89, 7.46, "[ĐỌC TỪ ARTIFACT]", "results/model/args.yaml & model summary"),
    ("1. Kiến trúc & Độ phức tạp", "GFLOPs @ 960x960", "GFLOPs", 19.69, 14.80, 12.30, 19.55, "[ĐỌC TỪ ARTIFACT]", "Colab training logs & model summary"),
    ("1. Kiến trúc & Độ phức tạp", "Kích thước trọng số (.pt)", "MB", 6.56, 5.48, 5.44, 5.57, "[ĐỌC TỪ ARTIFACT]", "weights/best.pt disk size"),
    ("1. Kiến trúc & Độ phức tạp", "Kích thước file ONNX @ 640", "MB", 12.77, 10.60, 9.79, 10.57, "[ĐO TRỰC TIẾP]", "weights/best_img640.onnx disk size"),
    ("1. Kiến trúc & Độ phức tạp", "Đặc trưng Bounding Box Head", "Mô tả", "DFL Loss (16 bins)", "DFL (16 bins)", "No DFL / Direct 4-reg", "Area Attention A2", "[TRA CỨU NGOÀI]", "Ultralytics Docs & Architecture papers"),

    # Nhóm 2: Huấn luyện Colab & Fitness
    ("2. Huấn luyện Colab", "Số epochs hoàn thành (p=25)", "Epochs", 100, 100, 82, 82, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv (YOLO26n/12n dừng sớm @82)"),
    ("2. Huấn luyện Colab", "Best Fitness (0.1*mAP50+0.9*mAP50-95)", "Score", 0.64976, 0.65162, 0.65240, 0.65065, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv (Epoch 82, 79, 57, 57)"),
    ("2. Huấn luyện Colab", "Best mAP50 trên Colab (val960)", "Tỷ lệ", 0.8805, 0.8893, 0.8808, 0.8931, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv metric column"),
    ("2. Huấn luyện Colab", "Best mAP50-95 trên Colab (val960)", "Tỷ lệ", 0.6241, 0.6252, 0.6270, 0.6237, "[ĐỌC TỪ ARTIFACT]", "Colab results.csv metric column"),

    # Nhóm 3: Đánh giá Độc lập trên Tập Validation (267 ảnh, 724 nhãn)
    ("3. Đánh giá Validation Độc lập", "mAP50 @ 640x640 (Local CPU)", "Tỷ lệ", 0.8487, 0.8523, 0.8538, 0.8551, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Validation Độc lập", "mAP50-95 @ 640x640 (Local CPU)", "Tỷ lệ", 0.5791, 0.5749, 0.5705, 0.5711, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Validation Độc lập", "Precision @ 640x640", "Tỷ lệ", 0.8945, 0.8785, 0.8675, 0.8457, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Validation Độc lập", "Recall @ 640x640", "Tỷ lệ", 0.7850, 0.7818, 0.7928, 0.8122, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Validation Độc lập", "mAP50 @ 960x960 (Local CPU)", "Tỷ lệ", 0.8781, 0.8892, 0.8805, 0.8932, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),
    ("3. Đánh giá Validation Độc lập", "mAP50-95 @ 960x960 (Local CPU)", "Tỷ lệ", 0.6243, 0.6241, 0.6258, 0.6258, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "experiments/.../all_models_val_direct.json"),

    # Nhóm 4: Thống kê Bootstrap Paired (B=1000, 139 base stems)
    ("4. Phân tích Thống kê Bootstrap", "mAP50 95% Bootstrap CI", "Khoảng", "[0.808, 0.890]", "[0.813, 0.886]", "[0.807, 0.898]", "[0.819, 0.894]", "[ĐO TRỰC TIẾP]", "comprehensive_bootstrap_stats.json"),
    ("4. Phân tích Thống kê Bootstrap", "mAP50-95 95% Bootstrap CI", "Khoảng", "[0.539, 0.607]", "[0.538, 0.601]", "[0.532, 0.600]", "[0.545, 0.603]", "[ĐO TRỰC TIẾP]", "comprehensive_bootstrap_stats.json"),
    ("4. Phân tích Thống kê Bootstrap", "Recall 95% Bootstrap CI", "Khoảng", "[0.741, 0.818]", "[0.738, 0.820]", "[0.733, 0.814]", "[0.735, 0.816]", "[ĐO TRỰC TIẾP]", "comprehensive_bootstrap_stats.json"),
    ("4. Phân tích Thống kê Bootstrap", "Δ mAP50 vs YOLO26n (95% CI)", "Khoảng", "[-0.022, +0.031]", "[-0.018, +0.028]", "[Mốc so sánh 0.00]", "[-0.023, +0.017]", "[ĐO TRỰC TIẾP]", "comprehensive_bootstrap_stats.json (Tất cả chứa 0 -> p>0.05)"),
    ("4. Phân tích Thống kê Bootstrap", "Δ mAP50-95 vs YOLO26n (95% CI)", "Khoảng", "[-0.030, +0.016]", "[-0.024, +0.020]", "[Mốc so sánh 0.00]", "[-0.026, +0.013]", "[ĐO TRỰC TIẾP]", "comprehensive_bootstrap_stats.json (Tất cả chứa 0 -> p>0.05)"),

    # Nhóm 5: Benchmark trên Laptop CPU — Tham khảo gián tiếp cho Pi 4 (Intel Core i5-10300H)
    ("5. Benchmark Laptop CPU (Tham khảo)", "Độ trễ TB (Mean) @ 640x640", "ms", 59.58, 57.32, 50.70, 73.43, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json (4 threads)"),
    ("5. Benchmark Laptop CPU (Tham khảo)", "Độ trễ p50 (Median) @ 640x640", "ms", 59.15, 53.79, 45.03, 67.30, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Benchmark Laptop CPU (Tham khảo)", "Độ trễ p95 (95th%) @ 640x640", "ms", 63.73, 82.26, 72.64, 113.38, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Benchmark Laptop CPU (Tham khảo)", "Tốc độ FPS thuần @ 640x640", "FPS", 16.78, 17.45, 19.72, 13.62, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),
    ("5. Benchmark Laptop CPU (Tham khảo)", "Độ trễ TB (Mean) @ 960x960", "ms", 158.82, 186.45, 149.05, 209.69, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "onnx_cpu_benchmark_results.json"),

    # Nhóm 6: Thực nghiệm Minh họa ByteTrack trên 1 clip mô phỏng AI (videotesst2.mp4, 240 frames, 10s)
    ("6. ByteTrack trên Clip Mẫu (10s)", "True Positives (Biển chuẩn)", "Đối tượng", 4, 4, 4, 4, "[ĐO TRỰC TIẾP]", "advanced_evaluation_results.json (4/5 GT)"),
    ("6. ByteTrack trên Clip Mẫu (10s)", "False Positives (Báo động nhầm)", "Đối tượng", 0, 0, 1, 1, "[ĐO TRỰC TIẾP]", "advanced_evaluation_results.json (YOLO26n/12n có 1 FP)"),
    ("6. ByteTrack trên Clip Mẫu (10s)", "False Negatives (Bỏ sót)", "Đối tượng", 1, 1, 1, 1, "[ĐO TRỰC TIẾP]", "advanced_evaluation_results.json (Cả 4 mô hình đều sót OBJ_8)"),
    ("6. ByteTrack trên Clip Mẫu (10s)", "Thông lượng ổn định (Steady FPS)", "FPS", 32.4, 36.2, 40.4, 30.0, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "Chạy trên Laptop CPU i5-10300H"),
    ("6. ByteTrack trên Clip Mẫu (10s)", "Thời gian xử lý 240 frames (10s)", "Giây", 7.95, 6.90, 6.31, 8.37, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "Chạy trên Laptop CPU i5-10300H"),
    ("6. ByteTrack trên Clip Mẫu (10s)", "Độ trễ frame suy luận (AI+Track)", "ms", 87.45, 77.55, 68.32, 93.94, "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "Chạy trên Laptop CPU i5-10300H"),

    # Nhóm 7: Tình trạng Đo đạc trên Phần cứng Đích Raspberry Pi 4
    ("7. Thực tế trên Raspberry Pi 4", "Độ trễ thực tế trên Pi 4", "ms", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "Chưa có thiết bị vật lý để đo trực tiếp"),
    ("7. Thực tế trên Raspberry Pi 4", "Tốc độ FPS thực tế trên Pi 4", "FPS", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "Chưa có thiết bị vật lý để đo trực tiếp"),
    ("7. Thực tế trên Raspberry Pi 4", "Mức tiêu thụ RAM đỉnh trên Pi 4", "MB", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "CHƯA ĐO", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "Chưa có thiết bị vật lý để đo trực tiếp"),
    ("7. Thực tế trên Raspberry Pi 4", "Năng lực tính toán lý thuyết tối đa", "FPS", "~1.7 - 2.3", "~2.3 - 3.1", "~2.5 - 3.4", "~2.0 - 2.7", "[SUY LUẬN]", "Phép chia lý tưởng: 15-20 GFLOPS ÷ GFLOPs (chưa trừ overhead)")
]

for row_idx, r_data in enumerate(tech_data, 20):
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
        
        if c_idx in [3, 4, 5, 6, 7, 8]:
            c.alignment = Alignment(horizontal="center", vertical="center")
        elif c_idx == 1:
            c.alignment = Alignment(horizontal="left", vertical="center")
            c.font = Font(name="Calibri", size=9, bold=True)
            
        if "[CHƯA ĐO" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="C53030")
        elif "[ĐO TRỰC TIẾP" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="2B6CB0")
        elif "[ĐỌC TỪ ARTIFACT]" in str(val):
            c.font = Font(name="Calibri", size=9, bold=True, color="2F855A")
            
    ws1.row_dimensions[row_idx].height = 20

# Sheet 2: ChiTiet_ThucNghiem_Va_Nguon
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
    (4, "Artifact YOLO12n 960 (Ứng viên bổ sung)", "[ĐỌC TỪ ARTIFACT]", "34.4 MB zip giải nén", "artifacts/experiments/model_comparison/results/yolo12n_960/results.csv", "metrics/mAP50-95(B), metrics/mAP50(B)", "Ứng viên bổ sung từ Colab CSV huấn luyện 82 epochs, seed=42"),
    (5, "Đánh giá Validation 640x640 độc lập", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "mAP50: 84.87% - 85.51%", "artifacts/experiments/model_comparison/results/all_models_val_direct.json", "val640 -> mAP50, mAP50_95, P, R", "Chạy YOLO.val() trên tập validation (data/datasets/v13_clean/valid - 267 ảnh, 724 nhãn)"),
    (6, "Đánh giá Validation 960x960 độc lập", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "mAP50: 87.81% - 89.32%", "artifacts/experiments/model_comparison/results/all_models_val_direct.json", "val960 -> mAP50, mAP50_95, P, R", "Chạy YOLO.val() trên tập validation (data/datasets/v13_clean/valid - 267 ảnh, 724 nhãn)"),
    (7, "Độ trễ suy luận ONNX Runtime 640", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "YOLO26n: 50.70ms | v8n: 59.58ms", "artifacts/experiments/model_comparison/results/onnx_cpu_benchmark_results.json", "latency_mean_ms, latency_p50_ms, latency_p95_ms", "onnxruntime 1.30.0 CPUExecutionProvider, Intel Core i5-10300H, 4 threads (Tham khảo gián tiếp cho Pi 4)"),
    (8, "Độ trễ suy luận ONNX Runtime 960", "[ĐO TRỰC TIẾP TRÊN LAPTOP CPU]", "YOLO26n: 149.05ms | v8n: 158.82ms", "artifacts/experiments/model_comparison/results/onnx_cpu_benchmark_results.json", "latency_mean_ms, latency_p50_ms, latency_p95_ms", "onnxruntime 1.30.0 CPUExecutionProvider, Intel Core i5-10300H, 4 threads (Tham khảo gián tiếp cho Pi 4)"),
    (9, "Thống kê Paired Bootstrap mAP & Recall", "[ĐO TRỰC TIẾP]", "B=1000, 139 base stems", "artifacts/experiments/model_comparison/results/comprehensive_bootstrap_stats.json", "paired_differences_vs_yolo26n", "Tái lấy mẫu có hoàn lại trên 139 base stems của tập validation; tính 95% CI cho ΔmAP50, ΔmAP50-95 và ΔRecall"),
    (10, "Minh họa Bám vết ByteTrack (Clip 10s)", "[ĐO TRỰC TIẾP]", "Clip AI videotesst2.mp4 (240 frames, 5 GT items)", "artifacts/experiments/model_comparison/results/advanced_evaluation_results.json", "video_tracking_evaluation -> tp, fp, fn, steady_fps", "Chạy trên 1 clip mẫu để kiểm tra tính tương thích của ONNX tensor với ByteTrack; không suy rộng cho toàn bộ CCTV"),
    (11, "Kiểm tra rò rỉ dữ liệu (Zero Leakage)", "[ĐO TRỰC TIẾP]", "Overlap = 0 giữa các tập", "data/datasets/v13_clean/ (train, valid, test)", "audit_models.py (set intersection base stems)", "1,042 train stems, 139 valid stems, 146 test stems - Tuyệt đối không rò rỉ dữ liệu"),
    (12, "Tương thích Kiến trúc Edge ARMv8", "[TRA CỨU NGOÀI]", "ONNX Opset 18 / CPU FP32", "Tài liệu chính thức Ultralytics & ONNX Runtime", "CPU Execution Provider ARM NEON SIMD", "Mô hình FP32 ONNX tương thích 100% với ONNX Runtime ARM64 trên Raspberry Pi OS"),
    (13, "Độ trễ thực tế trên Raspberry Pi 4", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "CHƯA ĐO", "Không áp dụng", "Không áp dụng", "Chưa có phần cứng Pi 4 vật lý để kết nối đo trực tiếp; mọi số đo Laptop chỉ là bằng chứng gián tiếp"),
    (14, "Mức chiếm dụng RAM thực tế Pi 4", "[CHƯA ĐO TRÊN RASPBERRY PI 4]", "CHƯA ĐO", "Không áp dụng", "Không áp dụng", "Cần chạy script đo bộ nhớ RSS thực tế qua psutil trên bo mạch Pi 4 thực tế"),
    (15, "Biến động do Seed huấn luyện (Training Seed)", "[CHƯA ĐO]", "Chỉ có 1 seed 42", "results.csv của 4 mô hình", "args.yaml -> seed: 42", "Mỗi mô hình chỉ train đúng 1 lần với seed=42; bootstrap chỉ đo bất định mẫu đánh giá, không đo biến động seed")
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

# Column widths
ws1.column_dimensions['A'].width = 25
ws1.column_dimensions['B'].width = 20
ws1.column_dimensions['C'].width = 20
ws1.column_dimensions['D'].width = 18
ws1.column_dimensions['E'].width = 18
ws1.column_dimensions['F'].width = 18
ws1.column_dimensions['G'].width = 18
ws1.column_dimensions['H'].width = 14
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
print(f"[✓] Đã tạo thành công file Excel v2: {out_xlsx.resolve()}")
