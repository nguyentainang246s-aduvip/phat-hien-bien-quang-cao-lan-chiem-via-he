"""Check the complete capture grid before replay, including partial experiments."""
from pathlib import Path
from video26 import check, read, sha, cases, bench, RATES, ROOT, validate


def verify(out, require_models=False):
    check(__debug__ and Path.cwd()==ROOT, "Chạy từ thư mục dự án, không dùng -O")
    check(read(out/"capture.json")==dict(inputs=sha(out/"inputs.json"),index=sha(out/"index.json")),
          "Sai mã băm đầu vào hoặc chỉ mục")
    meta, index=read(out/"inputs.json"),read(out/"index.json")
    pool=cases()
    check(meta["mode"] in ("trial","audited") and meta["cases"] and meta["models"] and
          meta["rates"] and len(set(meta["rates"]))==len(meta["rates"]) and
          set(meta["rates"])<=set(RATES) and set(meta["models"])<=set(bench.PROFILES) and
          all(pool.get(k)==v for k,v in meta["cases"].items()), "Sai tập đầu vào")
    if require_models or meta["mode"]=="audited":
        for key,m in meta["models"].items():
            pack=Path(m["path"]).parent.parent
            spec=bench.verify_package(pack)
            check(sha(pack/"manifest.json")==meta["pack_sha"] and spec["mode"]==meta["mode"] and
                  spec["audit_sha256"]==meta["audit_sha"] and spec["models"][key]["sha256"]==m["sha"]
                  and sha(Path(m["path"]))==m["sha"],key)
    check(all(sha(Path(p))==h for p,h in meta["config"].items()), "Mã nguồn hoặc cấu hình đã đổi")
    check(set(index)=={f"{k}/{r}/{n}.json" for k in meta["models"] for r in meta["rates"]
                      for n in meta["cases"]}, "Thiếu hoặc thừa lượt")
    for name,h in index.items():
        check(sha(out/name)==h,name)
    return meta


def load_run(out,meta,key,hz,name):
    x=read(out/f"{key}/{hz}/{name}.json")
    validate(x,meta["cases"][name],key,meta["models"][key]["path"],hz)
    return x
