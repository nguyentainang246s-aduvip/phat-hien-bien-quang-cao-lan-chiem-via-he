"""Independent v15 validation-only audit, without the 26.6.27 video ranking."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
REPORTS = HERE.parent
ROOT = REPORTS.parents[1]
sys.path.insert(0, str(REPORTS/"muc_26_6_29"))
import audit29
from audit29 import original as audit
import bench
import prepare
from bench import check, sha

def verify_sources():
    for step in (23, 24, 25, 29):
        base = REPORTS/f"muc_26_6_{step}"
        for line in (base/"SHA256SUMS").read_text("utf8").splitlines():
            digest, name = line.split("  ", 1)
            if name.endswith((".py", "protocol.json")):
                check(sha(base/name) == digest, name)
    check(sha(prepare.FIT) == audit.P["dataset"]["sha256"], "fit")
    check(prepare.P == audit.P, "training protocol")


def clean_gt(gt,key):
    # Only the two COCOeval flags accepted by audit24.replay can be removed.
    if key == "A_ssdlite" and any("_ignore" in a for a in gt["annotations"]):
        for a in gt["annotations"]:
            flag = int(a["area"] < 96**2 or a["area"] > 100000**2)
            check(a.pop("ignore") == 0 and a.pop("_ignore") == flag,"COCOeval flags")
    return gt


def inspect(paths, out):
    verify_sources()
    with patch.object(audit,"check_history",audit29.history), patch.object(audit,"trends",audit29.trends):
        result = audit.audit(paths)
    for k, v in result["runs"].items():
        print(k, v["status"], v["note"], flush=True)
    print(result["issues"], flush=True)
    check(result["ready"] and len(result["runs"]) == 6, "six input archives required")
    details = {}
    for k, v in result["runs"].items():
        source, = v["sources"]
        file, folder = source.split("!/")
        with zipfile.ZipFile(file) as z:
            check(z.testzip() is None, file)
            state = json.loads(z.read(folder+"/state.json"))
            gt = clean_gt(json.loads(z.read(folder+"/valid_gt.json")),k)
            check(hashlib.sha256(audit.canonical(gt).encode()).hexdigest() == audit.GT_SHA, "GT")
        details[k] = dict(name=Path(file).name, sha256=sha(Path(file)), best_epoch=v["best_epoch"],
                          epochs=v["epochs"], steps=v["steps"], onnx=v["hashes"]["best.onnx"])
        if k == "A_ssdlite":
            hist = state["history"]
            scores = [row["ap_native"] for row in hist]
            patience = audit.P["train"]["patience"]
            first = next((n for n in range(1, len(scores)+1)
                         if n - (scores.index(max(scores[:n]))+1) >= patience), None)
            check(v["best_epoch"] == scores.index(max(scores))+1, "best")
            details[k].update(first_stop_due=first, best_before_stop=scores.index(max(scores[:first]))+1,
                              peak=max(scores), last=scores[-1], loss_best=hist[v["best_epoch"]-1]["loss"],
                              loss_last=hist[-1]["loss"], best_hash_ok=v["checkpoint_sha256"]==v["hashes"]["best.pt"])
    audit.publish(result,out/"audit")
    (out/"sources.json").write_text(json.dumps(details,indent=2),encoding="utf8")
    return result


def replay(out, result):
    import cv2
    import onnxruntime as ort
    import torch
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    pack = out/"pack"
    file = out/"audit/audit.json"
    prepare.assemble(pack, prepare.audited(file), file)
    manifest = bench.verify_package(pack)
    check(manifest["audit_sha256"] == sha(file) and set(manifest["models"]) == set(audit.RUNS), "pack")
    rt = {}
    exec(prepare.runtime(),rt)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    comparisons = {}
    for key in ("A_ssdlite","A_26n"):
        entry = result["runs"][key]
        source, = entry["sources"]
        archive, prefix = source.split("!/")
        with zipfile.ZipFile(archive) as z:
            gt = clean_gt(json.loads(z.read(prefix+"/valid_gt.json")),key)
        check(hashlib.sha256(audit.canonical(gt).encode()).hexdigest() == audit.GT_SHA,"GT")
        check({i["file_name"] for i in gt["images"]} == set(manifest["images"]), "images")
        model = pack/"models"/(key+".onnx")
        check(sha(model) == entry["hashes"]["best.onnx"], key)
        session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
        inp = bench.check_model(session,key,320)
        preds = []
        for im in gt["images"]:
            image = cv2.imread(str(pack/"images"/im["file_name"]))
            check(image is not None and image.shape[:2] == (im["height"],im["width"]),im["file_name"])
            x, meta = rt["letterbox"](image,320,manifest["metrics"]["letterbox_pad"])
            raw, = session.run(None,{inp.name:x})
            preds.extend(rt["decode"](raw,key in bench.E2E,meta,im,manifest["metrics"]))
        audit.predictions(preds,gt)
        loc = audit.metrics(copy.deepcopy(gt),preds,audit.P["metrics"])
        ref = entry["valid"]["320"]["onnx"]
        delta = {k:loc[k]-ref[k] for k in ref}
        f = out/(key+".json")
        f.write_text(json.dumps(preds,allow_nan=False),encoding="utf8")
        comparisons[key] = dict(metrics=loc, difference_cpu_minus_colab=delta,
                                max_abs_delta=max(map(abs,delta.values())), predictions_sha256=sha(f))
        print(key, loc, "delta", {k:d for k,d in delta.items() if d}, flush=True)
    check(bench.verify_package(pack)==manifest,"data changed")
    (out/"replay.json").write_text(json.dumps(dict(images=len(manifest["images"]),gt=audit.GT_SHA,
        ort=ort.__version__,torch=torch.__version__,cv2=cv2.__version__,results=comparisons),
        indent=2,allow_nan=False),encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs",nargs=6,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    replay(args.out,inspect(args.inputs,args.out))
