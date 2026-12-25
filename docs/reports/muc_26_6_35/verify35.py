"""Validate the local selection and smoke-test the exported ONNX directly from the bundle."""
from pathlib import Path
import hashlib,json,csv,zipfile,sys,subprocess
import cv2
import onnxruntime as ort
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
assert __debug__ and ROOT==Path.cwd()
def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(name):
    return json.loads((HERE/name).read_bytes())

def table(name):
    with (HERE/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

for n,cmd in [(27,["select27.py","--check"]),(30,["verify30.py"]),(31,["check31.py"])]:
    out=subprocess.run([sys.executable,"-B","-X","utf8",str(HERE.parent/f"muc_26_6_{n}"/cmd[0]),*cmd[1:]],capture_output=True,text=True,encoding="utf8")
    if out.returncode:
        raise RuntimeError(out.stdout+out.stderr)
    print(out.stdout.strip())
    if out.stderr: print(out.stderr.strip())

for file,expected in read("sources.json").items():
    assert sha((ROOT/file).read_bytes())==expected,file
manifest=read("selection.json")
assert manifest["ranked"]==[x["model"] for x in table("ranking.csv")]
assert manifest["ranking_leader"]==manifest["ranked"][0]=="B_v8n"
assert manifest["selected"]==manifest["summary"]["model"]=="B_11n"
assert manifest["pi4_selection"] is None and manifest["pi4_verified"] is False
assert manifest["pi4_comparison_required"]==["B_11n","B_v8n"]
assert manifest["selection_basis"]=="post_experiment_engineering_choice"
audit=read("../muc_26_6_29/group_b/audit.json")["runs"]["B_11n"]
assert audit["best_epoch"]==manifest["best_epoch"]==75
assert all(manifest["sha256"][f]==audit["hashes"][f] for f in ("best.pt","best.onnx"))
assert manifest["summary"]["onnx_sha256"]==manifest["sha256"]["best.onnx"]
assert manifest["summary"]["small_tp"]==77
print("OK · Project choice YOLO11n, protocol leader YOLOv8n, Pi 4 decision pending")
assert [(int(x["tp"]),int(x["fp"]),int(x["fn"]),int(x["small_tp"])) for x in table("ranking.csv")]==[(38,0,5,78),(38,0,5,77),(37,0,6,78),(36,1,7,73)]
s=table("sensitivity.csv")
assert len(s)==6 and all(x["leader"]=="B_v8n" and x["B_v8n"]==x["B_11n"] for x in s)
print("OK · Group B only, 4 candidates, 6 sensitivity checks, original model sources matched")
bundle=HERE/"B_11n_v15_1_final.zip"
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None and set(z.namelist())=={"selection.json","best.onnx","best.pt"}
    assert json.loads(z.read("selection.json"))==manifest
    for f,h in manifest["sha256"].items():
        assert sha(z.read(f))==h
    options=ort.SessionOptions()
    options.intra_op_num_threads=4
    options.inter_op_num_threads=1
    net=ort.InferenceSession(z.read("best.onnx"),sess_options=options,providers=["CPUExecutionProvider"])
img=cv2.imread(str(ROOT/"artifacts/runs/audit_26_6_29/pack_b/images/A00011.jpg"))
assert img is not None
for side in (640,960):
    scale=side/max(img.shape[:2])
    resized=cv2.resize(img,tuple(round(x*scale) for x in img.shape[:2][::-1]))
    canvas=np.full((side,side,3),114,dtype=np.uint8)
    h,w=resized.shape[:2]
    i,j=(side-h)//2,(side-w)//2
    canvas[i:i+h,j:j+w]=resized
    data=np.ascontiguousarray(canvas[:,:,::-1].transpose(2,0,1)[None],dtype=np.float32)/255
    vals=net.run(None,{net.get_inputs()[0].name:data})
    assert all(x.size and np.isfinite(x).all() for x in vals)
    print("OK · CPU ONNX inference",side,[x.shape for x in vals])
print("ZIP SHA-256",sha(bundle.read_bytes()))
print("ONNX SHA-256",manifest["sha256"]["best.onnx"])
