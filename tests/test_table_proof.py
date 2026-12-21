"""Offline checks for the defense report. Corrupt temporary copies only."""
import json
import shutil
from zipfile import ZipFile

import pytest
from scripts.table_proof.audit import ROOT, TABLES, WORD, SWEEP, OFFICIAL, audit, read_json
from scripts.table_proof.render import render


@pytest.fixture
def copy_root(tmp_path):
    for name in read_json(ROOT/"scripts/table_proof/inputs.json"):
        dst = tmp_path/name
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT/name, dst)
    return tmp_path


def change(path, mutate):
    data = read_json(path)
    mutate(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_recompute_and_compare_all_tables():
    results = audit(ROOT)
    assert len(results) == 14
    assert all(not t["errors"] for t in results), [(t["n"],t["errors"]) for t in results if t["errors"]]
    assert not any(t["warnings"] for t in results)
    assert sum(t["cells"] for t in results) == 621
    assert results[3]["computed"][-1][2] == "95,24"
    assert len(results[3]["objects"]) == 46
    assert len(results[13]["objects"]) == 4


def test_catches_edited_table_and_escapes_html(copy_root):
    change(copy_root/TABLES, lambda ts: ts[3]["data"][0].__setitem__(2,"<script>bad()</script>"))
    results = audit(copy_root)
    assert results[3]["errors"] and not results[0]["errors"]
    assert results[0]["warnings"] and results[3]["warnings"]
    assert results[3]["computed"][0][2] == "97,56"
    assert "<script>bad()" not in render(results, copy_root, copy_root/"demo.html", 4)


def test_wrong_score_in_word(copy_root):
    target = copy_root / WORD
    with ZipFile(target) as f:
        files = {p:f.read(p) for p in f.namelist()}
    files["word/document.xml"] = files["word/document.xml"].replace(b"97,56", b"99,99")
    with ZipFile(target,"w") as f:
        for k,v in files.items():
            f.writestr(k,v)
    results = audit(copy_root)
    assert any("99,99" in msg and "Word" in msg for msg in results[3]["errors"])


@pytest.mark.parametrize("corruption", ["missing","malformed","duplicate","wrong_version","hash_only"])
def test_source_failures_remain_visible(copy_root, corruption):
    file = copy_root / OFFICIAL
    if corruption == "missing":
        file.unlink()
    if corruption == "malformed":
        file.write_text("{", encoding="utf8")
    if corruption == "duplicate":
        def duplicate(r):
            rows = r["metrics_version_b_official"]["item_evaluations"]
            rows[0]=rows[1]
        change(file, duplicate)
    if corruption == "wrong_version":
        change(file, lambda r:r["metadata"].update(ground_truth_version="1.0"))
    if corruption == "hash_only":
        file.write_bytes(file.read_bytes()+b" ")
    results = audit(copy_root)
    assert results[3]["errors"] and results[8]["errors"]
    assert not results[0]["errors"]


def test_changed_time_is_recomputed_from_alerts(copy_root):
    def edit(s):
        for events in s["profiles"]["base"]["alerts"].values():
            for event in events:
                event["frame"] += 3
    change(copy_root/SWEEP,edit)
    t = audit(copy_root)[5]
    assert t["errors"] and t["computed"][3][-2] == "3,125"


def test_revised_export_detected(copy_root):
    from scripts.table_proof.audit import EXPORT
    change(copy_root/EXPORT,lambda gt:gt["ground_truth_items"][0].update(ground_truth_label="NORMAL"))
    result = audit(copy_root)
    assert any("bản duyệt số 87" in msg for msg in result[3]["errors"])
    assert not result[11]["errors"]
