"""Exercise the two shortlisted settings with actual ONNX, main.py and isolated evidence."""
from experiment38 import *
import monitor26
import uuid
import ast

def table(name):
    with (HERE/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def run(hz, name, mode, model, folder):
    head=dict(hz=hz,mode=mode,scene=name)
    def relevant(row):
        return row["hz"]==str(hz) and row["scene"]==name and row["mode"]==mode
    expected=[dict(track_id=int(r["track"]),box=ast.literal_eval(r["box"]),frame=int(r["frame"]))
              for r in table("alerts") if relevant(r)]
    events=[]
    tables=defaultdict(list)
    track=ObjectTracker.track
    process=TemporalVerifier.process_frame
    challenge=Challenge(mode,model,head,tables)
    if mode=="roi640":
        process=assisted(process,challenge)
    idx=0
    def watch(self,frame,*args,**kwargs):
        nonlocal idx
        challenge.tracker=self
        # Monitor draws the polygon after track(); keep the unannotated input.
        challenge.frame=frame.copy()
        challenge.f=idx*(24//hz)+1
        idx+=1
        return track(self,frame,*args,**kwargs)
    def verify(self,items,checker,polygons,current_timestamp,**kwargs):
        check(self.min_avg_confidence==VARIANTS[mode],"wrong gate")
        challenge.items,challenge.now=items,current_timestamp
        result=process(self,items,checker,polygons,current_timestamp=current_timestamp,**kwargs)
        events.extend(dict(track_id=t["track_id"],box=list(t["box"]),frame=challenge.f) for t in result if t["is_new_alert"])
        return result
    cli=monitor26.app.main
    def invoke(args):
        return cli([*args,"--min-avg-conf",str(VARIANTS[mode])])
    with patch.object(monitor26.app,"main",invoke),patch.object(ObjectTracker,"track",watch),patch.object(TemporalVerifier,"process_frame",verify):
        res=monitor26.run(folder/mode/str(hz)/name,META["cases"][name],"B_11n",dict(path=prev.resolve_model_path(ev.load_settings())),hz,dict(diag=dict(alerts=expected)))
    check(idx==META["cases"][name]["frames"]*hz//24 and events==expected and len(res["records"])==len(expected),head)
    check([int(r["frame"]) for r in table("calls") if relevant(r)]==[r["frame"] for r in tables["calls"]],head)
    print(head,idx,len(events),flush=True)
    return dict(**head,samples=idx,calls=len(tables["calls"]),saved=len(events),jpeg=3*len(events),db=res["db_sha"],
                path=(folder/mode/str(hz)/name).relative_to(ROOT).as_posix())

if __name__=="__main__":
    setup()
    folder=WORK/("monitor_"+uuid.uuid4().hex)
    model=YOLO(prev.resolve_model_path(ev.load_settings()),task="detect")
    rows=[]
    for hz in (2,8):
        for name in META["cases"]:
            rows.append(run(hz,name,"roi640",model,folder))
            if name in ("video_test","videotest6"):
                rows.append(run(hz,name,"conf0.375",model,folder))
    write("monitor",rows)
