"""Read-only recheck of monitor DBs and byte-for-byte export of selected original record JPEGs."""
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import shutil
from analyze34 import HERE, MODELS, RATES, table, write, sha, analyze

ROOT = HERE.parents[2]
WORK = ROOT/"artifacts/runs/sweep_26_6_34_1"
EXAMPLES = (
    (37,"B_11n","video_test","V1_OBJ_6"),
    (37,"B_12n","videotest4","V4_OBJ_5"),
    (37,"B_26n","videotest6","V6_OBJ_14"),
    (37,"B_26n","S01","01.7"),
    (33,"B_v8n","video_test3","V3_OBJ_16"),
    (33,"B_v8n","videotest6","V6_OBJ_11"),
    (37,"B_26n","videotest6","UNMATCHED"),
    (35,"B_26n","videotest5","UNMATCHED"),
    (31,"B_11n","videotest6","UNMATCHED"),
)


def audit(export=False):
    if not __debug__ or Path.cwd()!=ROOT:
        raise ValueError("Run from project root without -O")
    selected = analyze()[3]
    assert selected==37, "Refresh examples if the underlying study changes"
    meta = json.loads((HERE.parent/"muc_26_6_30/group_b/inputs.json").read_text("utf8"))
    events = table("events")
    examples = {}
    photos = 0
    for kind, source in (("monitor","writes"),("spot","spot")):
        proof = json.loads((HERE/(kind+".json")).read_text("utf8"))
        assert proof["app"]==sha(ROOT/"main.py") and proof["sweep"]==sha(HERE/"sweep.json")
        assert proof["monitor"]==sha(HERE.parent/"muc_26_6_26/monitor26.py")
        assert proof["script"]==sha(HERE/(kind+"34.py"))
        if kind=="spot":
            assert proof["wrapper"]==sha(HERE/"monitor34.py")
        else:
            assert proof["pct"]==selected
        rows = table(source)
        grid = {(selected,k,h,n) for k in MODELS for h in RATES for n in meta["cases"]}
        if kind=="spot":
            grid = {(33,"B_v8n",h,n) for h in RATES for n in meta["cases"]} | {
                (35,"B_26n",2,"videotest5"),(31,"B_11n",2,"videotest6")}
        assert len(rows)==len(proof["runs"])==len(grid)
        for r in rows:
            pct,k,h,n = int(r["pct"]),r["model"],int(r["hz"]),r["scene"]
            grid.remove((pct,k,h,n))
            tag = (f"{pct}/" if kind=="spot" else "")+f"{k}/{h}/{n}"
            run = proof["runs"][tag]
            case = meta["cases"][n]
            assert r["role"]==case["role"] and run["steps"]==case["frames"]*h//case["fps"]
            folder = (WORK/kind/tag/run["folder"]).resolve()
            assert folder.is_relative_to((WORK/kind/tag).resolve())
            db = folder/"isolated.db"
            assert sha(db)==r["db_sha"]==run["db_sha"],tag
            with closing(sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1",uri=True)) as conn:
                conn.row_factory = sqlite3.Row
                assert conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
                records = list(conn.execute("SELECT * FROM violations ORDER BY id"))
            expected = [e for e in events if float(e["threshold"])==pct/100 and e["model"]==k and
                        int(e["hz"])==h and e["scene"]==n]
            assert len(records)==len(expected)==int(r["saved"])==int(r["emitted"]) and int(r["dedup"])==0
            assert int(r["saved_hits"])==sum(e["kind"]=="hit" for e in expected)
            assert int(r["jpeg"])==3*len(records)
            for rec, e, alert, call, saved in zip(records,expected,run["alerts"],run["calls"],run["records"],strict=True):
                box = json.loads(e["bbox"])
                assert alert==dict(track_id=int(e["track"]),frame=int(e["frame"]),box=box)
                assert call["ok"] and call["saved"]==1 and call["duplicate"]==0
                assert rec["status"]=="pending" and rec["camera_id"]==Path(case["video"]).stem
                assert rec["track_id"]==int(e["track"])==call["id"]==saved["track"]
                assert [rec["bbox_"+s] for s in ("x1","y1","x2","y2")]==box==call["box"]==saved["box"]
                assert rec["id"]==saved["record"] and rec["evidence_sha256"]==saved["hash"]
                for col,digest in (("raw_image_path","raw_sha256"),("crop_image_path","crop_sha256"),
                                   ("full_image_path","evidence_sha256")):
                    f = Path(rec[col]).resolve()
                    assert f.is_relative_to(folder) and sha(f)==rec[digest], f
                    photos+=1
                key = (pct,k,n,e["assigned"])
                if h==2 and key in EXAMPLES:
                    assert key not in examples
                    photo = Path("examples")/("_".join(map(str,key))+".jpg")
                    if export:
                        (HERE/photo).parent.mkdir(exist_ok=True)
                        shutil.copyfile(f,HERE/photo)
                    assert sha(HERE/photo)==saved["hash"]
                    examples[key] = dict(pct=pct,model=k,hz=h,scene=n,ref=e["assigned"],frame=e["frame"],
                                         track=e["track"],mean=e["mean_at_alert"],roi=e["roi_pct"],kind=e["kind"],
                                         path=photo.as_posix(),sha256=saved["hash"])
        assert not grid
        print(kind, len(rows),"databases,",sum(int(r["saved"]) for r in rows),"records verified")
    print("Verified",photos,"original JPEG hashes,",len(examples),"copies")
    return [examples[k] for k in EXAMPLES]


if __name__=="__main__":
    write("examples",audit(export=True))