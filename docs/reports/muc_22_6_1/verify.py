"""Check Word cells, sources, PDF pagination and recalculated results. Requires pypdf."""
from collections import Counter
import json
from pathlib import Path
from pypdf import PdfReader
from xml.etree import ElementTree as ET
from zipfile import ZipFile

here = Path(__file__).resolve().parent
file = here / "Bang_ket_qua_DATN_22_6_1.docx"
tables = json.loads((here/"tables.json").read_text("utf8"))
s = json.loads((here/"sweep.json").read_text("utf8"))
ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def content(el):
    return "".join(t.text or "" for t in el.iter(ns+"t"))


with ZipFile(file) as z:
    assert z.testzip() is None
    word = ET.fromstring(z.read("word/document.xml"))
    notes = ET.fromstring(z.read("word/footnotes.xml"))
    sources = {int(e.get(ns+"id")): content(e).strip() for e in notes}
    native = list(word.iter(ns+"tbl"))
    assert len(native) == len(tables) == len(list(word.iter(ns+"footnoteReference"))) == 14
    cells = 0
    for i, (t, data) in enumerate(zip(native, tables), 1):
        actual = [[content(c) for c in r.findall(ns+"tc")] for r in t.findall(ns+"tr")]
        assert actual == [data["columns"]]+data["data"], i
        assert sources[i] == data["source"]
        cells += sum(map(len, actual))

pages = [p.extract_text() for p in PdfReader(file.with_suffix(".pdf")).pages]
assert len(pages) == 7
for i, table in enumerate(tables):
    page = " ".join(pages[i//2].split())
    assert f"Bảng {i+1}. {table['title']}" in page, i+1
    for row in table["data"]:
        for v in row:
            if len(v) <= 16 and " " not in v:
                assert v in page.replace(" ", ""), (i,v)
assert len(s["profiles"]) == 16 and len(s["reference_overlap"]) == 45
for k, v in s["profiles"].items():
    hist = Counter(r["eval_result"] for r in v["rows"])
    tp, fp, fn, tn = (hist[x] for x in ("TP","FP","FN","TN"))
    assert tp+fn == 43 and tn+sum(r["eval_result"]=="FP" and r["gt_label"]=="NORMAL" for r in v["rows"]) == 2
    assert tp+fp == sum(map(len, v["alerts"].values()))
    assert round(2*tp/(2*tp+fp+fn),4) == v["metrics"]["f1_score"]
    assert sum(r.get("first_alert_s") is not None for r in v["rows"]) == tp
assert [sum(int(r[j]) for r in tables[8]["data"][:-1]) for j in range(1,6)] == [43,40,1,3,2]
assert [sum(int(r[j]) for r in tables[9]["data"][:-1]) for j in range(1,6)] == [458,22,3540,175,41]
print(f"OK: {cells} cells, 14 tables and notes, 7 PDF pages, 16 profiles")


from hashlib import sha256
import csv

root = here.parents[2]
evidence = root/"artifacts/evaluation/gt_v1_1"
with (evidence/"bytetrack/summary.csv").open(encoding="utf-8-sig", newline="") as f:
    for row, case in zip(tables[10]["data"], csv.DictReader(f), strict=True):
        assert row[1:6] == [case[k] for k in ("seen_for_baseline_fn","alerts","TP","FP","FN")]
        assert row[6] == f'{float(case["F1"])*100:.2f}'.replace(".", ",")
assert len(tables[13]["data"]) == 4
assert {row[0] for row in tables[13]["data"]} == {"V1_OBJ_6","V3_OBJ_16","V3_OBJ_17","Video 6, T11"}
sources = json.loads((here/"sources.json").read_text("utf8"))
for path, digest in sources["inputs"].items():
    assert sha256((root/path).read_bytes()).hexdigest() == digest, path
assert len(sources["frames"]) == 4
assert len(PdfReader(here/"Hinh_thuc_nghiem_22_6_1.pdf").pages) == 7
with ZipFile(here/"Hinh_thuc_nghiem_22_6_1.zip") as z:
    assert z.testzip() is None
    for dirname, n in (("png",7),("svg",7),("chi_tiet",4)):
        files = [p for p in z.namelist() if p.startswith(dirname+"/")]
        assert len(files) == n
        assert all(z.read(p) == (here/p).read_bytes() for p in files)
print("OK: 6 ByteTrack configurations, figure hashes, 7 PDF figures, 7 PNG, 7 SVG and 4 details")
