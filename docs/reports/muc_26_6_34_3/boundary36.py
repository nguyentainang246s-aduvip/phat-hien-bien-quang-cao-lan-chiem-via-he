"""Apply the existing long-gap regression test to isolated, in-memory configurations."""
import sys, csv, traceback
from unittest.mock import patch
from controls36 import HERE,V
sys.path.insert(0,str(HERE.parents[2]/"tests"))
import test_observation_time as tests


def compare():
    rows=[]
    for name in ("base","gap10","gap20","gap25","gap30"):
        cfg=tests.load_settings()
        cfg["temporal"].update(V[name])
        with patch.object(tests,"load_settings",return_value=cfg):
            for hz in (2,8):
                for kind in ("coast","missing","no_call"):
                    try:
                        tests.test_long_gap_needs_fresh_evidence_and_motion_history(hz,kind)
                        result,line="pass",""
                    except AssertionError as exc:
                        f=traceback.extract_tb(exc.__traceback__)[-1]
                        if not f.filename.endswith("test_observation_time.py") or not f.line.startswith("assert "):
                            raise
                        result,line="fail",str(f.lineno)
                    rows.append(dict(variant=name,hz=str(hz),kind=kind,result=result,line=line))
    return rows


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    rows=compare()
    with (HERE/"boundary.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows),"cases, incompatible configurations:")
    for row in rows:
        if row["result"]!="pass":
            print(*row.values())