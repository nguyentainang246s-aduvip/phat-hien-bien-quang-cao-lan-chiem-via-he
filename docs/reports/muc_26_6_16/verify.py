"""Independent checks of the frozen 26.6.16 tables, relative image links and report."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parents[2]


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def read(name):
    with (D/name).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


summary = json.loads((D/"summary.json").read_text())
for p in [D.parent/"kiem_toan_v13_7/manifest.csv",D.parent/"muc_26_6_15/protocol_D.yaml",
          *(D.parent/"muc_26_6_13"/n for n in ("inventory.csv","links.csv","coverage.csv","cross_pairs.csv"))]:
    check(sha(p)==summary["input_sha"][p.name],p)

inv = read("../muc_26_6_13/inventory.csv")
base = {(t["version"],t["name"]):t for t in inv if t["split"]=="train"}
variants = read("pairs.csv")
train = [r for r in variants if r["split"]=="train"]
kept = [r for r in train if int(r["kept"])]
lost = [r for r in train if not int(r["kept"])]
check((len(train),len(kept),len(lost))==(858,749,109),"train")
check(Counter(t["action"] for t in lost)=={"source_overlap":105,"mixed_height":3,"montage":1},"reasons")
check(Counter((t["flip"],abs(float(t["delta"]))>=10) for t in train)==
      {("0",True):313,("0",False):128,("1",True):295,("1",False):122},"brightness")
check(sum(float(t["residual"])<=3 for t in train)==613,"residual")
check(all(t["aligned_equal"]==t["bytes_equal"]=="0" and float(t["clean_min_iou"])>.999 for t in train),"pairs")
check(all(t["linked_valid"]==t["linked_test"]=="0" for t in kept),"kept source overlap")
check(sum(int(t["linked_valid"]) for t in lost)==31 and sum(int(t["linked_test"]) for t in lost)==74,"lost")
check(Counter(t["detail"] for t in kept)=={"unscored":61,"unclear":688},"detail")
check([sum(base[v,r["A"]]["label"]!=base["v14_final",r["A"]]["label"] for r in kept)
       for v in ("v13_clean","v13_7")]==[98,33],"label differences")
pixel = defaultdict(list)
for r in read("pixels.csv"):
    if r["split"]=="train":
        pixel[r["byte_hash"]].append(r["action"])
check(len(pixel)==2120 and Counter(tuple(sorted(x)) for x in pixel.values() if len(x)>1)==
      {("before_v13_7","keep"):17,("before_v13_7","source_overlap"):3},"duplicates")

regions = defaultdict(list)
for z in read("signs.csv"):
    regions[z["id"]].append(z)
boxes = [z for t in kept for z in regions[t["id"]]]
check((len(boxes),sum(z["detail"]=="unscored" for z in boxes))==(2325,7),"boxes")
check([sum(int(z["small"+s]) for z in boxes) for s in ("640","960")]==[483,167],"scale")
edge = [z for z in boxes if float(z["edge_A"])-float(z["edge_B"])>=.15]
chosen = {z["id"] for z in edge}
check(len(edge)==72 and len(chosen)==46 and chosen=={t["id"] for t in read("priority.csv")},"priority")
check([sum(int(z["small"+s]) for z in edge) for s in ("640","960")]==[28,11],"edge size")
check(len({z["id"] for z in boxes if float(z["edge_B"])-float(z["edge_A"])>=.15})==47,"reverse")
controls = json.loads((D/"controls.json").read_text())
check(all(sum(v.values())==688 for v in controls.values()),"controls")
check([controls[k].get("A",0) for k in ("same","plus_25","minus_25","sigma_0.6","sigma_1.2")]==[0,0,0,610,688],"sensitivity")

ui = json.loads((D/"review_data.js").read_text(encoding="utf-8").removeprefix("const auditRows = ").strip().removesuffix(";"))
check(len(ui)==len(variants)==968,"viewer")
for t, r in zip(ui,variants):
    check(t["split"] in ("valid","train") and t["id"]==r["id"] and len(t["roi"])==int(r["boxes"]),t["id"])
    for k in ("A","B"):
        check(t[k]==r[k] and Path(t[k]).name==t[k],t[k])
        path=ROOT/"data/datasets/v13_clean"/t["split"]/"images"/t[k]
        check(path.is_file(),path)
    for roi,z in zip(t["roi"],regions[t["id"]]):
        check(roi[:4]==[int(z[k]) for k in ("x","y","width","height")] and roi[-2:]==[float(z["edge_A"]),float(z["edge_B"])],z)
for line in (D/"SHA256SUMS").read_text(encoding="utf-8-sig").splitlines():
    digest,name=line.split(None,1)
    check(sha(D/name)==digest,name)
print("OK: 858 train, 110 valid, 1936 local image links, 2325 kept boxes, 46 priority, controls and hashes")
