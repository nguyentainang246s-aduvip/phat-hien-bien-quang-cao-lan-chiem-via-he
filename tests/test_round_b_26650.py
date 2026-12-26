from pathlib import Path
import pytest


@pytest.fixture
def scoring(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'docs/reports/muc_26_6_50'))
    import score50
    return score50


def test_micro_counts_and_empty(scoring):
    base = scoring.score_row('one', 'v3', [1,0,0,0], 1, 10)
    other = scoring.score_row('two', 'v3', [1,0,3,0], 1, 10)
    empty = scoring.score_row('empty', 'v3', [0,0,0,0], 0, 10)
    assert empty['recall'] is None
    merged = scoring.pool('total', [base, other, empty])
    assert (merged['tp'],merged['tn'],merged['seconds'],merged['recall']) == (2,0,30,0.4)


def test_cannot_mix_gates_or_count_same_scene_twice(scoring):
    first = scoring.score_row('one', 'v3', [2,0,0,0], 2, 10)
    for bad in (first, dict(first, scene='two', gate='0.5')):
        with pytest.raises(ValueError):
            scoring.pool('total', [first, bad])
