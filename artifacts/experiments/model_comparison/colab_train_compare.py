"""
Script huấn luyện và so sánh công bằng các thế hệ YOLO trên Google Colab (hoặc máy có GPU)
trên tập data/datasets/v13_clean.

CÁC CẢI TIẾN SO VỚI BẢN CŨ:
1. Hỗ trợ CLI: --zip-path, --dataset-dir, --exp-root, --models, --batch, --workers,
   --skip-existing, --backup-dir, --zip-out, --auto-download.
2. Tự xác minh cấu trúc zip/thư mục lồng, chạy check_det_dataset() và in thống kê
   train/valid/test (KHÔNG đánh giá test trong bước này).
3. Cho YOLO26n: so sánh công bằng cả hai chế độ đầu ra (nms=False NMS-free và nms=None mặc định),
   xuất ONNX tĩnh tách biệt (_nmsFalse.onnx và _nmsNone.onnx) ở cả imgsz=640 & 960,
   và kiểm tra lại mAP parity trên tập validation sau khi export ONNX.
4. Lưu incremental vào Google Drive (--backup-dir) ngay sau mỗi model và đóng gói file ZIP
   tổng hợp trước khi runtime Colab hết hạn.
"""

import argparse
import csv
import glob
import json
import os
import shutil
import zipfile
from pathlib import Path

import torch
import ultralytics
import yaml
from ultralytics import YOLO
from ultralytics.data.utils import check_det_dataset
from ultralytics.utils.torch_utils import get_flops, get_num_params

IS_COLAB = os.path.exists("/content")

DEFAULT_CANDIDATES = [
    {"key": "yolov8n", "run_name": "yolov8n_retrain_960", "weights": "yolov8n.pt", "is_yolo26": False},
    {"key": "yolo11n", "run_name": "yolo11n_960", "weights": "yolo11n.pt", "is_yolo26": False},
    {"key": "yolo12n", "run_name": "yolo12n_960", "weights": "yolo12n.pt", "is_yolo26": False},
    {"key": "yolo26n", "run_name": "yolo26n_960", "weights": "yolo26n.pt", "is_yolo26": True},
]

TRAIN_IMGSZ = 960
EPOCHS = 100
PATIENCE = 25
DEFAULT_BATCH = 8
SEED = 42


