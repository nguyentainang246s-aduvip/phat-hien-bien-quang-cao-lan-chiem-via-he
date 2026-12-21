"""Run with python -m scripts.table_proof [--open] [--table 4]."""
import argparse
from datetime import datetime
import json
import os
import tempfile
import webbrowser

from .audit import ROOT, audit
from .render import render


def main():
    parser = argparse.ArgumentParser(description="Đối chiếu 14 bảng với GT v1.1 và kết quả lưu tại máy.")
    parser.add_argument("--open", action="store_true", help="Mở kết quả trong trình duyệt")
    parser.add_argument("--table", type=int, choices=range(1,15), help="Bảng mở đầu")
    args = parser.parse_args()
    rows = audit()
    failed = [r["n"] for r in rows if r["errors"]]
    warnings = sorted({w for r in rows for w in r["warnings"]})
    start = args.table or (failed[0] if failed else 4)
    folder = ROOT / "artifacts/runs/kiem_chung_22_6_2"
    folder.mkdir(parents=True,exist_ok=True)
    html = folder/"index.html"
    report = dict(checked_at=datetime.now().astimezone().isoformat(), failed=failed, warnings=warnings, tables=rows)
    def publish(path,content):
        with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False,encoding="utf-8") as f:
            f.write(content)
        os.replace(f.name,path)
    publish(html.with_suffix(".json"), json.dumps(report,ensure_ascii=False,indent=2))
    publish(html, render(rows,ROOT,html,start))
    for r in rows:
        print(f'Bảng {r["n"]:02} · {r["short"]} · ' + ("CẦN KIỂM TRA" if r["errors"] else "KHỚP"))
        for msg in r["errors"]:
            print("  ",msg)
    for warning in warnings:
        print(warning)
    print(html)
    if args.open and not webbrowser.open(html.as_uri()+"#b"+str(start)):
        print("Mở tệp HTML ở đường dẫn trên để xem kết quả.")
        return 2
    return int(bool(failed or warnings))


if __name__=="__main__":
    raise SystemExit(main())
