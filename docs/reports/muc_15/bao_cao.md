# Mục 15 · Thử bền CPU bằng video mô phỏng 10 phút

**Khuyến nghị cho buổi bảo vệ.** Giữ cấu hình `skip=2` toàn khung làm mặc định. Với cùng video, `skip=11` toàn khung giảm tải CPU trung bình từ 84,14% xuống 34,60% nhưng bỏ sót một cảnh báo. Chưa nên dùng riêng tiêu chí “không trùng hồ sơ” để chọn cấu hình. Một hệ thống bỏ sót biển vẫn có thể không ghi trùng.

[SỐ LIỆU THỰC NGHIỆM: [toàn khung skip 2](skip2/summary.json), [toàn khung skip 11](skip11/summary.json)]

## 1. Hai lượt chạy đồng bộ

CPU Intel Core i5-10300H, 8 CPU logic, Windows 11, ONNX Runtime 1.30.0. Mỗi lượt đọc cùng video 600 giây với mục tiêu 24 khung/s. Bốn biển tham chiếu trong ROI gồm `01.4` Cơm nhà, `01.5` Vàng ở giữa, `01.6` Vàng phía xa và `01.7` Đỏ phía xa. Kỳ vọng bốn hồ sơ riêng, mỗi biển một hồ sơ trong cả lượt.

| Chỉ số | Skip 2 · mỗi 3 khung | Skip 11 · mỗi 12 khung |
|---|---:|---:|
| Khung đã đọc | 14.400 | 14.400 |
| Lượt AI, trong đó có xác nhận 960 px | 4.800, gồm 270 | 1.200, gồm 75 |
| Thời gian thực | 618,91 s | 606,92 s |
| Vượt thời lượng video | 18,91 s | 6,92 s |
| Khung/s tính trên toàn phiên | 23,27 | 23,73 |
| Khung/s thấp nhất trong 60 khoảng | 18,45 | 23,02 |
| Lượt AI mỗi giây thực | 7,76 | 1,98 |
| CPU trung bình của tiến trình, tính trên toàn máy | 84,14% | 34,60% |
| CPU trung bình cao nhất trong một khoảng | 91,10% | 35,75% |
| Thời gian gọi `ObjectTracker.track` trung bình | 33,22 ms | 29,46 ms |
| Vị trí đã lưu / cần lưu | **4/4 · Đạt** | **3/4 · Thiếu 01.7** |
| Hồ sơ trùng / lượt ghi lỗi | 0 / 0 | 0 / 0 |

[SỐ LIỆU THỰC NGHIỆM: [mẫu skip 2](skip2/samples.csv), [mẫu skip 11](skip11/samples.csv), [môi trường](environment.json)]

