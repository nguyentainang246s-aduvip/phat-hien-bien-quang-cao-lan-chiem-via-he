"""Kiểm tra ngoại tuyến từ thư mục đã giải nén, chỉ dùng thư viện chuẩn Python."""
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
from math import isclose
from pathlib import Path
import sys


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(folder):
    if not __debug__:
        raise RuntimeError("Chạy không kèm -O để bật kiểm tra")
    info=load(folder/"input.json")
    assert info["source_type"]=="AI_GENERATED_LOOP" and info["source"]["scene"]==1
    assert info["frames"]==info["bgr_sha256_matches"]==info["fps"]*600==14400
    if (folder/info["file"]).exists():
        assert sha(folder/info["file"])==info["sha256"]
    paths=set()
    end=None
    for skip in (2,11):
        path=folder/f"skip{skip}"
        run,report,restart=(load(path/f"{name}.json") for name in ("run","summary","restart"))
        assert run["skip"]==report["skip"]==restart["skip"]==skip
        assert run["source_sha"]==info["sha256"]
        assert not end or datetime.fromisoformat(run["start"])>=end
        end=datetime.fromisoformat(run["finish"])
        assert sha(path/"samples.csv")==run["samples_sha256"]
        assert sha(path/"events.jsonl")==run["events_sha256"]
        assert sha(path/"detail_7.csv")==restart["trace_sha"]
        with (path/"samples.csv").open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        assert [int(r["frames"]) for r in rows]==list(range(240,14401,240))
        assert sum(int(r["steps"]) for r in rows)==report["steps"]==14400//(skip+1)
        elapsed=sum(float(r["interval_s"]) for r in rows)
        assert isclose(14400/elapsed,report["fps"])
        assert isclose(sum(float(r["cpu_s"]) for r in rows)*100/(elapsed*run["logical_cpus"]),report["cpu_pct"])
        for field in ("rss","private"):
            if report[field]:
                assert max(float(r[field+"_mib"]) for r in rows)==report[field]["sample_max"]
        events=report["audit"]["events"]
        assert len(events)==run["submitted"]
        seen=Counter(e["ref"] for e in events if e["new"])
        target=set(["01.4","01.5","01.6","01.7"])
        assert set(seen)<=target and all(v==1 for v in seen.values())
        assert report["criteria"]["coverage_pass"]==(set(seen)==target)
        assert sorted(target-set(seen))==report["criteria"]["missing"]
        assert report["failed"]==0 and report["audit"]["images"]==3*len(seen)
        assert restart["unchanged"] and restart["extra_jpg"]==0 and report["criteria"]["restart_pass"]
        assert {f"01.{e['index']}" for e in restart["events"] if e["duplicate"]}==set(seen)
        print(f"skip={skip}: {len(seen)}/4 signs | missing {sorted(target-set(seen))}")
        for e in events:
            if not e["new"]:
                continue
            assert set(e["images"])=={"raw","crops","records"}
            for rec in e["images"].values():
                image=(folder/rec["path"]).resolve()
                assert image.is_relative_to(path/"ev") and image not in paths
                assert sha(image)==rec["sha256"]
                paths.add(image)
    assert len(paths)==3*sum(load(folder/f"skip{s}"/"summary.json")["new"] for s in (2,11))
    for stem in ("diag_full","diag_crop"):
        comparison=load(folder/"skip11"/(stem+".json"))
        assert comparison["trace_sha"]==sha(folder/"skip11"/(stem+".csv"))
        assert comparison["frames"]==14400 and len(comparison["red_sign"])==60
    if (folder/"manifest.json").is_file():
        for name,expected in load(folder/"manifest.json").items():
            fp=(folder/name).resolve()
            assert fp.is_relative_to(folder) and sha(fp)==expected,name
    print(f"Integrity OK | 2 x 14400 frames, 120 intervals, {len(paths)//3} database rows, {len(paths)} JPEG files")


if __name__=="__main__":
    check(Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve())
