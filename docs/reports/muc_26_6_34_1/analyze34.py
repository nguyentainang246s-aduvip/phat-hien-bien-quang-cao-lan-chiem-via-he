"""Choose a development setting by the rule in plan.json. Re-read raw scores."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE/"plan.json").read_text("utf8"))
GRID, MODELS = PLAN["percent"], PLAN["models"]
RATES = [PLAN["primary_hz"], PLAN["sensitivity_hz"]]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(name, folder=HERE):
    with (folder/(name+".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (HERE/(name+".csv")).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def index():
    proof = json.loads((HERE/"sweep.json").read_text("utf8"))
    if proof["plan"] != sha(HERE/"plan.json") or proof["source"] != PLAN["checksums_sha256"]:
        raise ValueError("Plan or input changed")
    groups = defaultdict(lambda:defaultdict(list))
    for name, digest in proof["outputs"].items():
        if sha(HERE/(name+".csv")) != digest:
            raise ValueError(name)
        for r in table(name):
            key = (round(100*float(r["threshold"])),r["model"],int(r["hz"]))
            groups[key][name].append(r)
    if set(groups) != {(p,k,h) for p in GRID for k in MODELS for h in RATES}:
        raise ValueError("Incomplete grid")
    return groups


def decisions(g):
    # Match errors individually. A new error cannot compensate for an old one.
    return dict(
        correct={r["object_id"] for r in g["official"] if r["eval_result"] == "TP"},
        fp=Counter((r["video_id"],r["object_id"],r["matched_track_id"]) for r in g["official"]
                   if r["eval_result"] == "FP"),
        hits={(r["scene"],r["assigned"]) for r in g["events"] if r["kind"] == "hit"},
        extras=Counter((r["scene"],r["track"],r["assigned"],r["kind"]) for r in g["events"]
                       if r["kind"] != "hit"),
        repeats=Counter((r["scene"],r["ref"]) for r in g["events"] if r["repeat_at_positive"] == "True"))


def gate(before, after):
    b, a = decisions(before), decisions(after)
    why = []
    if b["correct"] - a["correct"]:
        why.append("lost_tp")
    if b["hits"] - a["hits"]:
        why.append("lost_hit")
    for field in ("fp","extras","repeats"):
        if a[field] - b[field]:
            why.append("new_"+field)
    truck, = after["truck"]
    if int(truck["truck_alerts"]):
        why.append("truck")
    if not truck["id_pre"] or truck["id_pre"] != truck["id_back"] or len(json.loads(truck["alert_s"])) != 1:
        why.append("sign_03.1")
    return why


def diff(before, after):
    # Include shifted frames as well as new/missing events.
    def rows(g):
        return {(r["scene"],r["ref"]):r for r in g["items"]}
    def hits(g):
        return {(r["scene"],r["assigned"]):r for r in g["events"] if r["kind"] == "hit"}
    b, a = rows(before), rows(after)
    prev, now = hits(before), hits(after)
    if set(b) != set(a) or len(a) != 74:
        raise ValueError("labels")
    for key, r in a.items():
        p, q = prev.get(key,{}), now.get(key,{})
        old = b[key]
        if old["verdict"] != r["verdict"] or old["emitted"] != r["emitted"] or p.get("frame") != q.get("frame"):
            yield dict(role=r["role"],scene=r["scene"],ref=r["ref"],name=r["name"],small=r["small"],
                       old=old["verdict"],new=r["verdict"],old_emitted=old["emitted"],emitted=r["emitted"],
                       old_frame=p.get("frame"),frame=q.get("frame"),time=q.get("time"),track=q.get("track"),
                       mean_at_alert=q.get("mean_at_alert"),samples=q.get("samples_at_alert"))


def choose(summary):
    # The same gate must pass for every model and both rates. Only 2 Hz contributes to gain.
    options = []
    for p in GRID:
        rows = [r for r in summary if r["pct"] == p]
        if len(rows) != len(MODELS)*len(RATES):
            raise ValueError("Missing row")
        reasons = [f'{r["model"]}/{r["hz"]}: {r["flags"]}' for r in rows if r["flags"]]
        d = dict(pct=p, eligible=int(not reasons), reasons=" | ".join(reasons))
        for h in RATES:
            sub = [r for r in rows if r["hz"] == h]
            for field in ("gain","fp_delta","reg_delta","extras_delta"):
                d[f"{field}_{h}hz"] = sum(r[field] for r in sub)
        options.append(d)
    best = max((d["gain_2hz"],d["pct"]) for d in options if d["eligible"])[1]
    for d in options:
        d["selected"] = int(d["pct"] == best)
    return options, best


def analyze():
    groups = index()
    summary, changes = [], []
    for (p,k,h), g in groups.items():
        base = groups[40,k,h]
        gt, reg, truck = (g[n][0] for n in ("gt","regression","truck"))
        bg, br = (base[n][0] for n in ("gt","regression"))
        def excess(r):
            return int(r["alerts"])-int(r["hits"])
        head = dict(pct=p,model=k,hz=h)
        summary.append(dict(**head, **{f:int(gt[f]) for f in
            ("tp","fp","fn","tn","small_tp","hits","event_fp","event_fn","duplicates","spatial_repeats")},
            precision=float(gt["precision"]),recall=float(gt["recall"]),f1=float(gt["f1"]),
            gain=int(gt["tp"])-int(bg["tp"]),fp_delta=int(gt["fp"])-int(bg["fp"]),
            reg_hits=int(reg["hits"]),reg_extra=excess(reg),reg_delta=int(reg["hits"])-int(br["hits"]),
            extras_delta=excess(gt)+excess(reg)-excess(bg)-excess(br),
            truck=int(truck["truck_alerts"]),flags=",".join(gate(base,g))))
        changes.extend(dict(**head,**r) for r in diff(base,g))
    options, best = choose(summary)
    return summary, changes, options, best


if __name__ == "__main__":
    summary, changes, options, best = analyze()
    write("summary", summary)
    write("changes", changes)
    write("options", options)
    print("Candidate", best)
    for r in options:
        print(r["pct"],r["gain_2hz"],r["gain_8hz"],r["reasons"])
    for r in summary:
        if r["pct"] == best:
            print(r["model"],r["hz"],r["tp"],r["fp"],r["fn"],r["f1"],r["small_tp"],r["reg_hits"])