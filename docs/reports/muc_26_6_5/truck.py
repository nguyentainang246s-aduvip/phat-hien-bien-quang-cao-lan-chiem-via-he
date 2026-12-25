"""Link the manually reviewed S03 detections to tracks and the independent monitor runs."""
from collections import Counter
from capture import HERE, WORK, read, check, sha
from summarize import table, measure

# Fixed annotations from inspecting this specific video and all unassigned detections.
# Intervals describe the left edge of the visible truck box, in original pixels.
TRUCK_X={1:(630,670),13:(630,670),25:(630,670),37:(630,670),
         97:(630,680),109:(700,750),121:(790,830),145:(970,1000),169:(1160,1200)}
def classify(f,b):
    x,y,u,v=b[:4]
    if x>1230 and y>570 and v>=710 and f in (37,49,61,73,85,181,193,205,217):
        return "right_edge"
    if f in TRUCK_X and TRUCK_X[f][0]<=x<=TRUCK_X[f][1] and y>=400 and v>=600:
        return "truck"
    raise ValueError(("Needs visual review",f,b))

def run():
    data=read(HERE/"results.json")
    check(data["meta"]==read(WORK/"inputs.json"),"inputs")
    check(sha(data["meta"]["cases"]["S03"]["video"])==data["meta"]["cases"]["S03"]["sha"],"source")
    boxes={t["key"]:t["box"] for t in measure.targets("03")}
    def anchor(b):
        return measure.allocate(b[:4],boxes)[0]
    rows,steps,candidates=[],[],[]
    sessions=read(WORK/"sessions.json")
    check(len(sessions)==len(set(r["db"] for r in sessions))==8,"sessions")
    check({(r["mode"],r["model"]) for r in sessions}=={(r["mode"],r["model"]) for r in data["video"]},"coverage")
    for sess in sessions:
        model,mode=sess["model"],sess["mode"]
        head=dict(mode=mode,model=model)
        tag=f"{mode}/{model}/S03"
        path=WORK/(tag+".json")
        check(sha(path)==data["trace_index"]["files"][tag],tag)
        frames=read(path)["trace"]
        s=[]
        for f in frames:
            frame=f["f"]
            truck=[]
            for b in f["raw"]:
                if anchor(b) is None:
                    label=classify(frame,b)
                    candidates.append(dict(**head,frame=frame,time=f["t"],label=label,box=b[:4],score=b[4]))
                    if label=="truck":
                        truck.append(round(b[4],4))
            other=[t for t in f["tracks"] if anchor(t["b"]) is None]
            for t in other:
                check(t["b"][3]>645 and 615<t["b"][0]<700 and frame<=61,(tag,t))
            target=[t for t in f["tracks"] if anchor(t["b"])=="03.1"]
            check(len(target)<=1 and all(t["id"]>0 for t in target),target)
            item=target[0] if target else {}
            s.append(dict(**head,frame=frame,time=f["t"],size=f["size"],
                sign_raw=sum(anchor(b)=="03.1" for b in f["raw"]),
                sign_byte=sum(anchor(b)=="03.1" for b in f["byte"]),
                sign_status=("held" if item.get("coast") else "live") if item else "absent",
                sign_id=item.get("id"),sign_state=item.get("state"),sign_sec=item.get("sec"),
                sign_alert=item.get("alert",False),truck_scores=truck,
                truck_byte_ids=[int(b[4]) for b in f["byte"] if anchor(b) is None and classify(frame,b)=="truck"],
                truck_live_ids=[t["id"] for t in other if not t["coast"]],
                truck_held_ids=[t["id"] for t in other if t["coast"]],
                truck_confirmed=sum(t["state"]=="CONFIRMED" for t in other)))
        steps.extend(s)
        ids=[r["sign_id"] for r in s if r["sign_status"]=="live"]
        live=[r["frame"] for r in s if r["sign_status"]=="live"]
        pre=max(f for f in live if f<=73)
        back=min(f for f in live if f>121)
        check(all(f<=73 or f>121 for f in live),live)
        check(all(c["ok"] and c["saved"]==1 and not c["duplicate"] for c in sess["calls"]),tag)
        check(Counter((t["id"],tuple(t["b"])) for f in frames for t in f["tracks"] if t["alert"])==
              Counter((r["track"],tuple(r["box"])) for r in sess["records"])==
              Counter((c["id"],tuple(c["box"])) for c in sess["calls"]),tag)
        refs=Counter(anchor(r["box"]) for r in sess["records"])
        check(None not in refs and refs["03.1"]==1 and not any(r["truck_confirmed"] for r in s),tag)
        rows.append(dict(**head,truck_boxes=sum(len(r["truck_scores"]) for r in s),
              truck_frames=[r["frame"] for r in s if r["truck_scores"]],
              truck_byte_steps=sum(bool(r["truck_byte_ids"]) for r in s),
              truck_live_steps=sum(bool(r["truck_live_ids"]) for r in s),
              truck_confirmed=sum(r["truck_confirmed"] for r in s),
              last_live=pre,first_back=back,missed=len(s)-len(live),
              held=sum(r["sign_status"]=="held" for r in s),absent=sum(r["sign_status"]=="absent" for r in s),
              between_live_s=(back-pre)/24,after_f121_s=(back-121)/24,
              sign_ids=sorted(set(ids)),switches=sum(a!=b for a,b in zip(ids,ids[1:])),
              sign_alert_s=[r["time"] for r in s if r["sign_alert"]],db_count=len(sess["records"]),
              db_missed=sorted(set(boxes)-refs.keys()),duplicates=sum(n-1 for n in refs.values())))
    table("truck_steps.csv",steps)
    table("truck_candidates.csv",candidates)
    table("truck.csv",rows)
    print("OK",len(steps),Counter(c["label"] for c in candidates),sum(r["db_count"] for r in rows))
if __name__=="__main__":
    run()
