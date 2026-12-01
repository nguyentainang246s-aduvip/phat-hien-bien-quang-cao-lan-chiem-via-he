"""
Thí nghiệm đối chứng (Controlled Ablation) cho cải tiến hàm mất mát CIoU + NWD
(Normalized Wasserstein Distance) dựa trên phân tích lỗi thực tế trên tập Validation:
- Biển nhỏ (<32x32 @640) chiếm 27.9% valid boxes nhưng gây ra 59.6% tổng số ca bỏ sót (FN).
- 90.7% hộp trong valid là hình chữ nhật đứng hẹp (h > 1.5w), khiến CIoU chuẩn rất nhạy với lệch ngang nhỏ.
- NWD KHÔNG thêm bất kỳ tham số hay GFLOPs nào khi suy luận trên phần cứng biên.

Lưu ý: Chỉ đánh giá bằng VALIDATION (split='val') để kiểm chứng cải tiến; không dùng tập test.
"""

import glob
import json
import os
from pathlib import Path

import cv2
import torch
import yaml
from ultralytics import YOLO
from ultralytics.models.yolo.detect import DetectionTrainer
from ultralytics.utils.loss import BboxLoss


IS_COLAB = os.path.exists("/content")
DATASET_DIR = Path("/content/data/datasets/v13_clean") if IS_COLAB else Path("data/datasets/v13_clean")
EXP_ROOT = Path("/content/experiments/ablation_nwd") if IS_COLAB else Path("artifacts/experiments/model_comparison/ablation_nwd")


class NWDBboxLoss(BboxLoss):
    """Kết hợp CIoU Loss với Normalized Wasserstein Distance (NWD)."""

    def __init__(self, reg_max: int = 16, nwd_weight: float = 0.4, c_const: float = 16.0):
        super().__init__(reg_max=reg_max)
        self.nwd_weight = nwd_weight
        self.c_const = c_const

    @staticmethod
    def _nwd(pred_xyxy: torch.Tensor, target_xyxy: torch.Tensor, c_const: float) -> torch.Tensor:
        eps = 1e-7
        px1, py1, px2, py2 = pred_xyxy.unbind(-1)
        tx1, ty1, tx2, ty2 = target_xyxy.unbind(-1)
        pcx, pcy = (px1 + px2) * 0.5, (py1 + py2) * 0.5
        pw, ph = (px2 - px1).clamp(min=eps), (py2 - py1).clamp(min=eps)
        tcx, tcy = (tx1 + tx2) * 0.5, (ty1 + ty2) * 0.5
        tw, th = (tx2 - tx1).clamp(min=eps), (ty2 - ty1).clamp(min=eps)
        w2_sq = (pcx - tcx) ** 2 + (pcy - tcy) ** 2 + ((pw - tw) ** 2 + (ph - th) ** 2) * 0.25
        return torch.exp(-torch.sqrt(w2_sq + eps) / c_const).unsqueeze(-1)

    def forward(
        self,
        pred_dist,
        pred_bboxes,
        anchor_points,
        target_bboxes,
        target_scores,
        target_scores_sum,
        fg_mask,
        imgsz,
        stride,
    ):
        loss_ciou, loss_dfl = super().forward(
            pred_dist, pred_bboxes, anchor_points, target_bboxes,
            target_scores, target_scores_sum, fg_mask, imgsz, stride,
        )
        weight = target_scores[fg_mask].sum(-1, keepdim=True)
        stride_fg = stride.unsqueeze(0).expand(pred_bboxes.shape[0], -1, 1)[fg_mask]
        nwd = self._nwd(pred_bboxes[fg_mask] * stride_fg, target_bboxes[fg_mask] * stride_fg, self.c_const)
        loss_nwd = ((1.0 - nwd) * weight).sum() / target_scores_sum
        loss_box = (1.0 - self.nwd_weight) * loss_ciou + self.nwd_weight * loss_nwd
        return loss_box, loss_dfl


class NWDDetectionTrainer(DetectionTrainer):
    """Trainer gắn NWDBboxLoss mà vẫn giữ nguyên mọi siêu tham số, dataloader và lịch học khác."""

    nwd_weight = 0.4
    c_const = 16.0

    def get_model(self, cfg=None, weights=None, verbose=True):
        model = super().get_model(cfg=cfg, weights=weights, verbose=verbose)
        orig_init = model.init_criterion
        nwd_w = self.nwd_weight
        c_val = self.c_const

        def _custom_init():
            crit = orig_init()
            reg_max = model.model[-1].reg_max
            dev = next(model.parameters()).device
            if hasattr(crit, "one2many"):  # E2ELoss (YOLO26)
                crit.one2many.bbox_loss = NWDBboxLoss(reg_max=reg_max, nwd_weight=nwd_w, c_const=c_val).to(dev)
                crit.one2one.bbox_loss = NWDBboxLoss(reg_max=reg_max, nwd_weight=nwd_w, c_const=c_val).to(dev)
            else:  # v8DetectionLoss (YOLOv8 / YOLO11 / YOLO12)
                crit.bbox_loss = NWDBboxLoss(reg_max=reg_max, nwd_weight=nwd_w, c_const=c_val).to(dev)
            return crit

        model.init_criterion = _custom_init
        return model


