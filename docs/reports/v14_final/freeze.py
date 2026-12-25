"""Freeze the approved review snapshot or verify its final copy."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import sys
import zipfile
from datetime import datetime, timezone

D = Path(__file__).resolve().parent
AUDIT = D.parent / "kiem_toan_v13_7"
DATA = D.parents[2] / "data/datasets"
NAME = "v14_final"
FINAL = DATA / NAME
ARCHIVE = DATA / (NAME + ".zip")
EXPECTED = "b572ae30653ba5dc8fc1210347f74448b2d3317d45837023c4debfb433ffc69d"


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def records(name):
    with (AUDIT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def review():
    page = (AUDIT / "review.html").read_text("utf8")
    raw = page.split("const data=", 1)[1].split(",el=x=>", 1)[0]
    rows = json.loads(raw)
    manifest = records("manifest.csv")
    assert len(rows) == len(manifest) == 2566
    n = 0
    scope = []
    with zipfile.ZipFile(ARCHIVE) as z:
        for i, (r, m) in enumerate(zip(rows, manifest)):
            assert (r["id"], r["s"], r["n"], r["status"]) == (
                int(m["id"]), m["split"], m["filename"], m["action"])
            assert i == r["id"]
            if m["action"] != "keep":
                assert r["new"] is None
                continue
            n += 1
            if r["flag"] == "scope":
                scope.append(i)
            lab = r["s"] + "/labels/" + Path(r["n"]).stem + ".txt"
            payload = z.read(lab)
            assert hashlib.sha256(payload).hexdigest() == m["new_label_sha256"]
            labels = [list(map(float, line.split())) for line in payload.decode().splitlines()]
            assert len(labels) == len(r["new"]) == int(m["new_n"])
            for label, shown in zip(labels, r["new"]):
                assert len(label) == 5 and label[0] == 0 and len(shown) == 4
                assert all(abs(a-b) < 1e-9 for a,b in zip(label[1:], shown))
    assert n == 1320
    assert scope == sorted(int(r["id"]) for r in records("review_notes.csv") if r["decision"] == "scope")
    assert len(scope) == 20
    print("PASS approved images", n, "including priority IDs", scope, flush=True)
    return scope, hashlib.sha256(raw.encode()).hexdigest()


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    sys.path.insert(1, str(AUDIT))
    import verify
    if sys.argv[1:] == ["--freeze"]:
        src = DATA / "v14_final_candidate.zip"
        assert digest(src) == EXPECTED
        if FINAL.exists() or (D / "approval.json").exists():
            raise FileExistsError("Release already exists")
        if not ARCHIVE.exists():
            with src.open("rb") as f, ARCHIVE.open("xb") as dst:
                shutil.copyfileobj(f, dst)
        assert digest(ARCHIVE) == EXPECTED
        scope, view_hash = review()
        from prepare_colab import prepare
        yaml = prepare(DATA)
        assert Path(yaml) == FINAL / "data.yaml"
    elif not sys.argv[1:]:
        assert digest(ARCHIVE) == EXPECTED
        scope, view_hash = review()
    else:
        raise ValueError("Use --freeze once, or no arguments to verify")
    verify.T = FINAL
    result = {}
    verify.save = lambda path, data: result.update(data)
    verify.main()
    assert result["zip_sha256"] == EXPECTED
    snap = dict(dataset=NAME, decision="approved_as_displayed", pending=0,
                priority_ids_approved=scope, additional_model_proposals_applied=0,
                review_data_sha256=view_hash, manifest_sha256=digest(AUDIT / "manifest.csv"),
                zip_sha256=EXPECTED, splits=result["splits"])
    if sys.argv[1:]:
        with (D / "approval.json").open("x", encoding="utf8") as f:
            json.dump(dict(snap, frozen_at_utc=datetime.now(timezone.utc).isoformat()), f, indent=2)
    else:
        saved = json.loads((D / "approval.json").read_text("utf8"))
        assert all(saved[k] == v for k, v in snap.items())
    (D / "verified.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print("PASS v14_final")

if __name__ == "__main__":
    main()

