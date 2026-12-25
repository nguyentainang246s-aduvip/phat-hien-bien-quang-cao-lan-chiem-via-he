"""Regenerate the standalone Colab notebook from locked local inputs (Python 3.11+)."""
import base64
import csv
import hashlib
import json
import textwrap
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
LOCK = HERE.parent/"muc_26_3"
NAME = "DATN_26_5_Doi_chung_320.ipynb"


def inputs():
    protocol = (LOCK/"protocol.yaml").read_bytes()
    spec = yaml.safe_load(protocol)
    lock = json.loads((LOCK/"lock.json").read_bytes())
    digest = lock["sha256"]["docs/reports/muc_26_3/protocol.yaml"]
    manifest = HERE.parent/"kiem_toan_v13_7/manifest.csv"
    if hashlib.sha256(protocol).hexdigest() != digest or hashlib.sha256(manifest.read_bytes()).hexdigest() != spec["dataset"]["manifest_sha256"]:
        raise ValueError("Sai mã băm giao thức hoặc manifest nguồn")
    with manifest.open(encoding="utf-8-sig") as f:
        sources = {r["filename"]:[r["source_id"],int(r["width"]),int(r["height"])]
                   for r in csv.DictReader(f) if r["split"]=="valid" and r["action"]=="keep"}
    if len(sources) != spec["dataset"]["counts"]["valid"][0]:
        raise ValueError("Thiếu ảnh valid")
    return base64.b64encode(protocol).decode(), dict(protocol_sha256=digest,sources=sources),spec["runtime"]


