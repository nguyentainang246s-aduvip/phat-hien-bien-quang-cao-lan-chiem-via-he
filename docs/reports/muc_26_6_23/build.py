"""Build standalone Colab cells. No remote code, notebook state or extra upload."""
import hashlib
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ["protocol.json","train23.py","pairdata.py","scoring26.py"]
TITLE = "DATN_26_6_23"


def cell(key):
    bundle = "SOURCES = {\n"
    for filename in FILES:
        value = (HERE/filename).read_text("utf8").rstrip()+"\n"
        if "'''" in value:
            raise ValueError(filename)
        bundle += f"{filename!r}: r'''" + value + "''',\n"
    template = (HERE/"colab.py.in").read_text("utf8")
    return template.replace("__MODEL__",key).replace("__FILES__",bundle+"}").strip()+"\n"


def notebook(items):
    cells = [dict(cell_type="markdown",id="guide23",metadata={},source=[
        "# 26.6.23 · Huấn luyện trên v15_1_final\n",
        "**Chọn GPU T4. Chỉ chạy một ô theo tên mô hình. Tránh Run all.**\n\n",
        "Đặt nguyên tệp v15_1_final_fit.zip vào MyDrive/DATN26/. "
        "Theo dõi DATN26/26_6_23/ theo tên mô hình trên Drive. "
        "Chạy lại cùng ô sau khi phiên cũ đã dừng. Bảng results.csv cập nhật sau khi lưu xong một epoch."])]
    for key, source in items:
        cells.append(dict(cell_type="code", id=key, metadata={"id":key}, execution_count=None,
                          outputs=[],source=source.splitlines(keepends=True)))
    obj = dict(nbformat=4,nbformat_minor=5,cells=cells,
               metadata=dict(accelerator="GPU",colab={"gpuType":"T4"},
                             kernelspec=dict(name="python3",display_name="Python 3")))
    return json.dumps(obj, ensure_ascii=False, indent=1)+"\n"


def build():
    p = json.loads((HERE/"protocol.json").read_text("utf8"))
    codes = {r["id"]:cell(r["id"]) for r in p["runs"]}
    out = HERE/"cells"
    out.mkdir(exist_ok=True)
    for k,s in codes.items():
        compile(s,k,"exec")
        (out/f"{k}.txt").write_text(s, "utf8",newline="\n")
    (HERE/(TITLE+".ipynb")).write_text(notebook(codes.items()),"utf8",newline="\n")
    page = (HERE/"template.html").read_text("utf8")
    src = json.dumps(codes,ensure_ascii=False).replace("</",r"<\/")
    (HERE/"copy.html").write_text(page.replace("__DATA__",src),"utf8",newline="\n")
    with zipfile.ZipFile(HERE/(TITLE+".zip"),"w") as z:
        for k,s in codes.items():
            item=zipfile.ZipInfo(k+".ipynb")
            z.writestr(item, notebook([(k,s)]).encode(),compress_type=zipfile.ZIP_DEFLATED)
    files = [*FILES,"colab.py.in","template.html","build.py","smoke.py","verify.py",
             TITLE+".ipynb", TITLE+".zip","copy.html",*[f"cells/{k}.txt" for k in codes]]
    (HERE/"SHA256SUMS").write_text("".join(
        hashlib.sha256((HERE/f).read_bytes()).hexdigest()+"  "+f+"\n" for f in files),"utf8",newline="\n")


if __name__ == "__main__":
    build()
