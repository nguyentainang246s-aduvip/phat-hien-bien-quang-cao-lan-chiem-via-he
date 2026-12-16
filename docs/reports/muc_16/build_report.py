"""Tạo báo cáo HTML độc lập, chỉ nhúng số đo và nhãn tham chiếu."""
import argparse
import json
from compare_edge import BASE, HERE, MODES, Path, compare, load, rows


def build(out, base):
    paths = [base / "skip2", base / "skip11", out / "skip11"]
    data = dict(check=compare(out, base), metrics=load(out / "clips/metrics.json"),
                signs=rows(out / "clips/signs.csv"), clips=rows(out / "clips/clips.csv"), modes=MODES,
                long=[load(path / "summary.json") for path in paths], samples=[])
    for path in paths:
        data["samples"].append([[float(r[k]) for k in
            ("fps", "cpu_machine_pct", "rss_mib", "confirmed_7", "steps", "new")]
            for r in rows(path / "samples.csv")])
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    markup = (HERE / "template.html").read_text(encoding="utf8")
    (out / "report.html").write_text(markup.replace("/*DATA*/", payload), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--base", type=Path, default=BASE)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Không chạy với -O")
    build(args.out, args.base)
