"""Decide from development summaries only. No fitting, inference or test-set access."""
from math import isfinite


def valid_number(x, upper=float("inf")):
    return type(x) in (int, float) and isfinite(x) and 0 <= x <= upper


def pi_passes(edge, run):
    """A single paced profile, with provenance and RSS checked during report reduction."""
    hz = edge["fps"] / (1 + edge["skip"])
    ratio = 1 - edge["paced_tolerance"]
    required = ("actual_infer_hz", "effective_throughput_fps", "infer_latency_p95_ms",
                "rss_growth_mib", "confirmed_alerts_saved", "verified_records", "decoded_images")
    return (
        run.get("label") == "MEASURED_ON_PI4"
        and run.get("provenance_checked") is True
        and run.get("mode") == "paced"
        and run.get("providers") == [edge["provider"]]
        and run.get("frame_skip") == edge["skip"]
        and run.get("source_fps") == edge["fps"]
        and run.get("duration_requested_sec") == edge["duration_s"]
        and run.get("meets_file_rate") is True
        and all(valid_number(run.get(k)) for k in required)
        and run["actual_infer_hz"] >= hz*ratio
        and run["effective_throughput_fps"] >= edge["fps"]*ratio
        and run["infer_latency_p95_ms"] <= 1000/hz
        and run["rss_growth_mib"] <= edge["max_rss_growth_mib"]
        and run.get("throttled_nonzero") is False
        and run.get("save_failures") == edge["max_save_failures"]
        and run["confirmed_alerts_saved"] == run["verified_records"] > 0
        and run["decoded_images"] == 3*run["verified_records"]
    )


def eligible(p, r):
    edge, export = p["edge"], p["export"]
    if r.get("status") != "measured" or r.get("split") != "valid":
        return False
    if not all(valid_number(r.get(k), 1) for k in ("valid_ap", "valid_small_recall", "video_f1")):
        return False
    runs = r.get("pi_runs", [])
    return (
        r.get("six_clips_checked") is True and r.get("integrated") is True
        and r.get("truck_fp") == edge["max_confirmed_truck_fp"]
        and valid_number(r.get("max_abs_delta_ap"), export["max_abs_delta_ap"])
        and valid_number(r.get("max_abs_delta_small_recall"), export["max_abs_delta_small_recall"])
        and len(runs) == edge["repetitions"]
        and all(pi_passes(edge, run) for run in runs)
        and all(run.get("report_sha256") for run in runs)
        and len({run["report_sha256"] for run in runs}) == len(runs)
    )


def choose(p, summaries):
    """One row per B candidate, including a reason if unavailable. None = no Pi conclusion."""
    required = p["selection"]["deployable_runs"]
    if set(summaries) != set(required):
        raise ValueError("Missing or unexpected deployment run")
    ranking = []
    for name in required:
        row = summaries[name]
        if row.get("split") == "test":
            raise ValueError("Test rows cannot participate in selection")
        if row.get("status") != "measured":
            if row.get("status") not in ("failed", "unavailable") or not row.get("reason"):
                raise ValueError("Record missing evidence for "+name)
            continue
        if eligible(p, row):
            p95 = max(run["infer_latency_p95_ms"] for run in row["pi_runs"])
            ranking.append((-row["video_f1"], -row["valid_small_recall"], -row["valid_ap"], p95, name))
    return min(ranking)[-1] if ranking else None