Khoảng 100–110 giây video ở `skip=2` mất 13,01 giây thực, đạt 18,45 khung/s. Lần gọi `track` dài nhất trong khoảng là 631,87 ms. Khoảng tiếp theo phục hồi lên 22,94 khung/s. Chưa có dữ liệu để quy nguyên nhân cho nhiệt độ hay tác vụ nền. Hai lượt đều đọc đủ tệp và đều mất hơn 600 giây. Kết quả này chưa chứng minh khả năng xử lý RTSP trực tiếp ở 24 FPS. [SỐ LIỆU THỰC NGHIỆM: [samples.csv, lượt 2](skip2/samples.csv)] [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

## 2. Bộ nhớ và trạng thái theo dõi

| Chỉ số | Skip 2 | Skip 11 |
|---|---:|---:|
| RSS cao nhất trong 60 mẫu | 467,46 MiB | 463,77 MiB |
| RSS trung vị phút 2 → phút 10 | 461,48 → 462,79 MiB | 458,32 → 459,24 MiB |
| Chênh RSS | +1,31 MiB | +0,92 MiB |
| Chênh bộ nhớ riêng | +1,64 MiB | +0,61 MiB |
| Độ dốc RSS sau phút đầu | +0,22 MiB/phút | +0,08 MiB/phút |
| Số phần tử trong mỗi bảng `track_memory`, `id_mapping`, `track_records` tại các mẫu | 5 | 4 |
| Số luồng tại mẫu đầu → cuối | 37 → 34 | 37 → 34 |
| Số handle tại mẫu đầu → cuối | 558 → 546 | 558 → 546 |

[SỐ LIỆU THỰC NGHIỆM: [skip2/summary.json](skip2/summary.json), [skip11/summary.json](skip11/summary.json)]

Không thấy bộ nhớ tăng nhanh hoặc số phần tử trong các bảng bám vết tăng dần tại các mốc đo. Vẫn có chênh dương nhỏ ở cả hai lượt. Cảnh lặp với bốn biển đứng yên ít tạo ID mới. Cần nhiều cảnh thay đổi, đứt luồng và thời gian dài hơn để đánh giá rò rỉ bộ nhớ. Chưa đo RAM, nhiệt độ hoặc giảm xung trên Raspberry Pi 4. [RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ]

## 3. Vì sao biển đỏ xa bị bỏ sót?

Trên toàn khung, ba biển `01.4`, `01.5`, `01.6` đều có hồ sơ từ giây 3,000 trong cả hai lượt. Biển đỏ `01.7` có hộp tham chiếu rộng 19 px, cao 32 px. Khi `skip=2`, vị trí này được bám thật ở 4.680/4.800 lượt, đạt `CONFIRMED` ở 15 lượt trong vòng đầu và phát cảnh báo ở giây 3,875. Các vòng sau vẫn duy trì hồ sơ đã lưu dù trạng thái xác nhận trên khung hình thay đổi. Ở `skip=11`, biển được bám thật ở 1.200/1.200 lượt nhưng không có cảnh báo.

[SỐ LIỆU THỰC NGHIỆM: [lượt 2](skip2/summary.json), [lượt 11](skip11/summary.json), [quan sát sau khi khởi động lại](skip2/detail_7.csv)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_13_4/anchors.json:57–64]

Bộ xác minh yêu cầu tích lũy ít nhất 3 giây và điểm tin cậy trung bình ít nhất 0,40, cùng điều kiện đứng yên và mật độ quan sát. Điểm lấy trung bình trên tối đa 200 lần quan sát hợp lệ của chuỗi. Vì giới hạn tính theo mẫu, 200 lượt bao phủ khoảng 25 giây tại 8 Hz và 100 giây tại 2 Hz nếu được thấy liên tục. Mỗi lượt đã bám không mặc nhiên đủ điều kiện lập hồ sơ.

[ĐÃ XÁC MINH TRONG CODE: configs/settings.yaml:43–50, src/tracking/verifier.py:165–172,328–330,354–386]

**Đối chứng tại `skip=11`.** Sau lượt thăm dò 30 giây, chạy lại cùng 14.400 khung ở hai chế độ không khóa FPS, mỗi lần dùng DB mới. Không đổi mô hình hay ngưỡng. Dùng hai lượt này để kiểm tra lý do xác nhận, tách khỏi kết quả tải CPU ở phần 1.

| Biển đỏ 01.7 | Toàn khung | Cắt ROI |
|---|---:|---:|
| Quan sát thật đủ điều kiện không gian | 1.200/1.200 | 1.200/1.200 |
| Điểm trung bình sau khi tích lũy đủ 3 giây | 0,35719–0,39749 | 0,78924–0,80583 |
| Lượt `CONFIRMED` sau mốc 3 giây | 0/1.194 | 1.194/1.194 |
| Vòng có xác nhận | 0/60 | 60/60 |
| Thời điểm tạo hồ sơ cho 01.7 | Không tạo | 3,000 s |
| Tổng hồ sơ cho cả bốn vị trí | **3/4** | **4/4** |

Cả 1.194 lượt đủ thời gian ở chế độ toàn khung đều ghi lý do `CONF`. Phát hiện, bám vết và kiểm tra vị trí đều có kết quả cho biển này. Khâu chặn trực tiếp là điểm trung bình. Cắt ROI là phương án đáng đo tiếp trên phần cứng đích. Không có căn cứ từ một clip để hạ ngưỡng toàn hệ thống, kết luận phải train lại hoặc gán mức CPU 34,60% cho lượt cắt ROI.

[SỐ LIỆU THỰC NGHIỆM: [thăm dò 30 giây](skip11/crop_probe.json), [toàn khung](skip11/diag_full.json), [điểm từng lượt](skip11/diag_full.csv), [cắt ROI](skip11/diag_crop.json), [điểm từng lượt khi cắt](skip11/diag_crop.csv)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_15/restart.py:38–70,74–108]

## 4. Chống trùng, cơ sở dữ liệu và ảnh

- **Chạy liên tục.** Lượt `skip=2` lưu 4 hồ sơ, lượt `skip=11` lưu 3. Mỗi biển được báo có đúng một hồ sơ. Không có lỗi ghi và không có lượt gọi DB bị chặn trùng trong hai phiên liên tục. Không quy 59 vòng sau thành 59 lần DB chặn trùng. Bộ xác minh giữ trạng thái đã báo theo vết và có thời gian chờ theo vị trí.
- **Khởi động lại.** Dùng bản sao SQLite của từng lượt, tạo lại bộ theo dõi và đọc 30 giây đầu. Lần lượt 4/4 và 3/3 yêu cầu ghi được nhận diện là đã có hồ sơ. Số bản ghi và nội dung không đổi, không ghi thêm JPEG. Phép thử này chỉ xét hồ sơ đang chờ duyệt.
- **Bằng chứng.** Hai DB thử đều dùng WAL và vượt qua `integrity_check`. Đối chiếu từng sự kiện mới theo camera, ID, tọa độ và đúng một vị trí có IoU từ 0,50. Đã kiểm tra 7 ảnh toàn cảnh với băm trong DB và so 14 ảnh gốc, ảnh cắt với mã hóa JPEG từ khung nguồn. Không còn ảnh chưa liên kết trong hai thư mục thử.

[SỐ LIỆU THỰC NGHIỆM: [hồ sơ 2](skip2/summary.json), [hồ sơ 11](skip11/summary.json), [thử lại 2](skip2/restart.json), [thử lại 11](skip11/restart.json)] [ĐÃ XÁC MINH TRONG CODE: src/tracking/verifier.py:177–208,385–398, src/database/db.py:316–330, src/evidence/recorder.py:21–30, docs/reports/muc_15/analyze.py:85–158]

## 5. Tệp bàn giao và kiểm thử

- Mở `Thu_ben_15.html` trên máy, kéo thanh thời gian hoặc chọn **FPS thấp nhất**. Hai ảnh `Bieu_do_15.png` và `Bien_do_01_7.png` có thể đưa vào báo cáo hoặc slide.
- [303 kiểm thử đạt](pytest.txt), gồm 285 ca trong `tests/`, 6 ca mục 14 và 12 ca mục 15. Bộ kiểm thử kiểm tra phép tính và sự nhất quán của dữ liệu. Tiêu chí đủ bốn vị trí vẫn **không đạt** ở `skip=11` toàn khung, được ghi riêng bằng `coverage_pass=false`.
- [Trình duyệt Edge](ui_check.txt) đối chiếu 120 dòng hiển thị với CSV, thử thanh trượt, nút cực trị và màn hình rộng 390 px. [SỐ LIỆU THỰC NGHIỆM: [kết quả pytest](pytest.txt), [kết quả kiểm tra giao diện](ui_check.txt)]

## Tái lập và đọc số đo

**Dữ liệu.** Clip mô phỏng 01 dài 10 giây, 1.280 × 720, 24 FPS. FFmpeg ghép 60 bản sao, gán thời lượng 10 giây mỗi đoạn, giữ nguyên luồng H.264 và bỏ âm thanh. Lần thử ban đầu dùng `-stream_loop` bị lặp thời điểm ở điểm nối, làm lệch tốc độ đọc. Bản đó đã loại. Bản dùng để đo khớp mã băm BGR của cả 14.400 khung sau giải mã, kiểm tra sai lệch mốc từng khung dưới 0,1 ms. Các lần lặp không tạo thêm cảnh độc lập.

[SỐ LIỆU THỰC NGHIỆM: [input.json](input.json)] [ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_15/prepare.py:34–89]

**Cách chạy.** Hai tiến trình lần lượt dùng cơ sở dữ liệu trống và thư mục bằng chứng riêng. Gọi `main.main` ở chế độ `monitor --onnx --headless --sync-fps --target-fps 24 --no-roi-crop`. Đọc liên tục một tệp dài để không kích hoạt reset khi lặp tệp. Các hàm quan sát gọi logic gốc và ghi tổng mỗi 240 khung. Chạy `skip=2` trước, `skip=11` sau. Mỗi cấu hình một lần trên cùng máy tính, chưa loại hết ảnh hưởng thứ tự, nhiệt độ hay tác vụ nền.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_15/soak.py:42–177, main.py:314–349,419–432, configs/settings.yaml:25–30] [SỐ LIỆU THỰC NGHIỆM: [môi trường](environment.json), [lượt 2](skip2/run.json), [lượt 11](skip11/run.json)]

