# Mục 23.4 · Lưu đồ thuật toán xác định dấu hiệu lấn chiếm

**Hình 3.4** giải thích khối “Kiểm tra dấu hiệu lấn chiếm” trong Hình 3.3. Phạm vi là một biển trong một lượt suy luận, ở chế độ giám sát theo thời gian với cấu hình của phiên bản `fc57e79`. Hai đường ngoài cùng đi tới kết thúc mà không tạo yêu cầu ghi mới. Hệ thống tiếp tục xét các biển khác trong cùng khung hình.

Trong đồ án, đối tượng quan tâm là biển đặt dưới đất. Ba điểm đáy chỉ là ước lượng chân biển từ hộp bao 2D. Cách kiểm tra này vẫn có thể nhầm khi bị che khuất hoặc khi hình chiếu biển treo cao trùng vùng vỉa hè. Trạng thái xác nhận của thuật toán là căn cứ gửi cảnh báo cho người thẩm định.

## Sáu quyết định trên hình

[ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:266–491, src/violation/checker.py:55–136, configs/settings.yaml:36–52]

| Điều kiện | Đúng (Đ) | Sai (S) | Đối chiếu |
|---|---|---|---|
| Mẫu thật, mới và ID hợp lệ? | Cập nhật chuyển động và lịch sử theo dõi. | Không cộng thời gian hoặc báo mới. Hộp dự đoán và mẫu lặp giữ trạng thái hiện có. ID chưa hợp lệ chỉ nhận trạng thái ban đầu. | [Mẫu lặp, hộp dự đoán](../../src/tracking/verifier.py#L304), [ID chưa hợp lệ](../../src/tracking/verifier.py#L361) |
| Chân biển đạt và giao ≥ 30%? | Có ít nhất một ROI thỏa đồng thời hai tiêu chí. Xét chuyển động. | Cập nhật số lần liên tiếp không đạt. Tùy dung sai và lịch sử, hệ thống giữ nghi vấn hoặc xóa chuỗi. | [Kiểm tra hình học](../../src/violation/checker.py#L67), [nhiều ROI](../../src/violation/checker.py#L113), [dung sai](../../src/tracking/verifier.py#L468) |
| Đang di chuyển? | Xóa phần quan sát đã tích lũy, giữ nghi vấn với lý do di chuyển. | Xét thay đổi vị trí rồi cập nhật chuỗi ứng viên. | [Bộ lọc chuyển động](../../src/tracking/motion_filter.py#L115), [xử lý khi di chuyển](../../src/tracking/verifier.py#L393) |
| Đủ 3 giây và 75% lượt hợp lệ? | Xét thời gian đứng yên và độ tin cậy. | Giữ nghi vấn. | [Cửa sổ quan sát](../../src/tracking/verifier.py#L145), [cách tính](../../src/tracking/verifier.py#L164), [cập nhật mẫu](../../src/tracking/verifier.py#L412) |
| Đứng yên đủ lâu, đủ tin cậy? | Xác nhận dấu hiệu lấn chiếm khi đạt cả hai ngưỡng. | Giữ nghi vấn và ghi lý do. | [Độ tin cậy và thời gian tĩnh](../../src/tracking/verifier.py#L426) |
| Trùng hoặc đang bị khóa? | Giữ trạng thái xác nhận. Không gửi lại khi đã báo, chưa đến hạn thử lại hoặc trùng vị trí. | Phát yêu cầu ghi hồ sơ cho biển này. | [Kiểm tra trước khi báo](../../src/tracking/verifier.py#L443), [chống trùng theo vị trí](../../src/tracking/verifier.py#L211) |

## Các ngưỡng và trường hợp dễ nhầm

- **Chân biển và diện tích.** [Ba điểm đáy](../../src/roi/geometry.py#L69) là góc trái, trung điểm và góc phải cạnh dưới hộp. Chỉ cần một điểm đạt, có dung sai 15 px. Tỷ lệ giao bằng diện tích giao giữa hộp và một ROI chia cho diện tích hộp. Hai ROI cùng đạt 20% không được cộng thành 40%. [Cấu hình không gian](../../configs/settings.yaml#L36).
- **Chuyển động.** Bộ lọc đo độ dời lớn nhất của tâm trong cửa sổ danh định 1 giây. Vận tốc trên 35 px/s **hoặc** độ dời vượt ngưỡng thích ứng đều có thể kích hoạt nhánh di chuyển. Ngưỡng dịch chuyển bằng một nửa đường chéo trung bình của hộp, giới hạn từ 15 đến 40 px theo [cấu hình](../../configs/settings.yaml#L74) và [phép tính](../../src/tracking/motion_filter.py#L121).
- **Thời gian.** Mỗi cặp quan sát hợp lệ liên tiếp đóng góp tối đa một chu kỳ suy luận khi biết tần suất. Không cộng thời gian bị che hoặc khoảng nối qua lần tái xuất. Khoảng cách vượt 1,5 giây có thể [xóa chuỗi hiện tại](../../src/tracking/verifier.py#L281). Khi [biển đổi vị trí](../../src/tracking/verifier.py#L336), hệ thống kiểm tra lại mốc theo dõi trước khi cộng mẫu.
- **Mật độ.** Tại 8 lượt suy luận/giây, cửa sổ đủ 3 giây gồm 25 lượt tính cả mốc đầu. Cần ít nhất 19 lượt hợp lệ trong cửa sổ đó, đồng thời vẫn phải tích lũy đủ 3 giây. Mẫu số tính theo lượt suy luận. Khung video chủ động bỏ qua không làm giảm tỷ lệ này.
- **Đứng yên và độ tin cậy.** Thời gian đứng yên tối thiểu 2 giây có thể tích lũy đồng thời với thời gian quan sát 3 giây. Độ tin cậy trung bình của các mẫu được giữ phải đạt 0,40. [Cấu hình](../../configs/settings.yaml#L42) được truyền tới [bộ xác minh](../../src/utils/config_loader.py#L264).
- **Chống báo trùng.** Khóa theo chuỗi đã báo khác với cửa sổ 60 giây để đối chiếu vị trí. [So sánh hộp](../../src/incident.py#L4) kết hợp độ giao và độ lệch tâm. [Bán kính thích ứng](../../src/tracking/verifier.py#L188) phụ thuộc chiều rộng hộp. Hệ thống kiểm tra cả vị trí đã báo và vị trí đã dành cho yêu cầu khác trong cùng khung hình. Một biển giữ nguyên trạng thái có thể tiếp tục bị khóa sau 60 giây.
- **Bàn giao hồ sơ.** [Vòng giám sát](../../main.py#L387) gọi [bộ ghi](../../src/evidence/recorder.py#L21) và [phản hồi kết quả](../../src/tracking/verifier.py#L222). Lỗi ghi không kích hoạt khóa thành công. Hệ thống có thể thử lại sau 1, 2, 4 rồi tối đa 8 giây theo thời gian nguồn nếu chuỗi vẫn được xác nhận. Cơ sở dữ liệu còn [kiểm tra hồ sơ trùng](../../src/database/db.py#L285) khi ghi.

## Thử nghiệm mô phỏng

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/flow234/simulation.json] Mỗi tình huống dùng 81 lượt từ 0 tới 10 giây, cách nhau 0,125 giây. Đầu vào là các hộp bao mô phỏng, mặc định 100 × 100 px, độ tin cậy 0,90. Chương trình gọi trực tiếp bộ kiểm tra và xác minh của dự án, mô phỏng phản hồi ghi thành công. Cột cuối ghi yêu cầu cảnh báo của thuật toán, không đếm bản ghi SQLite.

| Tình huống | Quan sát | Cảnh báo mới |
|---|---|---|
| Biển đứng yên trong ROI | Đủ thời gian lúc 3,00 s | 1 lúc 3,00 s |
| Giao 29%, chân đạt | Chưa đạt ngưỡng diện tích | 0 |
| Giao 30%, chân đạt | Đạt đúng ngưỡng diện tích | 1 lúc 3,00 s |
| Giao 50%, chân không đạt | Cả ba điểm đáy ngoài dung sai | 0 |
| Hai ROI, mỗi vùng giao 20% | Kết quả chọn một vùng là 20% | 0 |
| ID bằng 0 | Không có mã theo dõi hợp lệ | 0 |
| Biển dịch 6 px mỗi lượt | 80 lượt được đánh dấu di chuyển sau mẫu đầu | 0 |
| Che 8 lượt từ giây 1 đến trước giây 2 | Loại 1,125 giây thiếu cặp hợp lệ và chờ thêm 0,125 giây để đủ mật độ | 1 lúc 4,25 s |
| Mỗi ba lượt có một hộp dự đoán | Tích lũy 3,38 s nhưng mật độ dưới 75% | 0 |
| Độ tin cậy 0,35 | Đã tích lũy 10 giây nhưng thiếu độ tin cậy | 0 |
| Cùng vị trí, đổi ID tại 3,125 s | ID thứ hai được xác nhận lúc 6,125 s và bị chặn báo trùng | 1 lúc 3,00 s |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] Các phép thử cô lập logic sau bám vết. Không suy ra độ chính xác YOLO, tần suất báo giả ngoài đường hay hiệu năng Pi 4 từ bảng này.

## Năm câu hỏi khi bảo vệ

**1. Biển giao 50% diện tích với vỉa hè có chắc chắn bị cảnh báo?**  
Chưa đủ. Ít nhất một điểm đáy phải đạt trong cùng ROI. Trong ca mô phỏng giao 50% nhưng chân ngoài vùng, hệ thống không cảnh báo.

**2. Vì sao phải kiểm tra cả thời gian lẫn tỷ lệ quan sát?**  
Các mẫu rời rạc vẫn có thể tích lũy đủ thời gian sau một đoạn dài. Tỷ lệ quan sát buộc hệ thống có đủ bằng chứng gần thời điểm ra quyết định. Trong ca mẫu thưa, hệ thống tích lũy 3,38 giây mà vẫn giữ nghi vấn.

**3. Có cần chờ tổng cộng 5 giây vì phải đứng yên 2 giây và được quan sát 3 giây?**  
Hai khoảng có thể trùng nhau. Với biển đứng yên ngay từ đầu và quan sát liên tục, ca mô phỏng tạo cảnh báo ở giây 3.

**4. Vì sao che một giây lại làm cảnh báo chậm 1,25 giây?**  
Ở ca mô phỏng này, lượt cuối trước che là 0,875 giây và lượt đầu thấy lại là 2,000 giây. Khoảng giữa hai mốc dài 1,125 giây không được cộng. Sau 3 giây quan sát tích lũy, cần thêm một lượt 0,125 giây để mật độ gần nhất đạt 19/25. Cảnh báo xuất hiện lúc 4,25 giây.

**5. Thay đổi ID có tạo thêm hồ sơ không?**  
Trong ca thử đổi ID tại cùng vị trí, ID thứ hai đủ điều kiện xác nhận nhưng bị chặn bởi kiểm tra trùng vị trí. Việc lập hồ sơ còn phụ thuộc bộ ghi và cơ sở dữ liệu. Cán bộ là người xét duyệt cuối cùng.

## Tái lập

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/flow234/pytest.xml] Đã chạy 8 tệp kiểm thử, 179 kiểm thử đạt, không lỗi, không bỏ qua. Một số phép kiểm tra trọng tâm gồm [thời gian và mật độ](../../tests/test_observation_time.py#L68), [đổi biển ngay trước ngưỡng](../../tests/test_candidate_identity.py#L16), [di dời](../../tests/test_relocation.py#L39) và [thử lại khi ghi lỗi](../../tests/test_evidence_delivery.py#L382).

Chạy từ thư mục gốc dự án bằng PowerShell. Bản sao mã mô phỏng nằm dưới đây để có thể tái lập cả khi thư mục kết quả cục bộ không đi kèm dự án.

```powershell
$py = '.venv-demo/Scripts/python.exe'
& $py -B -X utf8 -m pytest -q tests/test_violation_checker.py tests/test_temporal_verifier.py tests/test_observation_time.py tests/test_relocation.py tests/test_candidate_identity.py tests/test_tracking_identity.py tests/test_enhancements_pipeline.py tests/test_evidence_delivery.py --tb=short
@"
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path('src').resolve()))
from utils.config_loader import load_settings, build_checker_from_settings, build_verifier_from_settings
cfg = load_settings()
checker = build_checker_from_settings(cfg)
def rect(x1,y1,x2,y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
full = [rect(0,0,1000,600)]
rois = {'area29':[rect(171,0,500,500)], 'area30':[rect(170,0,500,500)],
        'no_foot':[rect(0,0,500,150)], 'split':[rect(0,0,120,500),rect(180,0,500,500)]}
def run(case):
    v = build_verifier_from_settings(cfg,source_fps=8)
    roi = rois.get(case,full)
    events, confirmed, moving = [], [], 0
    for i in range(81):
        t = i/8
        track = 0 if case=='invalid_id' else 2 if case=='new_id' and i>=25 else 1
        x = 100+i*6 if case=='moving' else 100
        obj = dict(track_id=track, box=(x,100,x+100,200),
                   conf=0.35 if case=='low_conf' else 0.90,
                   is_coasted=(case=='occlusion' and 8<=i<16) or (case=='sparse' and i%3==2))
        result = v.process_frame([obj],checker,roi,current_timestamp=t,defer_alerts=True)[0]
        if result.get("is_moving",False): moving += 1
        if result["temporal_status"]=="CONFIRMED": confirmed.append([track,t])
        if result["is_new_alert"]:
            events.append([track,t])
            v.finish_alert(track,True)
    return dict(events=events,first_confirmed={str(k):min(t for tid,t in confirmed if tid==k)
               for k in sorted(set(tid for tid,t in confirmed))},moving_steps=moving,
               last_observed_s=result['violation_seconds'],overlap_pct=result["spatial_res"]["overlap_pct"],
               foot=result["spatial_res"]["is_base_inside"],suppressed=v.suppressed_count)
cases = ['static','area29','area30','no_foot','split','invalid_id','moving','occlusion','sparse','low_conf','new_id']
report={case:run(case) for case in cases}
print(json.dumps(report,ensure_ascii=False,indent=2))
"@ | & $py -B -X utf8 -
```

Mở [Draw.io](Luu_do_xac_dinh_lan_chiem.drawio) để chỉnh sửa. Chèn [SVG](Luu_do_xac_dinh_lan_chiem.svg) vào báo cáo hoặc dùng [bản Word](Thuyet_minh_Luu_do_xac_dinh_lan_chiem.docx) đã có chú thích. Liên kết mã nguồn tính từ thư mục `So_do_khoi/23.4_Luu_do_xac_dinh_lan_chiem`.

