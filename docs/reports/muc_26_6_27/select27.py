"""26.6.27 · Đối chiếu sáu lượt v15_1_final trước khi đo Pi 4."""
import argparse
import csv
import json
import sys
from pathlib import Path

from decision27 import HERE, POLICY, RUNS, SIZES, verify_policy, rank, sha, validation
from evidence27 import cpu, video, RATES


def write(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def report(audit, cpu_dir, video_dir, out):
    verify_policy()
    sources = {"audit": audit, "cpu": cpu_dir/"complete.json", "video": video_dir/"checksums.json",
               "protocol": HERE/"SHA256SUMS"}
    stamps = {n:sha(p) for n,p in sources.items()}
    hashes, valid = validation(audit)
    speed, manifest, host = cpu(cpu_dir, stamps["audit"], hashes)
    clips = video(video_dir, stamps["audit"], hashes, manifest)
    images, rows, sensitivity = [], [], []
    for k in RUNS:
        base = POLICY["base_px"][k[0]]
        for px in SIZES[k]:
            images.append(dict(model=k, px=px, base=(px==base), sha256=hashes[k],
                               **valid[k,px], **speed[k,px]))
        main = clips[k, RATES[0]]
        alt = clips[k, RATES[1]]
        v = valid[k,base]
        worst = max(main["truck_alerts"],alt["truck_alerts"])
        rows.append(dict(model=k, px=base, hz=main["hz"], tp=main["tp"], fp=main["fp"],
                         fn=main["fn"], tn=main["tn"], video_f1=main["video_f1"],
                         small_tp=v["small_tp"], small_recall=v["small_recall"], ap=v["ap"],
                         f1_8hz=alt["video_f1"], saved_gt_hits=main["saved_gt_hits"], truck_alerts=worst, **speed[k,base]))
        sensitivity.append(dict(model=k, f1_all=main["video_f1"], **main["without"]))
    decision = rank(rows)
    rows.sort(key=lambda r:(r["tier"] or 99, r["model"]))
    lines = ["# 26.6.27 · So sánh trên dữ liệu phát triển", "",
             "**Ứng viên ưu tiên đo tiếp** · " + (", ".join(decision["shortlist"]) or "Không có"), "",
             "Chưa kết luận triển khai Pi 4. Sáu video có nhãn và bảy cảnh hồi quy đều do AI tạo. "
             "Nhóm A dùng 320, nhóm B dùng 640 và xác nhận thích ứng ở 960. "
             "Bảng hiển thị điểm ảnh ONNX ở kích thước cơ sở. CPU đo detector riêng.", "",
             "| Nhóm ưu tiên | Mã | F1 2 Hz | TP/FP/FN/TN | Lưu đúng | Recall nhỏ valid | AP50–95 | F1 8 Hz | P95 ms | RSS MiB |",
             "|---|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        label = r["tier"] or {"CONTROL":"Đối chứng","S03_ALERT":"Cảnh báo vùng xe","NO_SAVED_HIT":"Không lưu đúng biển"}[r["status"]]
        lines.append(("| "+str(label)+" | {model} | {video_f1:.4f} | {tp}/{fp}/{fn}/{tn} | "
                      "{saved_gt_hits}/43 | {small_tp}/127 | {ap:.4f} | {f1_8hz:.4f} | {total_p95_ms:.2f} | "
                      "{rss_peak_mib:.2f} |").format(**r))
    lines += ["","Nếu cùng nhóm ưu tiên, các ứng viên đang hòa. Kiểm tra các cảnh báo ngoài mốc, "
              "sự kiện lặp và thời gian bị che trước khi tích hợp. Không lấy kết quả laptop thay cho Pi 4.","",
              "[Điểm ảnh và CPU](images.csv) · [Từng nhịp video](videos.csv) · "
              "[F1 khi bỏ từng clip](sensitivity.csv) · [Nguồn](decision.json)"]
    if stamps != {n:sha(p) for n,p in sources.items()}:
        raise ValueError("Đầu vào thay đổi khi tổng hợp")
    out.mkdir(parents=True,exist_ok=False)
    write(out/"priority.csv",rows)
    write(out/"sensitivity.csv",sensitivity)
    write(out/"images.csv",images)
    write(out/"videos.csv",[{k:v for k,v in c.items() if k!="without"} for c in clips.values()])
    (out/"report.md").write_text("\n".join(lines)+"\n","utf8")
    decision.update(protocol=POLICY, sha256=stamps, manifest_sha256=manifest,
                    onnx=hashes, cpu_host=host, files={p.name:sha(p) for p in sorted(out.iterdir())})
    (out/"decision.json").write_text(json.dumps(decision,ensure_ascii=False,indent=2,allow_nan=False),"utf8")
    return decision


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true",help="Chỉ đối chiếu giao thức đã chốt")
    for k in ("audit","cpu","video","out"):
        cli.add_argument("--"+k,type=Path)
    args = cli.parse_args()
    try:
        if args.check:
            if any([args.audit,args.cpu,args.video,args.out]):
                cli.error("--check chạy riêng")
            verify_policy()
            print("OK · 26.6.27 · 6 lượt, 5 ứng viên, 1 đối chứng. Chưa chấm mô hình.")
        else:
            if not all([args.audit,args.cpu,args.video,args.out]):
                cli.error("Cần --audit --cpu --video --out hoặc --check")
            d = report(args.audit,args.cpu,args.video,args.out)
            print(d["status"],d["shortlist"],args.out/"report.md")
    except (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError) as exc:
        print("DỪNG · Chưa xếp hạng ·",exc,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