**Cách tính.** Lấy 14.400 chia tổng số giây đồng hồ từ lúc bắt đầu đọc đến lần đọc hết tệp. Tính cả thời gian chờ, vẽ, suy luận, ghi ảnh và SQLite trong vòng lặp. Mô hình có thể khởi tạo một phần ở lần suy luận đầu. Không tính thời gian chuẩn bị tệp hay giải phóng tài nguyên cuối phiên. So với mục 14 cần lưu ý mục đó đọc tệp ở chế độ `--no-sync`. Mỗi khung có hạn mức riêng, nếu một khung chậm thì phần thời gian vượt không được bù bằng cách rút ngắn thời gian chờ ở khung kế. Dòng “Tốc độ xử lý trung bình” của CLI dùng giá trị làm mượt gần cuối phiên. Trong báo cáo này dùng tổng khung chia tổng thời gian.

[ĐÃ XÁC MINH TRONG CODE: main.py:284–291,418–443, src/utils/fps_tracker.py:9–30, docs/reports/muc_15/analyze.py:37–75]

**Tài nguyên.** CPU của tiến trình Python bằng tổng thời gian CPU user + system chia thời gian thực và số CPU logic, nhân 100. RAM lấy mẫu đồng bộ ở cuối mỗi vòng video 10 giây. RSS là bộ nhớ thường trú, private là bộ nhớ riêng đã cam kết trên Windows. So trung vị 6 mẫu phút thứ 2 với 6 mẫu phút thứ 10. Hệ số góc tính theo phút thực sau khi bỏ 6 mẫu đầu. Các mức cao nhất chỉ là cực đại trong mẫu. Có thể bỏ qua đỉnh ngắn giữa hai mẫu.

