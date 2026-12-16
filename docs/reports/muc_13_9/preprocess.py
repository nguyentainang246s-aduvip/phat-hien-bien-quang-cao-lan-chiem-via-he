"""Đo riêng ảnh hưởng của CLAHE trên ONNX, chỉ phát lại ảnh đã kích hoạt CLAHE."""
import argparse
from pathlib import Path

from runtime import Probe, DATA, SIZES, cv2, load_settings, manifest, paths, save, sha
from compare import a, compare_targets, key, rows, score, PREV


def main(out):
    doc = a.read(out / "runtime.json")
    assert doc["manifest"] == manifest()
    refs = {key(r): r["ref"] for r in rows(PREV / "feet.csv")}
    probe = Probe("onnx", load_settings(), paths()["onnx"])
    probe.tracker.enable_lowlight_clahe = False  # Chỉ trên đối tượng thử nghiệm trong RAM.
    report = {}
    for size in SIZES:
        path = out / "runtime" / f"onnx_{size}.json"
        assert sha(path) == doc["results"][str(size)]["files"]["onnx"]
        active = a.read(path)
        plain = active.copy()
        changed = {}
        for name, record in active.items():
            if record["clahe"]:
                frame = cv2.imread(str(DATA / "valid/images" / name))
                row = probe.run(frame, size)
                assert not row["clahe"] and row["shape"] == record["shape"]
                plain[name] = changed[name] = row
        save(out / "runtime" / f"without_clahe_{size}.json", changed)
        s0, t0 = score(plain, refs)
        s1, t1 = score(active, refs)
        _, tv = score(a.read(out / "onnx" / f"preds_{size}.json"), refs)
        report[size] = dict(rerun=len(changed), affected_labels=sum(k[0] in changed for k in t0),
                            without={k: s0[k] for k in ("tp", "fp", "fn")},
                            with_clahe={k: s1[k] for k in ("tp", "fp", "fn")},
                            without_vs_with=compare_targets(t0, t1),
                            small_without_vs_with=compare_targets(t0, t1, True),
                            val_vs_without=compare_targets(tv, t0))
    assert manifest() == doc["manifest"]
    save(out / "preprocess.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args().out)
