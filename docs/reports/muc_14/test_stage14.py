"""Kiểm tra cách đếm và liên kết dữ liệu độc lập với kết quả của mô hình."""
from collections import Counter
from pathlib import Path
import json

import pytest
from evaluate import counts, rows

HERE = Path(__file__).resolve().parent


def test_repeat_cannot_replace_another_target():
    targets = [dict(ref=k, group="inside") for k in ("a","b")]
    score = counts(targets,[dict(ref="a"),dict(ref="a")])
    assert (score["tp"],score["repeats"],score["missed"]) == (1,1,["b"])


def test_false_review_unmatched_are_distinct():
    targets = [dict(ref=k, group=k) for k in ("review","outside","moving")]
    score = counts(targets,[dict(ref=k) for k in ("moving","outside","review","UNMATCHED")])
    assert score == dict(tp=0,missed=[],fp=2,repeats=0,review=1,unmatched=1)


def test_reject_duplicate_keys():
    with pytest.raises(AssertionError):
        counts([dict(ref="a",group="inside")]*2,[])


@pytest.mark.parametrize("mode", ["A","B"])
def test_exported_evidence_joins(mode):
    events = [r for r in rows(HERE/"alerts.csv") if r["mode"] == mode]
    files = [r for r in rows(HERE/"evidence.csv") if r["mode"] == mode]
    targets = [r for r in rows(HERE/"signs.csv") if r["mode"] == mode]
    result = json.loads((HERE/"summary.json").read_text(encoding="utf8"))["modes"][mode]
    assert len(targets) == 29 and len({t["ref"] for t in targets}) == 29
    assert len({e["db_id"] for e in events}) == len(events) == result["alerts"]
    assert len({f["path"] for f in files}) == len(files) == 3*len(events)
    for e in events:
        layers = [f["layer"] for f in files if all(f[k]==e[k] for k in ("db_id","frame","ref"))]
        assert sorted(layers) == ["crops","raw","records"]
    assert Counter(t["group"] for t in targets) == result["groups"]
    assert all(result[k]==v for k,v in counts(targets,events).items())


def test_web_repeat_and_audit():
    result = json.loads((HERE/"dashboard.json").read_text(encoding="utf8"))
    assert [d["scene"] for d in result["clips"]] == list(range(1,8))
    assert sum(d["mjpeg_frames"] for d in result["clips"]) == 1872
    assert result["clips"][0]["snapshots"][1]["dup_skipped_count"] == 4
    assert Counter(e["ref"] for e in result["web_records"]) == Counter(
        e["ref"] for e in rows(HERE/"alerts.csv") if e["mode"]=="B")
    assert result["audit_status_updates"] == sum(d["http"]==200 for d in result["decisions"]) == 4
    assert result["changed_copy"] == "HASH_MISMATCH_TAMPERED"
