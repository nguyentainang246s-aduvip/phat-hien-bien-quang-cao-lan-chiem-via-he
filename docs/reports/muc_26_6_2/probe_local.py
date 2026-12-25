"""Check 26.5 prepare and both exporters offline with trusted local weights. No training."""
import contextlib
import os
from pathlib import Path
import shutil
import sys
import tempfile

import torch
from verify_cells import code, MODELS, unpack, HERE


def probe(cache, archive):
    hub=cache/"torchhub"
    if not (hub/"checkpoints/ssdlite320_mobilenet_v3_large_coco-a79551df.pth").is_file():
        raise FileNotFoundError(hub)
    if archive.name!="v14_final.zip" or not archive.is_file():
        raise FileNotFoundError(archive)
    torch.hub.set_dir(str(hub))
    with tempfile.TemporaryDirectory() as tmp,contextlib.chdir(tmp):
        work=Path(tmp)
        os.environ.update(YOLO_OFFLINE="true",YOLO_CONFIG_DIR=str(work/"settings"))
        text=code(MODELS["A_26n"])
        unpack(text[text.index('(WORK/"protocol.yaml")'):text.index("def job(")],work)
        shutil.copyfile(cache/"yolo26n.pt",work/"yolo26n.pt")
        sys.path.insert(0,tmp)
        import resume_a
        root=archive.parent/"26_5"
        resume_a.main("prepare","ALL",work,root)
        for key in MODELS:
            dest=work/key
            dest.mkdir()
            with contextlib.chdir(dest):
                resume_a.main("probe",key,work,root)
        print("OK prepare + probe x2")


if __name__=="__main__":
    project=HERE.parents[2]
    probe(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else project/"artifacts/runs/verify_26_5_local",
          project/"data/datasets/v14_final.zip")
