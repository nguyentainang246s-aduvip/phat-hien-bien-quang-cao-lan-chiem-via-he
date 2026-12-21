"""Reproduce the six-clip GT v1.1 run in a separate process. Never overwrite v1.0."""
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from frozen_gt import LABEL_FILE, require, sha256
from evaluation_cli import prepare_run, run_cli


def evaluate(*, out_dir):
    from evaluation import evaluate_videos as ev
    report = ev.run_full_evaluation(out_dir=out_dir)
    require(report["metadata"]["ground_truth_sha256"] == sha256(LABEL_FILE), "Incorrect labels")
    require(report["metrics_version_b_official"]["total_ground_truth_objects"] == 45, "Incomplete output")


if __name__ == "__main__":
    os.chdir(ROOT)
    folder = prepare_run("gt-v1-1", "Chấm sáu video với bộ nhãn đã duyệt GT v1.1")
    sys.exit(run_cli(evaluate, folder))