def count_split_files(dataset_dir: Path, split_name: str) -> dict:
    """Đếm số ảnh, file nhãn và ảnh background (nhãn rỗng/không có nhãn)."""
    img_dir = dataset_dir / split_name / "images"
    lbl_dir = dataset_dir / split_name / "labels"
    imgs = sorted(p for p in img_dir.glob("*") if p.is_file()) if img_dir.exists() else []
    non_empty_lbls = 0
    bg_imgs = 0
    total_boxes = 0
    for im in imgs:
        lp = lbl_dir / f"{im.stem}.txt"
        if not lp.exists():
            bg_imgs += 1
            continue
        lines = [ln for ln in lp.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            bg_imgs += 1
        else:
            non_empty_lbls += 1
            total_boxes += len(lines)
    return {
        "images": len(imgs),
        "labeled_images": non_empty_lbls,
        "background_images": bg_imgs,
        "boxes": total_boxes,
    }


def prepare_dataset_yaml(zip_path: Path, dataset_dir: Path, exp_root: Path) -> tuple[Path, Path]:
    """Giải nén dataset nếu cần, xử lý thư mục lồng, tạo data_resolved.yaml và check_det_dataset."""
    exp_root.mkdir(parents=True, exist_ok=True)
    if not (dataset_dir / "data.yaml").exists():
        nested = dataset_dir / "v13_clean" / "data.yaml"
        if nested.exists():
            dataset_dir = dataset_dir / "v13_clean"
        elif zip_path.exists():
            dataset_dir.mkdir(parents=True, exist_ok=True)
            print(f"[*] Đang giải nén {zip_path} -> {dataset_dir} ...")
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(dataset_dir)
            if not (dataset_dir / "data.yaml").exists() and (dataset_dir / "v13_clean" / "data.yaml").exists():
                dataset_dir = dataset_dir / "v13_clean"
        else:
            raise FileNotFoundError(
                f"Không tìm thấy data.yaml trong {dataset_dir} và cũng không có file zip tại {zip_path}."
            )

    src_yaml = dataset_dir / "data.yaml"
    cfg = yaml.safe_load(src_yaml.read_text(encoding="utf-8"))
    cfg["path"] = str(dataset_dir.resolve())

    exp_yaml = exp_root / "data_resolved.yaml"
    exp_yaml.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")

    # Kiểm tra theo skill yolo-datasets
    check_det_dataset(str(exp_yaml))
    print(f"[✓] Dataset hợp lệ tại: {dataset_dir.resolve()}")
    for sp in ["train", "valid", "test"]:
        stats = count_split_files(dataset_dir, sp)
        print(f"    - {sp:5s}: {stats['images']} ảnh | {stats['boxes']} hộp | {stats['background_images']} background")
    return exp_yaml, dataset_dir


def run_val_metrics(model_path: Path, data_yaml: Path, imgsz: int, exp_root: Path, run_tag: str, nms_arg=None) -> dict:
    """Chạy ultralytics val CHỈ trên split='val'."""
    m = YOLO(str(model_path))
    val_kwargs = {
        "data": str(data_yaml),
        "split": "val",
        "imgsz": imgsz,
        "batch": 1 if model_path.suffix == ".onnx" else 16,
        "plots": False,
        "verbose": False,
        "project": str(exp_root / "val_checks"),
        "name": run_tag,
        "exist_ok": True,
    }
    if nms_arg is not None and model_path.suffix == ".pt":
        val_kwargs["nms"] = nms_arg
    res = m.val(**val_kwargs)
    rd = res.results_dict
    return {
        "precision": round(float(rd.get("metrics/precision(B)", 0.0)), 4),
        "recall": round(float(rd.get("metrics/recall(B)", 0.0)), 4),
        "map50": round(float(rd.get("metrics/mAP50(B)", 0.0)), 4),
        "map50_95": round(float(rd.get("metrics/mAP50-95(B)", 0.0)), 4),
    }


def export_onnx_and_verify(
    best_pt: Path, data_yaml: Path, imgsz: int, exp_root: Path, nms_arg, suffix_tag: str
) -> dict:
    """Xuất ONNX tĩnh tại imgsz chỉ định và chạy val parity check trên split='val'."""
    exp_kwargs = {"format": "onnx", "imgsz": imgsz, "dynamic": False, "simplify": True}
    if nms_arg is not None:
        exp_kwargs["nms"] = nms_arg

    exported = Path(YOLO(str(best_pt)).export(**exp_kwargs))
    target_onnx = best_pt.parent / f"best_img{imgsz}{suffix_tag}.onnx"
    if exported.exists() and exported != target_onnx:
        exported.replace(target_onnx)

    onnx_mb = round(target_onnx.stat().st_size / 1e6, 2)
    parity = run_val_metrics(
        target_onnx,
        data_yaml,
        imgsz=imgsz,
        exp_root=exp_root,
        run_tag=f"{best_pt.parent.parent.name}_onnx{imgsz}{suffix_tag}",
        nms_arg=None,
    )
    return {"onnx_path": str(target_onnx), "onnx_mb": onnx_mb, **parity}


def backup_to_dir(src_exp_root: Path, run_dir: Path, backup_dir: Path | None):
    """Sao lưu tức thì run vừa xong và summary sang Google Drive để chống mất dữ liệu khi rớt Colab."""
    if backup_dir is None:
        return
    backup_dir.mkdir(parents=True, exist_ok=True)
    dst_run = backup_dir / run_dir.name
    shutil.copytree(run_dir, dst_run, dirs_exist_ok=True)
    for fname in ["val_comparison_summary.json", "val_comparison_summary.csv", "data_resolved.yaml"]:
        fpath = src_exp_root / fname
        if fpath.exists():
            shutil.copy2(fpath, backup_dir / fname)
    print(f"[✓] Đã sao lưu tức thì sang: {dst_run}")


def save_summary_files(summary_rows: list, exp_root: Path) -> tuple[Path, Path]:
    json_path = exp_root / "val_comparison_summary.json"
    json_path.write_text(json.dumps(summary_rows, indent=2, ensure_ascii=False), encoding="utf-8")

    csv_path = exp_root / "val_comparison_summary.csv"
    if summary_rows:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            writer.writeheader()
            writer.writerows(summary_rows)
    return json_path, csv_path


def bundle_zip(exp_root: Path, zip_out: Path):
    """Đóng gói toàn bộ weights (.pt, .onnx), biểu đồ, results.csv, summary CSV/JSON vào 1 file ZIP."""
    zip_out.parent.mkdir(parents=True, exist_ok=True)
    patterns = [
        "val_comparison_summary.*",
        "data_resolved.yaml",
        "*/args.yaml",
        "*/results.csv",
        "*/*.png",
        "*/*.jpg",
        "*/weights/best.pt",
        "*/weights/last.pt",
        "*/weights/*.onnx",
    ]
    files_to_pack = []
    for pat in patterns:
        files_to_pack.extend(Path(p) for p in glob.glob(str(exp_root / pat)))
    files_to_pack = sorted({p.resolve() for p in files_to_pack if p.is_file()})

    with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in files_to_pack:
            zf.write(p, arcname=p.relative_to(exp_root.resolve()))
    size_mb = round(zip_out.stat().st_size / 1e6, 2)
    print(f"[✓] Đã đóng gói {len(files_to_pack)} tệp artifacts vào: {zip_out} ({size_mb} MB)")


def main():
    parser = argparse.ArgumentParser(description="Fair YOLO comparison on Colab/GPU (validation only)")
    parser.add_argument("--zip-path", type=str, default="/content/v13_clean.zip")
    parser.add_argument(
        "--dataset-dir",
        type=str,
        default="/content/data/datasets/v13_clean" if IS_COLAB else "data/datasets/v13_clean",
    )
    parser.add_argument(
        "--exp-root",
        type=str,
        default="/content/artifacts/experiments/model_comparison" if IS_COLAB else "artifacts/experiments/model_comparison/runs",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=["yolov8n", "yolo11n", "yolo12n", "yolo26n"],
        choices=[c["key"] for c in DEFAULT_CANDIDATES],
        help="Danh sách model chạy so sánh",
    )
    parser.add_argument("--batch", type=int, default=DEFAULT_BATCH, help="Đổi thành 4 nếu gặp CUDA OOM; ghi rõ khi đổi")
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--patience", type=int, default=PATIENCE)
    parser.add_argument("--workers", type=int, default=2 if IS_COLAB else 4)
    parser.add_argument("--skip-existing", action="store_true", help="Bỏ qua train nếu đã có weights/best.pt")
    parser.add_argument("--backup-dir", type=str, default="", help="Thư mục Drive sao lưu sau mỗi model")
    parser.add_argument("--zip-out", type=str, default="", help="Đường dẫn xuất file zip tổng hợp cuối phiên")
    parser.add_argument("--auto-download", action="store_true", help="Tự bật tải file zip về máy trên Colab")
    args = parser.parse_args()

    exp_root = Path(args.exp_root)
    backup_dir = Path(args.backup_dir) if args.backup_dir else None
    device = 0 if torch.cuda.is_available() else "cpu"
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"

    data_yaml, _ = prepare_dataset_yaml(Path(args.zip_path), Path(args.dataset_dir), exp_root)
    print(
        f"[*] Ultralytics={ultralytics.__version__} | Device={gpu_name} | "
        f"imgsz={TRAIN_IMGSZ} | batch={args.batch} | epochs={args.epochs} | seed={SEED}"
    )

    selected = [c for c in DEFAULT_CANDIDATES if c["key"] in args.models]
    summary_rows = []

    for item in selected:
        run_name = item["run_name"]
        weights = item["weights"]
        run_dir = exp_root / run_name
        best_pt = run_dir / "weights" / "best.pt"

        print("\n" + "=" * 78)
        print(f"[*] CANDIDATE: {run_name} ({weights}) | batch={args.batch} | imgsz={TRAIN_IMGSZ}")
        print("=" * 78)

        if args.skip_existing and best_pt.exists():
            print(f"[*] Tìm thấy checkpoint sẵn có ({best_pt}), bỏ qua huấn luyện theo --skip-existing.")
        else:
            model = YOLO(weights)
            results = model.train(
                data=str(data_yaml),
                epochs=args.epochs,
                patience=args.patience,
                batch=args.batch,
                imgsz=TRAIN_IMGSZ,
                optimizer="AdamW",
                lr0=0.002,
                lrf=0.01,
                momentum=0.937,
                mosaic=1.0,
                close_mosaic=10,
                erasing=0.4,
                seed=SEED,
                deterministic=True,
                workers=args.workers,
                device=device,
                amp=(device != "cpu"),
                project=str(exp_root),
                name=run_name,
                exist_ok=True,
                save=True,
                plots=True,
            )
            run_dir = Path(results.save_dir)
            best_pt = run_dir / "weights" / "best.pt"

        pt_size_mb = round(best_pt.stat().st_size / 1e6, 2)
        eval_m = YOLO(str(best_pt)).model
        params_m = round(get_num_params(eval_m) / 1e6, 3)
        flops_640 = round(get_flops(eval_m, 640), 2)
        flops_960 = round(get_flops(eval_m, 960), 2)

        nms_modes = [False, None] if item["is_yolo26"] else [None]
        for nms_arg in nms_modes:
            suffix = "_nmsFalse" if nms_arg is False else ("_nmsNone" if item["is_yolo26"] else "")
            mode_label = (
                "nms=False (E2E)" if nms_arg is False else ("nms=None (NMS)" if item["is_yolo26"] else "default (NMS)")
            )

            pt_v640 = run_val_metrics(best_pt, data_yaml, 640, exp_root, f"{run_name}_pt640{suffix}", nms_arg)
            pt_v960 = run_val_metrics(best_pt, data_yaml, 960, exp_root, f"{run_name}_pt960{suffix}", nms_arg)

            ox640 = export_onnx_and_verify(best_pt, data_yaml, 640, exp_root, nms_arg, suffix)
            ox960 = export_onnx_and_verify(best_pt, data_yaml, 960, exp_root, nms_arg, suffix)

            summary_rows.append({
                "model": item["key"],
                "run_name": run_name,
                "weights": weights,
                "nms_mode": mode_label,
                "gpu": gpu_name,
                "train_imgsz": TRAIN_IMGSZ,
                "batch": args.batch,
                "seed": SEED,
                "params_M": params_m,
                "gflops_640": flops_640,
                "gflops_960": flops_960,
                "best_pt_mb": pt_size_mb,
                "onnx640_mb": ox640["onnx_mb"],
                "onnx960_mb": ox960["onnx_mb"],
                "val640_P": pt_v640["precision"],
                "val640_R": pt_v640["recall"],
                "val640_mAP50": pt_v640["map50"],
                "val640_mAP50_95": pt_v640["map50_95"],
                "onnx640_mAP50": ox640["map50"],
                "onnx640_mAP50_95": ox640["map50_95"],
                "val960_P": pt_v960["precision"],
                "val960_R": pt_v960["recall"],
                "val960_mAP50": pt_v960["map50"],
                "val960_mAP50_95": pt_v960["map50_95"],
                "onnx960_mAP50": ox960["map50"],
                "onnx960_mAP50_95": ox960["map50_95"],
                "best_pt_path": str(best_pt),
                "onnx640_path": ox640["onnx_path"],
                "onnx960_path": ox960["onnx_path"],
            })

        save_summary_files(summary_rows, exp_root)
        backup_to_dir(exp_root, run_dir, backup_dir)

    json_path, csv_path = save_summary_files(summary_rows, exp_root)
    print(f"\n[DONE] Bảng tổng hợp Validation đã lưu tại:\n  - {json_path}\n  - {csv_path}")

    zip_out = Path(args.zip_out) if args.zip_out else (exp_root / "colab_artifacts_bundle.zip")
    bundle_zip(exp_root, zip_out)
    if backup_dir is not None:
        shutil.copy2(zip_out, backup_dir / zip_out.name)
        print(f"[✓] Đã copy file ZIP tổng hợp sang Drive: {backup_dir / zip_out.name}")

    if args.auto_download and IS_COLAB:
        from google.colab import files
        files.download(str(zip_out))

    print("[LƯU Ý] Tập TEST (split='test') vẫn giữ cách ly; chỉ chạy final_test_eval.py ĐÚNG 1 LẦN sau khi chốt 1 model.")


if __name__ == "__main__":
    main()
