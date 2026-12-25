"""Inspect actual first-stage pair costs and downstream reasons on three GT anchors."""
from run35 import *
from collections import Counter

CASES=[("B_26n","videotest5","V5_OBJ_3"),("B_26n","videotest6","V6_OBJ_8"),("B_11n","video_test3","V3_OBJ_16")]


def diagnose(m,base,samples,name,k,n,ref):
    tag=f"{k}/2/{n}"
    boxes={r["key"]:r["box"] for r in scoring.references(n)}
    def here(b):
        return scoring.measure.allocate(b,boxes)[0]==ref
    original=v.TemporalVerifier.process_frame
    assoc=byte_tracker.BYTETracker._first_association
    costs=[]
    frames=[]
    def first(self,pool,dets,*args):
        d=self.get_dists(pool,dets)
        candidates=[(float(d[i,j]),int(t.track_id),float(x.score),j) for i,t in enumerate(pool)
                    for j,x in enumerate(dets) if here(x.xyxy)]
        out=assoc(self,pool,dets,*args)
        cost,tid,score,j=min(candidates) if candidates else (None,None,None,None)
        costs.append(dict(best_cost=cost,pool_id=tid,pair_conf=score,limit=self.args.match_thresh,
                          unmatched_high=j in out[1] if j is not None else None))
        return out
    def inspect(self,*a,**kw):
        verified=original(self,*a,**kw)
        valid=[t for t in verified if t["track_id"]>0 and not t.get("is_coasted") and here(t["box"])]
        t=max(valid,key=lambda x:scoring.measure.allocate(x["box"],boxes)[1],default={})
        rec=self.track_records.get(t.get("track_id"),{})
        vals=[c for _,c in rec.get("viol_confs",())]
        frames.append(dict(variant=name,model=k,scene=n,ref=ref,frame=1+12*len(frames),
             track=t.get("track_id"),seconds=t.get("violation_seconds"),reason=t.get("suspect_reason"),
             mean=sum(vals)/len(vals) if vals else None,observations=len(vals),
             status=t.get("temporal_status"),alert=t.get("is_new_alert")))
        return verified
    with patch.object(v.TemporalVerifier,"process_frame",inspect),patch.object(byte_tracker.BYTETracker,"_first_association",first):
        result,snap=run(m["cases"][n],m["models"][k]["path"],k,2,base[tag],samples[tag],name)
    for r,c,f in zip(frames,costs,result["trace"],strict=True):
        r.update(c,raw_peak=max((t[4] for t in f["raw"] if here(t[:4])),default=None),
                 byte_ids=[int(t[4]) for t in f["byte"] if here(t[:4])])
    return frames,snap


def main():
    m,samples,bases=load()
    snaps=json.loads(gzip.decompress((HERE/"tracks.json.gz").read_bytes()))
    rows=[]
    extra.update(read(HERE/"alternate.json"))
    for k,n,ref in CASES:
        for name in VAR:
            frames,snap=diagnose(m,bases,samples,name,k,n,ref)
            check(snap==snaps[name][f"{k}/2/{n}"],"trace")
            rows.extend(frames)
            blocked=[r["mean"] for r in frames if (r["reason"] or "").startswith("CONF")]
            print(ref,name,Counter((r["reason"] or "-").split()[0] for r in frames),max(blocked,default=None))
    scoring.csv_write(HERE/"diagnostics.csv",rows)


if __name__=="__main__":
    main()