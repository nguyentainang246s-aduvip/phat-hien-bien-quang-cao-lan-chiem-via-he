"""Reproduce baseline first, then sweep min_avg_confidence. No persistent overrides."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from capture34 import save, inputs, v, check, read, sha, HERE, PRE, DATA
from replay34 import evaluate, load, scoring, GRID, MODELS, RATES


def assert_baseline(name, rows):
    with (PRE/(name+".csv")).open("r", encoding="utf-8-sig", newline="") as f:
        old = list(csv.DictReader(f))
    check(len(old) == len(rows), name)
    for idx,(ref, row) in enumerate(zip(old, rows, strict=True)):
        for field, expected in ref.items():
            actual = row[field]
            if isinstance(actual, (list,dict)):
                actual = json.dumps(actual, ensure_ascii=False)
            actual = "" if actual is None else str(actual)
            check(actual == expected, (name, idx, field, expected, actual))


def run():
    t0 = perf_counter()
    v.cv2.setNumThreads(1)
    m, samples, bases = load()
    all_rows = defaultdict(list)
    counts = {}
    for pct in GRID:
        batch = defaultdict(list)
        for model in MODELS:
            for hz in RATES:
                out = evaluate(m, model, hz, pct, samples, bases)
                for name, rows in out.items():
                    batch[name].extend(rows)
        if pct == 40:
            for name, rows in batch.items():
                assert_baseline(name, rows)
                counts[name] = len(rows)
            print("Baseline EXACT, 104 runs at 40%", counts, flush=True)
        for name, rows in batch.items():
            all_rows[name].extend(rows)
        print(pct, [(r["tp"], r["fp"]) for r in batch["gt"]], "elapsed", round(perf_counter()-t0,1), flush=True)
    check(inputs() == m and sha(DATA) == read(HERE/"capture.json")["sha256"], "source changed")
    for name, rows in all_rows.items():
        scoring.csv_write(HERE/(name+".csv"), rows)
    save(HERE/"sweep.json", dict(
        source=sha(PRE/"checksums.json"), plan=sha(HERE/"plan.json"),
        capture=sha(HERE/"capture.json"), baseline_rows=counts,
        runs=len(GRID)*len(samples), steps=len(GRID)*sum(map(len,samples.values())),
        scripts={n:sha(HERE/n) for n in ("replay34.py","sweep34.py")},
        scoring=sha(Path(scoring.__file__)),
        outputs={n:sha(HERE/(n+".csv")) for n in all_rows}))
    print("OK", {n:len(r) for n,r in all_rows.items()})


if __name__ == "__main__":
    run()