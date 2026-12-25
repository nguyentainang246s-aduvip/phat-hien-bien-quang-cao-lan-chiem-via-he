"""Build a self-contained Colab cell from the two pinned notebooks. Run locally only."""
import ast
import base64
import tempfile
from functools import lru_cache
from zipfile import ZipFile
import hashlib
import json
from pathlib import Path
from pprint import pformat

import yaml

HERE = Path(__file__).resolve().parent
NOTEBOOKS = {
    "A": ("muc_26_5/DATN_26_5_Doi_chung_320.ipynb",
          "66dd09f86f3dab81d9f1283202f9752c1acbb2ec6324ae02743b23d22e3b3fa2"),
    "B": ("muc_26_4/DATN_26_4_YOLO_Final.ipynb",
          "05bd788fb952c9098b743efe97a6572810f738975266c015288a6ae2d64e8e02"),
}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def extract(group):
    relative, expected = NOTEBOOKS[group]
    raw = (HERE.parent/relative).read_bytes()
    if digest(raw) != expected:
        raise ValueError(relative)
    cells = json.loads(raw)["cells"]
    result = {}
    for cell in cells[5:9 if group=="A" else 8]:
        for stmt in ast.parse("".join(cell["source"])).body:
            if not isinstance(stmt,ast.Expr) or not isinstance(stmt.value,ast.Call):
                continue
            func = stmt.value.func
            if isinstance(func,ast.Attribute) and func.attr in ("write_text","write_bytes"):
                name = ast.literal_eval(func.value.right)
                arg = stmt.value.args[0]
                result[name] = (base64.b64decode(ast.literal_eval(arg.args[0]))
                                if name=="protocol.yaml" else ast.literal_eval(arg).encode())
    return result


def functions(files, names):
    src = files["scoring26.py"].decode()
    found = {f.name:ast.get_source_segment(src,f) for f in ast.parse(src).body
             if isinstance(f,ast.FunctionDef) and f.name in names}
    return "\n\n\n".join(found[n] for n in names)


@lru_cache(maxsize=1)
def material():
    files = {k:extract(k) for k in NOTEBOOKS}
    a,b = files.values()
    if a["protocol.yaml"] != b["protocol.yaml"] or a["inputs.json"] != b["inputs.json"]:
        raise ValueError("Khác dữ liệu hai nhóm")
    lock = json.loads((HERE.parent/"muc_26_3/lock.json").read_bytes())
    if digest(a["protocol.yaml"])!=lock["sha256"]["docs/reports/muc_26_3/protocol.yaml"]:
        raise ValueError("Sai khóa 26.3")
    env = {}
    exec(functions(a,["require","truth"]),env)
    p = yaml.safe_load(a["protocol.yaml"])
    sources = json.loads(a["inputs.json"])["sources"]
    archive = HERE.parents[2]/"data/datasets/v14_final.zip"
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=p["dataset"]["sha256"]:
            raise ValueError("Sai ZIP v14_final")
    with ZipFile(archive) as z, tempfile.TemporaryDirectory() as tmp:
        labels = Path(tmp)/"valid/labels"
        labels.mkdir(parents=True)
        for name in sources:
            filename = Path(name).with_suffix(".txt").name
            (labels/filename).write_bytes(z.read("valid/labels/"+filename))
        gt = env["truth"](Path(tmp),sources,p)
    return files,gt


def build():
    files,gt = material()
    p = yaml.safe_load(files["A"]["protocol.yaml"])
    keys = ["dataset","train","augment","runtime","metrics","export","runs"]
    hashes = {k:{name:digest(raw) for name,raw in v.items()} for k,v in files.items()}
    names = ["require","ap","iou","ratio","metrics","compare"]
    scorer = functions(files["A"],names)
    if scorer != functions(files["B"],names):
        raise ValueError("Khác bộ chấm")
    scorer = scorer.replace("    with contextlib.redirect_stdout", """    from pycocotools.coco import COCO
    from pycocotools.cocoeval import COCOeval
    with contextlib.redirect_stdout""")
    reference = ('"""Generated from 26.4 and 26.5 by build.py."""\n'
                 'import io\nimport contextlib\nfrom collections import defaultdict\n\n'
                 'P = '+pformat({k:p[k] for k in keys})+'\nFILES = '+pformat(hashes)
                 +'\nGT_SHA = '+repr(digest(json.dumps(gt,sort_keys=True).encode()))+'\n\n\n'
                 +scorer+'\n')
    (HERE/"reference.py").write_bytes(reference.encode())
    review = (HERE/"review.py").read_text("utf8")
    cell = (HERE/"colab.in").read_text("utf8").replace("# EMBED_REFERENCE",reference).replace(
        "# EMBED_REVIEW",review.split('if __name__ == "__main__":')[0].replace(
            'from reference import P, FILES, GT_SHA, require, metrics, compare',''))
    compile(cell,"Colab","exec")
    out = HERE/"DATN_26_6_3"
    out.with_suffix(".txt").write_bytes(cell.encode())
    nb = dict(nbformat=4,nbformat_minor=5,metadata=dict(
        kernelspec=dict(display_name="Python 3",language="python",name="python3"),
        colab=dict(name=out.name+".ipynb",provenance=[])),
        cells=[dict(cell_type="code",id="review-six",metadata=dict(id="review-six"),
                    execution_count=None,outputs=[],source=cell.splitlines(keepends=True))])
    out.with_suffix(".ipynb").write_bytes((json.dumps(nb,ensure_ascii=False,indent=1)+"\n").encode())


if __name__=="__main__":
    build()
