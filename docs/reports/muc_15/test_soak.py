"""Ca âm cho các phép tính và đối chiếu hồi quy riêng của mục 15."""
import json
from pathlib import Path
import csv

import pytest
from analyze import criteria, interval, memory, profile, reference, samples, slope
from prepare import read, sha

HERE = Path(__file__).resolve().parent


@pytest.mark.parametrize("stem",["diag_full","diag_crop"])
def test_long_comparison(stem):
    folder=HERE/"skip11"
    data=json.loads(read(folder/f"{stem}.json"))
    assert data["trace_sha"]==sha(folder/f"{stem}.csv")
    assert data["frames"]==14400 and data["original_rows"]==0 and data["skip"]==11
    assert bool(data["crop_box"])==(stem=="diag_crop")
    assert len(data["red_sign"])==60
    assert data["extra_jpg"]==3*data["final_rows"]
    with (folder/f"{stem}.csv").open(encoding="utf-8-sig",newline="") as f:
        points=[r for r in csv.DictReader(f) if r["coasted"]=="0"]
    assert len(points)==sum(r["live"] for r in data["red_sign"])
    assert len({p["frame"] for p in points})==len(points)
    assert all(float(p["rolling_conf"])>=0.40 and float(p["seconds"])>=3
               for p in points if p["state"]=="CONFIRMED")
    if stem=="diag_full":
        original=samples(folder/"samples.csv")
        assert all(d["live"]==r["live_7"] and d["states"].get("CONFIRMED",0)==r["confirmed_7"]
                   for r,d in zip(original,data["red_sign"],strict=True))


def test_clock_weighted_not_mean_of_fps():
    def segment(t,cpu):
        return dict(interval_s=t,steps=80,cpu_s=cpu,rss_mib=450,track_ms=20,max_track_ms=50,
                    new=0,duplicate=0,failed=0)
    m=interval([segment(10,8),segment(20,16)],8)
    assert m["fps"]==16 and m["cpu_pct"]==10
    assert m["ai_hz"]==pytest.approx(160/30)


def test_exclude_warmup_and_use_wall_minutes():
    rows=[dict(elapsed_s=n*12,rss_mib=900 if n<=6 else 400+n*0.5) for n in range(1,61)]
    d=memory(rows,"rss_mib")
    assert d["sample_max"]==900 and d["delta"]==24
    assert d["slope_mib_per_wall_minute"]==pytest.approx(2.5)
    assert slope([5,30,110],[430]*3)==0


def test_missing_memory_is_not_zero():
    assert memory([dict(private_mib=None)]*60,"private_mib") is None


def test_dedup_success_does_not_imply_four_signs():
    audit={"events":[dict(ref="01.4",new=1,delivered=True,failed=0)]}
    replay=dict(events=[dict(index=4,ok=True,duplicate=1,new=0,errors=0)],unchanged=True,extra_jpg=0)
    score=criteria(audit,replay)
    assert score["restart_pass"] and score["no_duplicate_pass"]
    assert not score["coverage_pass"] and score["missing"]==["01.5","01.6","01.7"]


def test_four_rows_may_hide_a_repeat():
    saved=[dict(ref=f"01.{i}",new=1,delivered=True,failed=0) for i in (4,5,6,4)]
    score=criteria({"events":saved},dict(events=[],unchanged=True,extra_jpg=0))
    assert not score["coverage_pass"] and not score["no_duplicate_pass"]
    assert score["repeated_rows"]==1 and score["missing"]==["01.7"]


def test_ambiguous_or_unmatched_box_needs_review():
    ref=[("a",(0,0,40,40)),("b",(4,4,44,44))]
    for box in ((0,0,40,40),(100,100,120,120)):
        with pytest.raises(ValueError):
            reference(box,ref)


@pytest.mark.parametrize("skip",[2,11])
def test_profile_snapshot(skip):
    d=HERE/f"skip{skip}"
    meta=json.loads(read(d/"run.json"))
    summary=json.loads(read(d/"summary.json"))
    assert sha(d/"samples.csv")==meta["samples_sha256"]
    assert sha(d/"events.jsonl")==meta["events_sha256"]
    rows=samples(d/"samples.csv")
    expected=profile(rows,meta)
    for k,v in expected.items():
        assert v==summary[k]
    assert summary["steps"]==14400//(skip+1)
    assert summary["frames"]==14400
    assert summary["new"]==summary["audit"]["pending"]>0
    assert summary["audit"]["images"]==3*summary["new"]
    target=summary["criteria"]
    assert target["coverage_pass"]==(set(target["stored"])=={"01.4","01.5","01.6","01.7"})
    assert target["no_duplicate_pass"] and target["write_pass"]
    assert summary["audit"]["expected_once"]==target["coverage_pass"]
    assert summary["failed"]==0
    with pytest.raises(ValueError):
        profile(rows[:-1],meta)
    rows[18]["elapsed_s"]+=0.2
    with pytest.raises(ValueError):
        profile(rows,meta)


@pytest.mark.parametrize("skip",[2,11])
def test_restart_and_live_counts(skip):
    folder=HERE/f"skip{skip}"
    replay=json.loads(read(folder/"restart.json"))
    assert replay["unchanged"] and replay["extra_jpg"]==0
    report=json.loads(read(folder/"summary.json"))
    assert report["criteria"]["restart_pass"]
    assert {f"01.{e['index']}" for e in replay["events"] if e["duplicate"]}==set(report["criteria"]["stored"])
    assert all(e["ok"] and e["duplicate"] and not e["errors"] and not e["new"] for e in replay["events"])
    assert sha(folder/"detail_7.csv")==replay["trace_sha"]
    series=samples(folder/"samples.csv")
    for observation in replay["red_sign"]:
        row=series[observation["cycle"]-1]
        assert observation["live"]==row["live_7"]
        assert observation["states"].get("CONFIRMED",0)==row["confirmed_7"]
