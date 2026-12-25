"""Cross-check saved rows with original scoring and independent percentile arithmetic."""
import csv
from itertools import combinations
from statistics import quantiles
from bootstrap_B import HERE, KEYS, METRICS, Path, inputs, json, math, np, sc, sha, sys

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/"Downloads"
gt,preds,p,point,inputs_record = inputs(folder)
meta = json.loads((HERE/"manifest.json").read_bytes())
for name,h in meta["sha256"].items():
    sc.require(sha((HERE/name).read_bytes())==h,name)
sc.require(all(meta[k]==v for k,v in inputs_record.items()),"Different input files")
series = json.loads((HERE/"bootstrap_samples.json").read_bytes())
results = json.loads((HERE/"bootstrap_640_onnx.json").read_bytes())
sc.require(len(series)==2000 and len(results)==12,"Rows")
groups = sorted(set(x["source_id"] for x in gt["images"]))
rng = np.random.default_rng(42)
checks = (17,349,709,1200,1571,1948)
sc.require(set(checks).isdisjoint(meta["reference_draws_1_based"]),"Use separate draws")
errors = []
for i,row in enumerate(series,1):
    draw = rng.choice(groups,size=73,replace=True)
    if i in checks:
        subset,ds = sc.grouped_sample(gt,preds,draw)
        for key in KEYS:
            scores = sc.metrics(subset,ds[key],p["metrics"])
            for m in METRICS:
                errors.append(abs(scores[m]-row[key][m]))
sc.require(max(errors)<1e-12,"Metric disagreement")
with (HERE/"ci95_B.csv").open(encoding="utf-8-sig") as s:
    table = list(csv.DictReader(s))
sc.require(len(table)==12,"CSV length")
for a,b in combinations(KEYS,2):
    for m in METRICS:
        def match(r):
            return (r["left"],r["right"],r["metric"])==(a,b,m)
        saved, = filter(match,results)
        human, = filter(match,table)
        values = [row[a][m]-row[b][m] for row in series if row[a][m] is not None and row[b][m] is not None]
        sc.require(len(values)==int(human["valid_samples"])==saved["valid_samples"],"Count")
        cut = quantiles(values,n=40,method="inclusive")
        truth = (point[a][m]-point[b][m],cut[0],cut[-1])
        for ref,x,y in zip(truth,(saved["delta"],*saved["ci95"]),("delta_pp","lower95_pp","upper95_pp")):
            sc.require(math.isclose(ref,x,abs_tol=1e-12,rel_tol=0) and
                       math.isclose(ref*100,float(human[y]),abs_tol=1e-10,rel_tol=0),y)
print("Verified inputs and output hashes. Extra draws",checks,"max error",max(errors))
print("Verified 12/12 point estimates, sample counts and percentile intervals.")
print("Intervals including zero",sum(r["ci95"][0]<=0<=r["ci95"][1] for r in results))
