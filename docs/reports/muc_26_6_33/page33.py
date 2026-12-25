"""Generate an offline per-target diagnostic including the verifier decisions."""
import csv,json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def load(name):
    with (HERE/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def render():
    data={n:load(n) for n in ("summary","misses","steps")}
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    text=(HERE/"template.html").read_text("utf8").replace("/*DATA*/",raw)
    (HERE/"index.html").write_text(text,"utf8")

if __name__=="__main__":
    render()
