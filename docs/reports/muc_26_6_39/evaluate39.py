"""Independent full inference and scoring, using the production video evaluator."""
import csv

from monitor39 import HERE, Path, GT, table, check, read, sha, cv2, torch, load_settings
from video26 import ev


def main():
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    meta = read(HERE.parent/"muc_26_6_37/inputs.json")
    for path,digest in read(HERE/"inputs.json").items():
        check(sha(Path(path)) == digest, path)
    ref, scores = table("scores.csv"), []
    for mode in ("roi640", "base"):
        for hz in (2,8):
            cfg = ev.with_overrides(load_settings(), roi_recheck=mode=="roi640", skip_frames=24//hz-1)
            results = {}
            for name, c in meta["cases"].items():
                if c["role"] != "gt":
                    continue
                check(sha(Path(c["video"])) == c["sha"] and sha(Path(c["roi"])) == c["roi_sha"], name)
                diag = {}
                result = ev.evaluate_single_video(c["video"],c["roi"],cfg=cfg,crop_dir=None,diagnostics=diag)
                check(result["configuration"]["roi_recheck_enabled"] == (mode=="roi640"), name)
                check(not diag["roi_recheck_failed"], name)
                expected = [r for r in table("calls.csv") if r["mode"]==mode and r["hz"]==str(hz) and r["scene"]==name]
                check(diag["roi_recheck_calls"] == len(expected), name)
                results[name] = result
            check(len(results)==6, mode)
            metrics = ev.compute_metrics_from_ground_truth(results,str(GT))
            current = {r["object_id"]:r["eval_result"] for r in metrics["item_evaluations"]}
            expected = {r["object_id"]:r["eval_result"] for r in ref if r["mode"]==mode and r["hz"]==str(hz)}
            check(len(current)==45 and current==expected,(current,expected))
            row = dict(mode=mode,hz=hz)
            for k in ("true_positives","false_positives","false_negatives","true_negatives","precision","recall","f1_score"):
                row[k] = metrics[k]
            print(row,flush=True)
            scores.append(row)
    with (HERE/"scores.csv").open("w",encoding="utf-8-sig",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(scores[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(scores)


if __name__ == "__main__":
    main()