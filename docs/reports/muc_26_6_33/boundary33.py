"""Inspect an ambiguous 3.00 s display using unrounded record values."""
from probe33 import *
from analyze33 import write

def inspect():
    m=inputs()
    tag="B_12n/2/S01"
    v.cv2.setNumThreads(1)
    v.torch.set_num_threads(1)
    v.torch.set_num_interop_threads(1)
    decide=v.TemporalVerifier._confirm_threshold_reached
    detail=[]
    def decision(self,record):
        ok=decide(self,record)
        if record["track_id"]==9:
            detail.append(dict(frame=1+(self.current_frame_index-1)*12,step=self.current_frame_index,
                               seconds=record["observed_seconds"],valid=len(record["valid_steps"]),
                               window=min(self.observation_window,self.current_frame_index-record["first_step"]+1),
                               passed=ok,ts=self._last_time))
        return ok
    with patch.object(v.TemporalVerifier,"_confirm_threshold_reached",decision):
        trace,obs=rerun(m,tag)
    with zipfile.ZipFile(PRE/"traces.zip") as z:
        check(trace==json.loads(z.read(tag+".json"))["trace"],tag)
    for row in detail:
        row["frame"]=round(row["ts"]*24)
        check(any(t["id"]==9 and t["sec"]==round(row["seconds"],2) for f in trace if f["f"]==row["frame"] for t in f["tracks"]),row)
    check(any(r["frame"]==205 for r in detail),"frame")
    write(HERE/"boundary.csv",detail)
    print(detail[-4:])


if __name__=="__main__":
    inspect()
