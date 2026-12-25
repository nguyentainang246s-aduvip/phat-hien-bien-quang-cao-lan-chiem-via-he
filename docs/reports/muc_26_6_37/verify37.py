"""Verify paired runs, GT consistency and the locally rendered review, without rerunning inference."""
import csv
import hashlib
import json
import re
import base64
from pathlib import Path
from collections import Counter

P=Path(__file__).resolve().parent
ROOT=P.parents[2]
WORK=ROOT/"artifacts/runs/sweep_26_6_37"
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def data(path):
    return json.loads(path.read_text("utf-8-sig"))
def table(name):
    with (P/(name+".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def verify():
    assert __debug__ and ROOT==Path.cwd()
    m=data(P/"inputs.json")
    baseline=data(P.parent/"muc_26_6_36/monitor.json")
    for f,h in m["sources"].items():
        assert sha(Path(f))==h,f
    for key,case in m["cases"].items():
        assert sha(Path(case["video"]))==case["sha"] and sha(Path(case["roi"]))==case["roi_sha"]
    assert len(m["traces"])==52
    total=0
    for hz in [2,8]:
        for name,case in m["cases"].items():
            configs=[]
            for view in ("full","crop"):
                tag=f"{hz}/{name}_{view}"
                path=WORK/(tag+".json")
                assert sha(path)==m["traces"][tag]
                run=data(path)
                cfg=run["result"]["configuration"]
                assert cfg.pop("roi_crop_enabled")==(view=="crop")
                configs.append(cfg)
                trace=run["trace"]
                total+=len(trace)
                assert [f["f"] for f in trace]==list(range(1,case["frames"]+1,24//hz))
                assert all(bool(f["crop"])==(view=="crop") for f in trace)
                if view=="full":
                    events=[dict(track_id=t["id"],frame=f["f"],box=t["b"]) for f in trace for t in f["tracks"] if t["alert"]]
                    assert events==baseline["runs"][f"{hz}/{name}"]["alerts"]
            assert configs[0]==configs[1]
    assert total==2560
    scores=table("scores")
    assert len(scores)==182 and len(table("summary"))==4
    for row in table("summary"):
        select=lambda i: i["hz"]==row["hz"] and i["view"]==row["view"]
        cnt=Counter(r["eval_result"] for r in scores if select(r))
        crop=row["view"]=="crop"
        assert (cnt["TP"],cnt["FN"],cnt["TN"],cnt["FP"])==(38,5,2,int(crop))
        assert abs(float(row["f1_score"])-2*cnt["TP"]/(2*cnt["TP"]+cnt["FN"]+cnt["FP"]))<1e-10
        events=[r for r in table("regression_events") if r["hz"]==row["hz"] and r["mode"]==row["view"]]
        assert len(events)==len({r["assigned"] for r in events})==15+int(crop)
        assert all(r["kind"]=="hit" for r in events)
    frames=table("frames")
    assert len(frames)==1400
    for r in table("diagnostics"):
        steps=[f for f in frames if all(f[k]==r[k] for k in ("hz","view","object_id"))]
        assert len(steps)==int(r["samples"])
        assert sum(f["observed"]=="True" for f in steps)==int(r["observed"])
        assert max(float(f["seconds"]) for f in steps)==float(r["max_seconds"])
        assert sum(f["reason"].startswith("CONF ") for f in steps)==int(r["conf_block"])
    html=(P/"index.html").read_text("utf8")
    assert html.count("<article")==8 and html.count("<details>")==7
    assert html.count('<i style=')==1120
    images=re.findall('base64,([^"]+)',html)
    assert len(images)==8
    for encoded in images:
        jpeg=base64.b64decode(encoded,validate=True)
        assert jpeg.startswith(b"\xff\xd8") and jpeg.endswith(b"\xff\xd9")
    for link in re.findall(r'\]\(([^)]+)\)',(P/"README.md").read_text("utf8")):
        file,_,anchor=link.partition("#")
        assert (P/file).is_file(),link
        if anchor:
            assert f'id="{anchor}"' in (P/file).read_text("utf8"),link
    print("OK · 52 runs · 26 paired configs · 2,560 inference steps · 182 scoring rows · 1,400 diagnostic rows · 8 images")

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    verify()
