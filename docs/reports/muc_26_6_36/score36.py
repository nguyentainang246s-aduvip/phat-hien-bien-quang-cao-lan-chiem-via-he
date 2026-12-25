"""Re-score the six labelled synthetic clips with the configured application weights."""
from collections import Counter
import csv
from pathlib import Path

from monitor36 import HERE, ROOT, SRC, read_table, cv2, torch, check, read, sha
from video26 import GT, ev, RATES
from utils.config_loader import load_settings, resolve_model_path, model_label


def main():
    check(ROOT == Path.cwd() and __debug__, "Run from project root without -O")
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cfg = load_settings()
    model_label(cfg, resolve_model_path(cfg), require_match=True)
    check(sha(GT) == "5f63d014a9e773bb29325ff4a2d9a3cff3e1118df728d1029e761f90f0abf50a", str(GT))
    cases = read(SRC / "inputs.json")["cases"]
    expected = read_table("official")
    fields = ["video_id", "object_id", "gt_label", "eval_result"]
    output = []
    for hz in (2, 8):
        gt = {}
        for name, case in cases.items():
            if case["role"] != "gt":
                continue
            check(sha(Path(case["video"])) == case["sha"] and sha(Path(case["roi"])) == case["roi_sha"], name)
            gt[name] = ev.evaluate_single_video(case["video"], case["roi"], cfg=cfg, frame_skip=RATES[hz], crop_dir=None)
        check(len(gt) == 6, "GT clip count")
        rows = ev.compute_metrics_from_ground_truth(gt, str(GT))["item_evaluations"]
        def signature(items):
            return Counter(tuple(r[k] for k in fields) for r in items)
        check(signature(rows) == signature(r for r in expected if int(r["hz"]) == hz), "GT assignment")
        print(hz, Counter(r["eval_result"] for r in rows), flush=True)
        output.extend({"hz": hz, **{k:r[k] for k in fields}} for r in rows)
    with (HERE / "scores.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["hz", *fields])
        writer.writeheader()
        writer.writerows(output)


if __name__ == "__main__":
    main()
