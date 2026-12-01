# Benchmark Baseline Trên Máy Hiện Tại (`models/best.pt` & `models/best.onnx`)

> **Phạm vi:** Đây là kết quả benchmark trên máy tính hiện tại dùng để phát triển/thử nghiệm, **KHÔNG phải kết quả trên thiết bị biên**.

## Điều kiện đo & Cấu hình máy
- **Thời điểm đo:** 2026-11-11 21:45:14
- **Hệ điều hành:** Windows-11-10.0.26200-SP0
- **CPU:** Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz (4 nhân vật lý / 8 luồng logic, `torch_num_threads=4`)
- **RAM:** 15.84 GB
- **Python / PyTorch / ONNX Runtime / Ultralytics:** `3.12.10` / `2.14.0+cpu` / `1.30.0` / `8.4.152`
- **Video kiểm thử chung:** `data/videos/videotesst2.mp4` (1280×720, 24.0 FPS, 240 frames)
- **ROI Config:** `configs/roi_videotesst2.json`
- **Giao thức đo:** Warm-up **15 frames** trước mỗi lượt, lặp **3 lần độc lập/cấu hình**, đo trọn 240 frames, tắt sleep (`sync_playback=False`), `conf=0.25`, `iou=0.5`.

## Bảng 1. Độ trễ suy luận thuần Detector & Tốc độ AI khi `frame_skip=0`

| Model & Backend | `imgsz` | Size (MB) | Pre / Infer / Post (ms) | AI E2E Mean ± Std (ms) | p50 / p95 (ms) | Pure AI FPS (`skip=0`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `models/best.onnx` (ONNX Runtime CPUExecutionProvider) | 640 | 12.87 | 3.29 / 31.3 / 1.32 | **36.47 ± 1.49** | 34.08 / 45.2 | **27.45 ± 1.1** |
| `models/best.onnx` (ONNX Runtime CPUExecutionProvider) | 960 | 12.87 | 8.1 / 84.71 / 1.84 | **95.35 ± 2.98** | 89.67 / 126.44 | **10.49 ± 0.33** |
| `models/best.pt` (PyTorch CPU) | 640 | 6.64 | 2.48 / 60.49 / 1.21 | **64.87 ± 25.41** | 48.65 / 105.95 | **16.88 ± 5.64** |
| `models/best.pt` (PyTorch CPU) | 960 | 6.64 | 7.03 / 96.87 / 1.32 | **105.98 ± 33.94** | 85.53 / 181.43 | **10.01 ± 2.71** |

## Bảng 2. Pipeline Đầy đủ khi `frame_skip=0` vs `frame_skip=2` (AI + ByteTrack + Anti-Flicker + Spatial + Motion + Temporal)

| Model | `imgsz` | Chế độ | Frame có AI (`Mean ± Std` ms) | p50 / p95 AI Frame (ms) | Frame skip (ms) | **Pipeline FPS** (`Mean ± Std`) | Tần suất AI thực (Hz) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `models/best.onnx` | 640 | `frame_skip=0` | 49.2 ± 3.74 | 45.06 / 69.39 | 0.0 | **20.41 ± 1.62** | 20.41 Hz |
| `models/best.onnx` | 640 | `frame_skip=2` | 59.48 ± 8.0 | 52.08 / 98.47 | 2.85 | **46.57 ± 6.17** | 15.52 Hz |
| `models/best.onnx` | 960 | `frame_skip=0` | 111.97 ± 3.97 | 102.91 / 173.71 | 0.0 | **8.94 ± 0.32** | 8.94 Hz |
| `models/best.onnx` | 960 | `frame_skip=2` | 128.12 ± 12.05 | 110.5 / 236.37 | 2.94 | **22.51 ± 1.95** | 7.5 Hz |
| `models/best.pt` | 640 | `frame_skip=0` | 55.07 ± 2.36 | 51.49 / 70.86 | 0.0 | **18.18 ± 0.8** | 18.18 Hz |
| `models/best.pt` | 640 | `frame_skip=2` | 55.15 ± 0.86 | 51.94 / 75.7 | 2.6 | **49.7 ± 0.74** | 16.57 Hz |
| `models/best.pt` | 960 | `frame_skip=0` | 122.48 ± 5.97 | 114.43 / 164.82 | 0.0 | **8.18 ± 0.39** | 8.18 Hz |
| `models/best.pt` | 960 | `frame_skip=2` | 117.03 ± 5.95 | 110.01 / 154.64 | 2.61 | **24.58 ± 1.17** | 8.19 Hz |
