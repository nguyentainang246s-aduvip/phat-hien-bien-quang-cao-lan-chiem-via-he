"""Check Word cells, sources, PDF pagination and recalculated results. Requires pypdf."""
from collections import Counter
import json
from pathlib import Path
from pypdf import PdfReader
from xml.etree import ElementTree as ET
from zipfile import ZipFile

here = Path(__file__).resolve().parent
file = here / "Bang_ket_qua_DATN_22_5.docx"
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
assert len(s["profiles"]) == 16 and len(s["reference_overlap"]) == 46
for k, v in s["profiles"].items():
    hist = Counter(r["eval_result"] for r in v["rows"])
    tp, fp, fn, tn = (hist[x] for x in ("TP","FP","FN","TN"))
    assert tp+fn == 44 and tn+sum(r["eval_result"]=="FP" and r["gt_label"]=="NORMAL" for r in v["rows"]) == 2
    assert tp+fp == sum(map(len, v["alerts"].values()))
    assert round(2*tp/(2*tp+fp+fn),4) == v["metrics"]["f1_score"]
    assert sum(r.get("first_alert_s") is not None for r in v["rows"]) == tp
assert [sum(int(r[j]) for r in tables[8]["data"][:-1]) for j in range(1,6)] == [44,40,1,4,2]
assert [sum(int(r[j]) for r in tables[9]["data"][:-1]) for j in range(1,6)] == [458,22,3540,175,41]
print(f"OK: {cells} cells, 14 tables and notes, 7 PDF pages, 16 profiles")
