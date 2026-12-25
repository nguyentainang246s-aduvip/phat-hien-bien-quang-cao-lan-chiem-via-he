"""Recheck test evidence on the workstation where monitor39.py ran (Python 3.12)."""
import csv
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = (ROOT / "artifacts/runs/sweep_26_6_39").resolve()


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def verify():
    if not __debug__ or Path.cwd() != ROOT:
        raise RuntimeError("Run from repository root without -O")
    for path, expected in read(HERE / "inputs.json").items():
        assert digest(ROOT / path) == expected, path
    cases = read(HERE.parent / "muc_26_6_37/inputs.json")["cases"]
    for case in cases.values():
        for key, checksum in (("video", "sha"), ("roi", "roi_sha")):
            assert digest(ROOT / case[key]) == case[checksum]
    runs = rows(HERE / "monitor.csv")
    profiles = {(mode, hz) for mode in ("base", "roi640") for hz in ("2", "8")}
    assert len(runs) == len({r["path"] for r in runs}) == 52
    assert {(r["mode"], r["hz"], r["scene"]) for r in runs} == {
        (mode, hz, name) for mode, hz in profiles for name in cases}
    total = 0
    for run in runs:
        folder = (ROOT / run["path"]).resolve()
        db = folder / "isolated.db"
        assert folder.is_relative_to(WORK) and digest(db) == run["db_sha256"]
        assert int(run["frames"]) == cases[run["scene"]]["frames"] * int(run["hz"]) // 24
        with closing(sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            items = conn.execute("SELECT * FROM violations ORDER BY id").fetchall()
        assert len(items) == int(run["records"]) and len(items) * 3 == int(run["jpeg"])
        for item in items:
            assert item["status"] == "pending"
            for column, key in (("raw","raw"), ("crop","crop"), ("full","evidence")):
                image = Path(item[column+"_image_path"]).resolve()
                assert image.is_relative_to(folder) and digest(image) == item[key+"_sha256"]
        total += len(items)
    print(f"PASS {len(runs)} runs, {total} SQLite records, {3*total} JPEG checksums")
    scores = rows(HERE / "scores.csv")
    assert len(scores) == 4 and {(r["mode"], r["hz"]) for r in scores} == profiles
    for score in scores:
        group = [r for r in runs if r["mode"] == score["mode"] and r["hz"] == score["hz"]]
        tp, fp, fn, tn = [int(score[k]) for k in ("true_positives", "false_positives", "false_negatives", "true_negatives")]
        enabled = score["mode"] == "roi640"
        assert tp + fn == 43 and fp == 0 and tn == 2 and float(score["precision"]) == 1
        assert float(score["f1_score"]) == 2*tp/(2*tp+fp+fn) and float(score["recall"]) == tp/43
        assert sum(int(r["records"]) for r in group if r["role"] == "gt") == tp + fp
        assert sum(int(r["records"]) for r in group if r["role"] == "regression") == 15
        assert sum(int(r["extra"]) for r in group) == (9 if enabled else 0)
        assert sum(int(r["assisted"]) for r in group) == tp - 38
        print(score["mode"], score["hz"], "Hz", tp, "TP", fp, "FP", fn, "FN", tn, "TN")
    web = read(HERE/"dashboard.json")
    assert [(r["enabled"], r["jpeg"], r["calls"], r["alerts"], r["saved"]) for r in web] == [
        (True, 240, 2, 5, 0), (False, 240, 0, 4, 0)]
    print("PASS dashboard MJPEG, 480 frames, 0 writes")


if __name__ == "__main__":
    verify()