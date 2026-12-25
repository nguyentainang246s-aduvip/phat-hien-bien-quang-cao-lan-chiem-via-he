"""26.6.29: read YOLO26 L1 curves without altering the frozen audit, scores or inputs."""
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"muc_26_6_27"))
from decision27 import verify_policy
sys.path.insert(0,str(HERE.parent/"muc_26_6_24"))
import audit24 as original

history24 = original.check_history
trends24 = original.trends


def history(folder, spec, state):
    result = history24(folder, spec, state)
    if spec["id"] != original.SSD:
        third = "l1" if spec["id"] in ("A_26n","B_26n") else "dfl"
        required = {f"{part}/{k}_loss" for part in ("train","val") for k in ("box","cls",third)}
        for row in state["history"]:
            actual = {k for k in row if k.endswith("_loss")}
            original.require(actual == required, f"{spec['id']} sai cột loss tại epoch {row['epoch']}")
    return result


def trends(rows, ssd):
    # Only the sums enter 24's trend diagnostics. Supply its third *positional*
    # component on private copies. Labels in input CSV, state and output are unchanged.
    if ssd or "train/l1_loss" not in rows[0]:
        return trends24(rows, ssd)
    projected = []
    for row in rows:
        copy = row.copy()
        for part in ("train","val"):
            slot = part+"/dfl_loss"
            original.require(slot not in copy and part+"/l1_loss" in copy,"L1 và DFL không nhất quán")
            copy[slot] = copy.pop(part+"/l1_loss")
        projected.append(copy)
    data = trends24(projected,False)
    for part in ("train","val"):
        direct = [sum(r[f"{part}/{name}_loss"] for name in ("box","cls","l1")) for r in rows]
        original.require(data[part+"_loss"] == direct, "Sai tổng L1")
    data["loss_components"] = ["box","cls","l1"]
    return data


def main():
    verify_policy()
    with patch.object(original,"check_history",history), patch.object(original,"trends",trends):
        return original.main()


if __name__=="__main__":
    sys.exit(main())
