"""Publish a validation summary and a separate Pi detector-only archive."""
import csv
import json
import hashlib
import sys
import shutil
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
run = Path(sys.argv[1])
read = lambda p: json.loads(p.read_text("utf8"))
def check(cond):
    if not cond:
        raise ValueError("Inconsistent validation results")

def rows(p):
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

data = read(run/"audit/audit.json")
check(data["ready"] and not data["issues"])
scores = rows(run/"audit/valid.csv")
check(len(scores)==20 and all(r["passed"]=="True" for r in scores))
check([r for r in scores if r["group"]=="B"]==rows(HERE.parent/"muc_26_6_29/group_b/valid.csv"))
for r in scores:
    tp, fp, fn = [int(r[k]) for k in ("tp","fp","fn")]
    check(tp+fn == 598 and abs(float(r["f1"])-2*tp/(2*tp+fp+fn)) < 1e-12)
    check(int(r["small_gt"]) == 127 and int(r["negative_images"])==17)
for name,row in read(run/"replay.json")["results"].items():
    check(hashlib.sha256((run/(name+".json")).read_bytes()).hexdigest()==row["predictions_sha256"])
    check(all(v==0 for k,v in row["difference_cpu_minus_colab"].items() if k not in ("ap","ap50")))
    check(row["max_abs_delta"]<0.00001)
for path in ["audit/valid.csv","audit/training.csv","replay.json","sources.json"]:
    shutil.copyfile(run/path,HERE/Path(path).name)
html = (run/"audit/report.html").read_text("utf8")
for entry in data["runs"].values():
    prefix = str(Path(entry["sources"][0].split("!/")[0]).parent)
    html = html.replace(prefix+"\\","").replace(prefix+"/","")
note = """<section><h2>Điểm cần lưu ý khi đối chiếu SSDLite</h2>
<p>Chỉ so trực tiếp hai hàng nhóm A ở 320 px. SSDLite đạt F1 40,39% và tìm được 2/127 biển nhỏ.
YOLO26n đạt 65,42% và tìm được 34/127. Nhóm B dùng cấu hình huấn luyện và cỡ ảnh khác.</p>
<p>SSDLite đã chạy 100 epoch. Mốc dừng theo patience là 31, nhưng vòng lặp thiếu lệnh thoát.
Checkpoint tốt nhất ở epoch 6 trong cả hai khoảng. Không dùng thời gian huấn luyện làm căn cứ xếp hạng.</p>
<p>Đã chạy lại ONNX của hai lượt A trên CPU riêng. Số đếm trùng khớp. Xem <a href="replay.json">sai số AP</a>.
Chưa đo tốc độ trên Pi 4 và chưa đánh giá tập test.</p></section>"""
html=html.replace("</header>","</header>"+note,1).replace("Chưa chạy suy luận lại từ trọng số.","Bảng dưới đây dùng dự đoán đã lưu.")
check(note in html and "Users\\" not in html)
(HERE/"report.html").write_text(html,"utf8")
pack = run/"pack"
m = read(pack/"manifest.json")
check(len(m["models"])==6 and len(m["images"])==198)
check(m["audit_sha256"]==hashlib.sha256((run/"audit/audit.json").read_bytes()).hexdigest())
files = {k:pack/k for k in ["bench.py","runtime25.py","manifest.json"]}
files.update({f"images/{n}":pack/"images"/n for n in m["images"]})
files.update({f"models/{n}.onnx":pack/"models"/(n+".onnx") for n in m["models"]})
files.update({n:HERE/n for n in ("do_so_sanh.py","DO_ANH.txt")})
expected = dict(m["files"])
expected.update({"images/"+n:d for n,d in m["images"].items()})
expected.update({f"models/{n}.onnx":d["sha256"] for n,d in m["models"].items()})
out = HERE/"DO_ANH_V15.zip"
with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    sums = []
    for n,p in files.items():
        b = p.read_bytes()
        h = hashlib.sha256(b).hexdigest()
        check(expected.get(n,h)==h)
        sums.append(f"{h}  {n}\n")
        z.writestr("DO_ANH_V15/"+n,b)
    z.writestr("DO_ANH_V15/SHA256SUMS","".join(sums).encode())
with zipfile.ZipFile(out) as z:
    check(z.testzip() is None and len(z.namelist())==210)
    for s in sums:
        h,n=s.strip().split("  ",1)
        check(hashlib.sha256(z.read("DO_ANH_V15/"+n)).hexdigest()==h)
print("OK: 20 rows, 16 previous YOLO rows identical, both controls reproduced within tolerance, 210 ZIP entries.")