[ĐÃ XÁC MINH TRONG CODE: docs/reports/muc_15/soak.py:35–39,72–109, docs/reports/muc_15/analyze.py:21–47]

### Lệnh chạy từ thư mục gốc

Dùng Python 3.12 trong môi trường dự án có `psutil`. Bước ghép cần FFmpeg trong PATH hoặc `imageio-ffmpeg`. Chọn thư mục đầu ra mới. Để xuất ảnh biểu đồ và thử giao diện, cần Node.js, Playwright và Edge. Giữ máy cắm điện và hạn chế tác vụ nền trong khi đo.

```powershell
$out = 'artifacts/runs/muc_15'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
python docs/reports/muc_15/prepare.py --out $out
python docs/reports/muc_15/soak.py --out $out --skip 2
python docs/reports/muc_15/soak.py --out $out --skip 11
python docs/reports/muc_15/restart.py --out $out --skip 2
python docs/reports/muc_15/restart.py --out $out --skip 11
python docs/reports/muc_15/restart.py --out $out --skip 11 --probe-crop
python docs/reports/muc_15/restart.py --out $out --skip 11 --diagnostic
python docs/reports/muc_15/restart.py --out $out --skip 11 --diagnostic --probe-crop
python docs/reports/muc_15/analyze.py --out $out
python docs/reports/muc_15/build.py --out $out
node docs/reports/muc_15/test_report.cjs $out
python docs/reports/muc_15/verify.py $out
python -m pytest -q tests/ docs/reports/muc_14/test_stage14.py docs/reports/muc_15/test_soak.py
```

`verify.py` kiểm tra dữ liệu của lượt vừa chạy. Pytest mục 15 kiểm tra cách tính và các bảng đã lưu trong dự án. Gói ZIP đã giải nén có thể kiểm tra độc lập bằng `python verify.py .` từ thư mục gốc của gói. Tệp MP4 dài được cung cấp riêng để giữ gói báo cáo nhỏ. Đặt MP4 cùng thư mục với `input.json` nếu cần xác minh thêm mã băm video.
