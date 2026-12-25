"""Cross-check report tables, event accounting and the embedded interactive data."""
import json
from collections import Counter

from compare30 import HERE, GROUP, AUDIT, MODELS, RATES, check, read, sha, table, collect, ev


def csv_match(file, expected):
    rows = table(HERE/file)
    check(rows == [{k:str(v) for k,v in row.items()} for row in expected], file)


def main():
    totals, clips, events, tables = collect()
    csv_match("summary.csv",totals)
    csv_match("per_clip.csv",clips)
    csv_match("alerts.csv",events)
    page = (HERE/"index.html").read_text("utf8")
    data, _ = json.JSONDecoder().raw_decode(page.split("const D=",1)[1])
    check(data["summary"] == totals and data["clips"] == clips and data["truck"] == tables["truck"]
          and data["timeline"] == tables["timeline"] and len(data["pics"])==19
          and data["fps"] == [r for r in events if r["role"]=="gt" and r["kind"]!="hit"], "HTML")
    source = read(AUDIT)["runs"]
    for k in MODELS:
        v = source[k]["valid"]["640"]["onnx"]
        check(data["valid"][k] == v["small_tp"] and v["small_gt"] == 127,k)
    for t in totals:
        k,h = t["model"],t["hz"]
        def group(rows):
            return [r for r in rows if r["model"]==k and int(r["hz"])==h]
        cases = group(clips)
        check(len(cases)==13 and {r["scene"] for r in cases} == ev.CLIPS, k)
        check(t["steps"] == 128*h == t["n640"]+t["n960"], "Thiếu bước")
        c = Counter(r["eval_result"].lower() for r in group(tables["official"]))
        check(c["tp"]+c["fn"]==43 and abs(t["f1"]-2*t["precision"]*t["recall"]/
              (t["precision"]+t["recall"]))<1e-12 and all(
              c[j]==sum(r[j] for r in cases if r["role"]=="gt")==t[j] for j in ("tp","fp","fn","tn")), "GT")
        rows = group(events)
        check(len(rows)==t["emitted"]==t["saved"]+t["dedup"] and t["saved"]*3==t["jpeg"], "Ghi")
        for role, key in (("gt","gt_saved_hits"),("regression","reg_hits")):
            hits = [r for r in rows if r["role"]==role and r["kind"]=="hit"]
            check(len({(r["scene"],r["assigned"]) for r in hits})==len(hits), "Lặp biển")
            check((sum(r["saved"] for r in hits) if role=="gt" else len(hits)) == t[key], key)
        check(len(group(data["items"]))==45 and
              set(map(int,data["traces"][f"{k}/{h}"])) == set(data["frames"]), "Lỗi chi tiết")
    print("OK · 4 ONNX · 2 nhịp · 104 trace · 104 phiên monitor · 360 lượt nhãn GT · 13 mốc S03")
    print("OK ·",sum(t["steps"] for t in totals),"bước suy luận ở pha ghi trace ·", len(events),
          "cảnh báo ·",sum(t["saved"] for t in totals),"hồ sơ ·",sum(t["jpeg"] for t in totals),"ảnh")
    print("SHA-256 group_b/checksums.json",sha(GROUP/"checksums.json"))


if __name__ == "__main__":
    main()
