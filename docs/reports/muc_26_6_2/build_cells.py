"""Generate one-cell launchers from the exact 26.5 notebook, without changing the locked runner."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "muc_26_5/DATN_26_5_Doi_chung_320.ipynb"
SHA = "66dd09f86f3dab81d9f1283202f9752c1acbb2ec6324ae02743b23d22e3b3fa2"
MODELS = {"A_ssdlite":"SSDLite320", "A_26n":"YOLO26n_320"}

ONE = '''
# ----- Điều phối riêng một mô hình -----
import csv


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def summary(folder, key, batch):
    # Never publish a partial group spreadsheet from an individual worker.
    stamp = read_json(folder/"run.json")
    check(stamp["run"] == key and stamp["batch"] == batch and stamp["split"]=="valid",
          "Sai mã mô hình, batch hoặc tập dữ liệu")
    files = ("inputs.json","control.py","pairdata.py","scoring26.py","protocol.yaml")
    check(stamp["files"] == {name:digest(WORK/name) for name in files}, "Phiên bản khác 26.5")
    link = read_json(folder/"complete.json")
    out = folder/link["directory"]
    check(out.parent == folder and out.name.startswith("eval_"), "Sai thư mục đánh giá")
    check(digest(out/"metrics.json")==link["sha256"], "Sai mã băm metrics.json")
    results = read_json(out/"metrics.json")
    check(results["run"] == key and results["split"]=="valid"
          and set(results["valid"])=={"320"}, "Thiếu kết quả valid")
    trained = read_json(folder/"trained.json")
    check(digest(folder/key/"weights/best.pt")==trained["best_sha256"]==results["best_sha256"],
          "Sai mã băm best.pt")
    check("best.onnx" in results["hashes"], "Thiếu mã băm ONNX")
    for name, expected in results["hashes"].items():
        check(Path(name).name==name and digest(out/name)==expected, "Sai mã băm " + name)
    rows = []
    for size in ("320",):
        pair = results["valid"][size]
        for backend in ("pt","onnx"):
            rows.append(dict(run=key, size=size, backend=backend, **pair[backend], **pair["conversion"]))
    path = folder/("valid_"+key+".csv")
    tmp = path.with_suffix(".part")
    with tmp.open("w",newline="",encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)
    print("HOÀN TẤT", key, "• batch", batch, "• 2 dòng valid")
    print("Kết quả:",path)
    print("Mô hình:",out/"best.onnx")
    if not all(x["passed"] for x in rows):
        print("CẢNH BÁO • Sai lệch sau chuyển đổi vượt ngưỡng 26.3.")
    from IPython.display import display
    import pandas as pd
    display(pd.DataFrame(rows))


def run_one(key, mode):
    check(key == MODEL and key in KEYS, "Chỉ chạy một mô hình")
    check(mode in ("HUAN_LUYEN","RESUME","KIEM_TRA","THU_LAI"), "Sai MODE")
    batch = 4 if (ROOT/"batch8/OOM.json").exists() else 8
    folder = ROOT/f"batch{batch}"/key
    def ensure_batch():
        check(not (ROOT/"batch4/OOM.json").exists(), "Batch 4 đã hết VRAM, dừng nhóm.")
        check(batch==4 or not (ROOT/"batch8/OOM.json").exists(),
              "Nhóm batch 8 đã hết VRAM. Không gộp hai batch. Cần chạy cả nhóm ở batch 4.")
    def call(action):
        ensure_batch()
        print("BẮT ĐẦU",action,key,flush=True)
        job(action,key)
        ensure_batch()
    ensure_batch()
    print("Mô hình",key,"• batch",batch,"•",mode)
    if mode=="KIEM_TRA":
        call("probe")
        print("ĐẠT kiểm tra CPU",key,"• Chưa train. Cần CUDA để huấn luyện.")
        return
    if not (folder/"complete.json").exists():
        if not (folder/"trained.json").exists():
            existed=folder.exists()
            if mode in ("THU_LAI","RESUME") and not existed:
                raise RuntimeError("Không có lượt dở trong nhóm batch hiện tại.")
            resume=mode=="RESUME" or (mode=="HUAN_LUYEN" and (folder/"resume").exists())
            if existed and not resume and mode!="THU_LAI":
                raise RuntimeError("Thiếu bản lưu mới. RESUME có thể kiểm tra YOLO cũ. SSDLite 26.5 thiếu optimizer, cần THU_LAI khi phiên đã dừng.")
            print("Kiểm tra GPU",key,flush=True)
            gpu=subprocess.run([str(PY),"-c","import torch,sys;sys.exit(0 if torch.cuda.is_available() else 1)"])
            if getattr(gpu,"returncode",0):
                raise RuntimeError("Chưa có GPU CUDA. Chọn Runtime → Change runtime type → GPU.")
            if resume:
                print("Kiểm tra checkpoint, không khởi tạo lại",key,flush=True)
                call("resume")
            else:
                call("probe")
                call("retry" if mode=="THU_LAI" else "train")
        else:
            print("Đã train xong. Tiếp tục xuất ONNX và chấm valid.")
        call("eval")
    else:
        print("Giữ nguyên mô hình đã xong và kiểm tra lại tệp.")
    ensure_batch()
    summary(folder,key,batch)


run_one(MODEL, MODE)
'''


def build():
    data=SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA:
        raise RuntimeError("Bản gốc 26.5 đã thay đổi, cần kiểm tra lại mã.")
    full=json.loads(data)
    def source(i):
        return "".join(full["cells"][i]["source"])
    common="\n\n".join(source(i).removeprefix("#@title Ghi scoring26.py vào thư mục tạm\n")
                       .removeprefix("#@title Ghi control.py vào thư mục tạm\n")
                       .removeprefix("#@title Ghi pairdata.py vào thư mục tạm\n")
                       for i in (3,5,6,7,8,9))
    worker=(HERE/"resume_a.py").read_text("utf8")
    common=common.replace('subprocess.run([str(PY),"-m","pip","install"',
                          'print("Đang cài môi trường 26.5…",flush=True)\nsubprocess.run([str(PY),"-m","pip","install"')
    common=common.replace('job("prepare")','print("Đang kiểm tra ZIP và dữ liệu nhóm A…",flush=True)\njob("prepare")')
    common=common.replace("def job(", '(WORK/"resume_a.py").write_text('+repr(worker)+',"utf8")\n\ndef job(')
    common=common.replace('str(WORK/"control.py"),action','str(WORK/"resume_a.py"),action')
    # Forward child logs to the notebook (Colab can hide inherited stdout).
    common=common.replace('subprocess.run(cmd,env=env,cwd=cwd,check=True)', """with subprocess.Popen(cmd,env=env,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,encoding='utf8',errors='replace',bufsize=1) as child:
        try:
            for line in child.stdout:
                print(line,end='',flush=True)
            if child.wait():
                raise RuntimeError(f"{action} {key} gặp lỗi. Xem thông báo phía trên.")
        except BaseException:
            if child.poll() is None:
                child.terminate()
            raise""")
    bundle={}
    for key,name in MODELS.items():
        entry=f'''#@title 26.6.2 • {name} • 320 px • chỉ chạy một mô hình
MODE = "HUAN_LUYEN" #@param ["HUAN_LUYEN", "RESUME", "KIEM_TRA", "THU_LAI"]
DRIVE_FOLDER = "DATN26" #@param {{type:"string"}}
MODEL = "{key}"
# Tệp đầu vào trên Drive của tôi: DATN26/v14_final.zip
# HUAN_LUYEN tự tiếp tục bản mới. RESUME chỉ khi có checkpoint đầy đủ.\n# THU_LAI chỉ dùng khi đã xác nhận lượt trước bị ngắt, sẽ huấn luyện từ đầu.
print("DATN20224083", MODEL, MODE)
'''
        code=entry+"\n"+common+"\n"+ONE
        compile(code,name,"exec")
        meta=dict(full["metadata"],colab=dict(name=name+".ipynb",provenance=[]))
        notebook=dict(nbformat=4,nbformat_minor=5,metadata=meta,cells=[
            dict(cell_type="code",id=key,metadata=dict(id=key),execution_count=None,
                 outputs=[],source=code.splitlines(keepends=True))])
        (HERE/(name+".txt")).write_bytes(code.encode())
        (HERE/(name+".ipynb")).write_bytes((json.dumps(notebook,ensure_ascii=False,indent=1)+"\n").encode())
        bundle[name]=code
    html=(HERE/"copy_template.html.in").read_text("utf8")
    (HERE/"COPY_2_CELLS.html").write_bytes(html.replace("__CELLS__",json.dumps(bundle,ensure_ascii=False)
                                                  .replace("<","\\u003c")).encode())


if __name__=="__main__":
    build()

