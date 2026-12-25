"""Probe isolated tracks in pixel units with the same spatial/temporal gates as the app."""
from pathlib import Path
import sys,json,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"src"))
from utils.config_loader import build_checker_from_settings,build_verifier_from_settings,load_settings

V=json.loads((HERE/"plan.json").read_text("utf8"))["variants"]
ROI=[[(0,0),(1280,0),(1280,720),(0,720)]]

def run():
    rows=[]
    cases={"jitter":[0,1,2,4,6,8,10],"drift":[1,2,3,5,8,10,12,15,20,25,30,35,40,45,60,90],
           "push_stop":[60],"shrink":[.5],"carry":[60,90]}
    for name,opts in V.items():
        cfg=load_settings()
        cfg["enhancements"]["motion_filter"].update(opts)
        chk=build_checker_from_settings(cfg)
        for hz in (2,8):
            for width,height in ((24,40),(96,180),(180,240)):
                for kind,values in cases.items():
                    for amp in values:
                        v=build_verifier_from_settings(cfg,source_fps=hz)
                        alerts=[]
                        moving=0
                        peak=0
                        for i in range(8*hz+1):
                            t=i/hz
                            x,y=150,180
                            if kind=="jitter":
                                x+=amp*(1 if i%2 else -1)
                            if kind=="drift":
                                x+=round(amp*t)
                            if kind=="push_stop":
                                x+=round(amp*min(4,t))
                            if kind=="carry":
                                x+=round(amp*t)
                                y+=round(5*(1 if int(t*2)%2 else -1))
                            h=height//2 if kind=="shrink" and int(t*2)%2 else height
                            box=(x,y,x+width,y+h)
                            items=v.process_frame([dict(box=box,measured_box=box,track_id=1,conf=.95)],
                                                 chk,ROI,current_timestamp=t)
                            obj=items[0]
                            assert obj["spatial_res"]["is_violation"]
                            moving+=obj["is_moving"]
                            peak=max(peak,obj["violation_seconds"])
                            if obj["is_new_alert"]:
                                assert not obj["is_moving"] and obj["violation_seconds"]+1e-9>=3
                                alerts.append(t)
                        ok=(len(alerts)==1 if kind in ("jitter","shrink") else
                            len(alerts)==1 and alerts[0]>=7 if kind=="push_stop" else not alerts)
                        rows.append(dict(variant=name,hz=hz,width=width,height=height,scenario=kind,
                            amplitude=amp,moving=moving,peak=round(peak,3),alerts=len(alerts),
                            first=alerts[0] if alerts else None,ok=ok))
    return rows


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    rows=run()
    with (HERE/"controls.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows),"controlled sequences")