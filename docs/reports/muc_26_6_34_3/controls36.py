"""Controlled probes, separated from the video scores. No files in src are modified."""
from pathlib import Path
import sys,json,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"src"))
from utils.config_loader import build_checker_from_settings,build_verifier_from_settings,load_settings

V=json.loads((HERE/"plan.json").read_text("utf8"))["variants"]
ROI=[[(0,0),(600,0),(600,600),(0,600)]]


def run():
    rows=[]
    for name,opts in V.items():
        cfg=load_settings()
        cfg["temporal"].update(opts)
        chk=build_checker_from_settings(cfg)
        for hz in (2,8):
            def probe(kind,gap):
                v=build_verifier_from_settings(cfg,source_fps=hz)
                alerts=[]
                def step(i,mode="live"):
                    x=320 if mode=="other" else 100
                    objects=[] if mode=="absent" else [dict(box=(x,100,x+80,240),track_id=1,
                        conf=.95,is_coasted=(mode=="held"))]
                    items=v.process_frame(objects,chk,ROI,current_timestamp=i/hz)
                    if items and items[0]["is_new_alert"]:
                        assert objects and mode not in ("held","absent")
                        alerts.append(i/hz)
                    return v.track_records.get(1,{}).get("observed_seconds",0)
                after=None
                before=None
                if kind=="brief_stop":
                    for i in range(int(2.5*hz)+1):
                        step(i)
                    for i in range(int(2.5*hz)+1,8*hz):
                        step(i,"absent")
                    assert bool(alerts)==(v.confirm_seconds<=2.5)
                elif kind=="sparse":
                    for i in range(15*hz):
                        step(i,"absent" if i%3==2 else "live")
                else:
                    last=round((v.confirm_seconds-1/hz)*hz)
                    for i in range(last+1):
                        before=step(i)
                    assert not alerts
                    end=last+round(gap*hz)
                    if kind!="no_call":
                        for j in range(last+1,end):
                            sec=step(j,"held" if kind=="held" else "absent")
                            assert sec<=before and not alerts
                    after=step(end,"other" if kind=="other" else "live")
                    if kind!="no_call":
                        assert not alerts and after<=before
                        if gap>v.max_observation_gap_seconds or kind=="other":
                            assert after==0
                        else:
                            assert after==before
                    else:
                        assert after<=before+1/hz+1e-9
                    if kind in ("held","absent"):
                        for j in range(end+1,end+6*hz):
                            step(j)
                        assert len(alerts)==1
                rows.append(dict(variant=name,hz=hz,scenario=kind,gap=gap,before=before,after=after,
                                 alerts=len(alerts),first=alerts[0] if alerts else None))
            for kind in ("brief_stop","sparse"):
                probe(kind,None)
            for kind in ("held","absent","other","no_call"):
                for gap in (1,1.5,2,2.5,3,3.5):
                    probe(kind,gap)
    return rows


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    rows=run()
    with (HERE/"controls.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows),"controlled sequences OK")