def build():
    encoded, meta, runtime = inputs()
    cells = []

    def add(kind, source):
        index = len(cells)
        cell = dict(cell_type=kind, id=f"datn26-{index:02d}", metadata={"id":f"datn26-{index:02d}"},
                    source=textwrap.dedent(source).strip().splitlines(keepends=True))
        if kind == "code":
            cell.update(execution_count=None,outputs=[])
        cells.append(cell)

    def md(s):
        add("markdown",s)

    def code(s):
        add("code",s)

    md("""
    # DATN20224083 · 26.5 | Đối chứng SSDLite và YOLO26n
    **Nhóm A · v14_final · 320 × 320 · chỉ dùng train và valid**

    1. Đưa tệp gốc `v14_final.zip` vào **Drive của tôi → DATN26**. Không giải nén.
    2. Chọn GPU trong Colab. Lần đầu giữ **KIEM_TRA** và chạy tất cả ô. Kiểm tra trọng số COCO theo SHA-256 rồi thử xuất ONNX với đầu phân loại chưa huấn luyện.
    3. Sau khi thấy **KIỂM TRA ĐẠT** và có GPU, chọn **HUAN_LUYEN** và **A_ssdlite**. Chạy lại từ ô 1. Làm tương tự cho YOLO26n (A_26n). **ALL** chạy tuần tự các mạng còn thiếu.
    4. Kết quả trong `DATN26/26_5/batch8` hoặc `batch4`. Thực hiện mỗi lần một phiên. Không mở hai phiên cùng thư mục.

    Đóng băng giao thức 26.3, seed 42. Ảnh RGB đệm 114, chỉ lật ngang khi train. SSDLite giữ lớp nền, lọc NMS nội bộ. Hai bộ phát hiện dùng chung cách chấm. Chưa đo Pi, chưa chọn mô hình. Không dùng checkpoint cũ của dự án.
    """)
    code('''
    #@title 1 • Chọn thao tác
    MODE = "KIEM_TRA" #@param ["KIEM_TRA","HUAN_LUYEN","CHAM_LAI","THU_LAI","TONG_HOP","BOOTSTRAP","DO_TRE"]
    MODEL = "A_ssdlite" #@param ["A_ssdlite","A_26n","ALL"]
    DRIVE_FOLDER = "DATN26" #@param {type:"string"}
    ''')
    md("""
    ## 2 · Drive và môi trường
    Bản cài dùng tiến trình Python riêng, kiểm tra đúng phiên bản trước khi làm việc. Có thể mất nhiều phút để tải thư viện. Nếu không có gói CUDA tương ứng, dừng và ghi nhận để lập phụ lục. Không thay phiên bản trong khi so sánh.
    """)
    code('''
    import base64, json, os, sys, subprocess, tempfile, venv, hashlib
    from pathlib import Path
    from google.colab import drive
    drive.mount("/content/drive")
    if sys.version_info < (3,11):
        raise RuntimeError("Cần Python 3.11 trở lên")
    if not DRIVE_FOLDER or Path(DRIVE_FOLDER).name != DRIVE_FOLDER or DRIVE_FOLDER in (".",".."):
        raise ValueError("Tên thư mục Drive không hợp lệ")
    ROOT = Path("/content/drive/MyDrive") / DRIVE_FOLDER / "26_5"
    if not (ROOT.parent/"v14_final.zip").is_file():
        raise FileNotFoundError(ROOT.parent/"v14_final.zip")
    WORK = Path(tempfile.mkdtemp(prefix="datn26_",dir="/content"))
    PY = Path("/content/datn26_env/bin/python")
    if not PY.exists() or subprocess.call([str(PY),"-m","pip","--version"]) != 0:
        try:
            venv.EnvBuilder(with_pip=True).create(PY.parents[1])
        except (OSError,subprocess.CalledProcessError):
            subprocess.run([sys.executable,"-m","pip","install","-q","virtualenv"],check=True)
            subprocess.run([sys.executable,"-m","virtualenv",str(PY.parents[1])],check=True)
    PACKAGES = ''' + repr(["torch=="+runtime["torch"], "torchvision=="+runtime["torchvision"],
                   "ultralytics=="+runtime["ultralytics"],"onnxruntime=="+runtime["onnxruntime_reference"],
                   "onnx==1.24.0","pycocotools==2.0.11","PyYAML>=6"]) + '''
    subprocess.run([str(PY),"-m","pip","install","-q",*PACKAGES],check=True)
    print("Đã cài môi trường", PY)
    ''')
    md("""
    ## 3 · Dữ liệu và mã chấm
    Các ô sau đã đóng gói giao thức và ánh xạ nhóm nguồn của 137 ảnh valid. Kiểm tra mã băm toàn ZIP rồi chỉ giải nén train và valid vào đĩa tạm. Tệp YAML dùng cho huấn luyện chỉ chứa hai tập này.
    """)
    code('(WORK/"protocol.yaml").write_bytes(base64.b64decode("'+encoded+'"))\n'
         '(WORK/"inputs.json").write_text('+repr(json.dumps(meta,sort_keys=True))+',"utf8")\n'
         'print("SHA-256 giao thức",hashlib.sha256((WORK/"protocol.yaml").read_bytes()).hexdigest())')
    # Reuse exactly the same metric functions as B. Only the bootstrap output filename changes.
    shared = (HERE.parent/"muc_26_4/scoring26.py").read_text("utf8")
    if shared.count("bootstrap_640_onnx.json")!=1:
        raise ValueError("Kiểm tra lại bộ chấm 26.4")
    shared=shared.replace("bootstrap_640_onnx.json","bootstrap_320_onnx.json")
    for module in ("scoring26.py","pairdata.py","control.py"):
        code('#@title Ghi '+module+' vào thư mục tạm\n(WORK/"'+module+'").write_text(r\'\'\''+
             (shared if module=="scoring26.py" else (HERE/module).read_text("utf8"))+"'''"+',"utf8")\nprint("OK")')
    code('''
    def job(action,key="ALL"):
        cwd = tempfile.mkdtemp(dir=WORK)
        env = dict(os.environ,YOLO_CONFIG_DIR=str(WORK/"settings"),PYTHONUTF8="1")
        env.pop("PYTHONPATH",None)
        cmd = [str(PY),"-u",str(WORK/"control.py"),action,key,str(WORK),str(ROOT)]
        subprocess.run(cmd,env=env,cwd=cwd,check=True)

    KEYS = ["A_ssdlite","A_26n"]
    job("prepare")
    ''')
    md("""
    ## 4 · Chạy tác vụ
    - **KIEM_TRA** tải hai bộ trọng số COCO và thử xuất ONNX CPU ở cỡ 320. Khi huấn luyện, từng mạng cũng qua phép thử này trước khi fit.
    - **HUAN_LUYEN** giữ checkpoint trên Drive. Sau khi fit xong, một tiến trình khác chấm PyTorch và ONNX CPU trên cùng 137 ảnh.
    - Nếu đã có `trained.json`, chạy lại **HUAN_LUYEN** sẽ tiếp tục phần chấm. Nếu fit bị ngắt giữa chừng, dùng **THU_LAI** với đúng một mã để lưu riêng lần dang dở rồi chạy từ COCO. Không dùng lại optimizer hoặc checkpoint dở.
    - **CHAM_LAI** dành cho bước chấm bị ngắt. Bỏ qua kết quả đã đủ. **TONG_HOP** chỉ kiểm tra và lập bảng.
    - **BOOTSTRAP** sau khi đủ hai mạng. Tính khoảng 95% cho chênh lệch AP và Recall nhỏ giữa hai bản ONNX 320, lấy lại 2.000 mẫu theo nhóm nguồn. Chạy lâu trên CPU, tự lưu mỗi 50 mẫu.
    - **DO_TRE** chạy xen kẽ hai mô hình bằng ONNX Runtime CPU trên cùng máy, 10 lượt làm nóng mỗi mạng. Ghi trung vị, P95 và số đo từng ảnh. Chỉ tính thời gian gọi mô hình, không suy diễn tốc độ Pi 4.
    - Khi hết VRAM ở batch 8, lần kế tiếp chọn **HUAN_LUYEN → ALL** để chạy lại cả nhóm với batch và nbs bằng 4. Khi batch 4 cũng lỗi, dừng thử nghiệm.
    """)
    code('''
    def execute(mode, model):
        if model not in KEYS+["ALL"] or mode not in ("KIEM_TRA","HUAN_LUYEN","CHAM_LAI","THU_LAI","TONG_HOP","BOOTSTRAP","DO_TRE"):
            raise ValueError("Sai lựa chọn")
        if mode=="THU_LAI" and model=="ALL":
            raise ValueError("Chỉ thử lại một mã đã bị ngắt")
        if mode=="KIEM_TRA":
            for key in KEYS:
                job("probe", key)
            print("KIỂM TRA ĐẠT • thử ONNX CPU. Cần CUDA để huấn luyện.")
            return
        group = ROOT/("batch4" if (ROOT/"batch8/OOM.json").exists() else "batch8")
        if mode not in ("TONG_HOP","BOOTSTRAP","DO_TRE"):
            for key in KEYS if model=="ALL" else [model]:
                folder = group/key
                if (folder/"complete.json").exists():
                    print("Giữ nguyên",key)
                    continue
                if mode=="THU_LAI":
                    job("probe",key)
                    job("retry",key)
                elif mode=="HUAN_LUYEN" and not (folder/"trained.json").exists():
                    if folder.exists():
                        raise RuntimeError(key+" còn dang dở. Xem lỗi trên Drive trước khi chọn THU_LAI.")
                    job("probe",key)
                    job("train",key)
                job("eval",key)
        job({"BOOTSTRAP":"bootstrap","DO_TRE":"timing"}.get(mode,"report"))
        if (group/"valid.csv").exists():
            import pandas as pd
            from IPython.display import display
            display(pd.read_csv(group/"valid.csv"))

    execute(MODE, MODEL)
    ''')
    md("""
    ## 5 · Đọc kết quả
    Mỗi mạng có 2 dòng trong `valid.csv`. **ap** là AP50–95 COCOeval. **small_recall** dùng cùng 89 biển nhỏ. **negative_fp_images** đếm trên 9 ảnh âm. **passed** chỉ xác nhận mức sai lệch khi chuyển ONNX ở cỡ tương ứng. Cả hai mạng phải được kiểm tra độc lập. Ô trống biểu thị mẫu số bằng 0.

    Tệp best.pt của SSDLite chứa state_dict Torchvision. Không nạp bằng YOLO. Hai loại checkpoint chỉ dành cho đúng kiến trúc của mình.\n\n    Đồ thị huấn luyện nằm trong thư mục tên mô hình cùng `results.csv`. Mở `complete.json` để tìm thư mục `eval_…` có ONNX, dự đoán, GT và `metrics.json`. Không lấy AP nội bộ của trainer để thay cho số chấm chung.
    """)
    return dict(nbformat=4,nbformat_minor=5,metadata=dict(accelerator="GPU",
                kernelspec=dict(display_name="Python 3",language="python",name="python3"),
                colab=dict(name=NAME,provenance=[])),cells=cells)


if __name__=="__main__":
    (HERE/NAME).write_bytes((json.dumps(build(),indent=1,ensure_ascii=False)+"\n").encode())