def compute_val_size_breakdown(best_pt: Path, dataset_dir: Path, imgsz: int, conf: float = 0.25) -> dict:
    """Đo TP/FP/FN tách riêng theo nhóm Small (<32x32 @640) trên split='val' để đối chứng cải tiến."""
    def _iou(b1, b2):
        x1, y1 = max(b1[0], b2[0]), max(b1[1], b2[1])
        x2, y2 = min(b1[2], b2[2]), min(b1[3], b2[3])
        inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
        u = (b1[2] - b1[0]) * (b1[3] - b1[1]) + (b2[2] - b2[0]) * (b2[3] - b2[1]) - inter
        return inter / u if u > 0 else 0.0

    m = YOLO(str(best_pt))
    val_imgs = sorted(glob.glob(str(dataset_dir / "valid" / "images" / "*")))
    tp = fp = fn = fn_s = tot_s = fn_m = tot_m = fn_l = tot_l = fp_bg = 0

    for ip in val_imgs:
        im = cv2.imread(ip)
        H, W = im.shape[:2]
        stem = os.path.splitext(os.path.basename(ip))[0]
        lp = dataset_dir / "valid" / "labels" / f"{stem}.txt"
        gts = []
        if lp.exists():
            with open(lp, "r", encoding="utf-8") as f:
                for line in f:
                    p = line.strip().split()
                    if len(p) == 5:
                        cx, cy, w, h = map(float, p[1:])
                        gts.append(((cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H, (w * 640) * (h * 640)))

        res = m.predict(im, imgsz=imgsz, conf=conf, iou=0.50, verbose=False, save=False)[0]
        preds = res.boxes.xyxy.cpu().numpy().tolist() if res.boxes is not None else []
        matched = set()
        img_fp = 0
        for pr in preds:
            best_i, best_j = 0.0, -1
            for j, gt in enumerate(gts):
                if j in matched:
                    continue
                v = _iou(pr, gt[:4])
                if v > best_i:
                    best_i, best_j = v, j
            if best_i >= 0.50:
                matched.add(best_j)
                tp += 1
            else:
                fp += 1
                img_fp += 1
        if len(gts) == 0:
            fp_bg += img_fp

        for j, gt in enumerate(gts):
            area = gt[4]
            if area < 1024:
                tot_s += 1
                if j not in matched:
                    fn_s += 1
                    fn += 1
            elif area < 9216:
                tot_m += 1
                if j not in matched:
                    fn_m += 1
                    fn += 1
            else:
                tot_l += 1
                if j not in matched:
                    fn_l += 1
                    fn += 1

    p_val = tp / (tp + fp) if (tp + fp) else 0.0
    r_val = tp / (tp + fn) if (tp + fn) else 0.0
    return {
        "imgsz": imgsz,
        "conf": conf,
        "TP": tp,
        "FP": fp,
        "FP_on_bg": fp_bg,
        "FN": fn,
        "P": round(p_val, 4),
        "R": round(r_val, 4),
        "small_FN": f"{fn_s}/{tot_s}",
        "small_recall": round((tot_s - fn_s) / tot_s, 4) if tot_s else 0.0,
        "med_FN": f"{fn_m}/{tot_m}",
        "large_FN": f"{fn_l}/{tot_l}",
    }


def run_ablation(base_weights: str = "yolo26n.pt", train_imgsz: int = 960):
    EXP_ROOT.mkdir(parents=True, exist_ok=True)
    with open(DATASET_DIR / "data.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["path"] = str(DATASET_DIR.resolve())
    data_yaml = EXP_ROOT / "data_resolved.yaml"
    with open(data_yaml, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, sort_keys=False, allow_unicode=True)

    device = 0 if torch.cuda.is_available() else "cpu"
    base_name = Path(base_weights).stem
    common = dict(
        data=str(data_yaml),
        epochs=100,
        patience=25,
        batch=8,
        imgsz=train_imgsz,
        optimizer="AdamW",
        lr0=0.002,
        lrf=0.01,
        momentum=0.937,
        seed=42,
        deterministic=True,
        device=device,
        amp=(device != "cpu"),
        project=str(EXP_ROOT),
        exist_ok=True,
        save=True,
        plots=True,
    )

    ablation_summary = {}
    for variant_name, trainer_cls in [("stock_ciou", None), ("improved_ciou_nwd", NWDDetectionTrainer)]:
        run_name = f"{base_name}_{variant_name}_img{train_imgsz}"
        model = YOLO(base_weights)
        kwargs = dict(common, name=run_name)
        if trainer_cls is not None:
            kwargs["trainer"] = trainer_cls
        res = model.train(**kwargs)
        best_pt = Path(res.save_dir) / "weights" / "best.pt"

        val_640 = YOLO(str(best_pt)).val(data=str(data_yaml), split="val", imgsz=640, plots=False, verbose=False).results_dict
        val_960 = YOLO(str(best_pt)).val(data=str(data_yaml), split="val", imgsz=960, plots=False, verbose=False).results_dict
        ablation_summary[variant_name] = {
            "best_pt": str(best_pt),
            "val_640_mAP50": round(float(val_640.get("metrics/mAP50(B)", 0.0)), 4),
            "val_640_mAP50_95": round(float(val_640.get("metrics/mAP50-95(B)", 0.0)), 4),
            "val_960_mAP50": round(float(val_960.get("metrics/mAP50(B)", 0.0)), 4),
            "val_960_mAP50_95": round(float(val_960.get("metrics/mAP50-95(B)", 0.0)), 4),
            "val_size_breakdown_640": compute_val_size_breakdown(best_pt, DATASET_DIR, imgsz=640),
            "val_size_breakdown_960": compute_val_size_breakdown(best_pt, DATASET_DIR, imgsz=960),
        }

    out_json = EXP_ROOT / f"ablation_nwd_{base_name}_summary.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(ablation_summary, f, indent=2, ensure_ascii=False)
    print(f"[DONE] Saved Ablation summary: {out_json}")


if __name__ == "__main__":
    # Mặc định chạy thí nghiệm đối chứng trên yolo26n.pt (có thể truyền qua env BASE_MODEL)
    base_model = os.environ.get("BASE_MODEL", "yolo26n.pt")
    run_ablation(base_weights=base_model, train_imgsz=960)

