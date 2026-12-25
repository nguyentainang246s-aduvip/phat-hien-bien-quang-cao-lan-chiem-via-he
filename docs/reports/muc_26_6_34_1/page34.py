"""Generate a portable offline report. Images are actual monitor evidence."""
import json
from analyze34 import HERE, table


def render():
    data = {n:table(n) for n in ("summary","changes","options","examples")}
    extras = [r for r in table("events") if r["kind"]!="hit"]
    def key(r):
        return r["model"],r["hz"],r["scene"],r["track"]
    old = {key(r) for r in extras if float(r["threshold"])==.4}
    data["falseAlerts"] = [dict(pct=round(float(r["threshold"])*100), **r) for r in extras if key(r) not in old]
    raw = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    return (HERE/"template.html").read_text("utf8").replace("/*DATA*/",raw)


if __name__ == "__main__":
    (HERE/"index.html").write_text(render(),"utf8")