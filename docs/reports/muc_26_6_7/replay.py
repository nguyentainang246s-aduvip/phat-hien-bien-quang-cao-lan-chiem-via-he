"""Reproduce the 26.6.5 traces against the revised tracker and the same read-only inputs."""
import hashlib, json, sys, zipfile, gc
from unittest.mock import patch
from revision import check_version
from measure import D, META, TRACKER, load, require, save, sha
BASE=D.parent/"muc_26_6_5"
sys.path.insert(0,str(BASE))
import capture as cap

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compare():
    check_version()
    old=load(BASE/"results.json")
    meta=old["meta"]
    require(meta["script"]==sha(BASE/"capture.py"),"capture")
    for name,h in meta["inputs"].items():
        require(h==(META["files"][TRACKER] if name==TRACKER else sha(name)),name)
    for case in meta["cases"].values():
        require(sha(case["video"])==case["sha"] and sha(case["roi"])==case["roi_sha"],case["video"])
    require(all(sha(v["path"])==v["sha"]==META["models"][k]["sha"] for k,v in meta["models"].items()),"models")
    cap.cv2.setNumThreads(1)
    def norm(x):
        return json.loads(json.dumps(x,default=lambda x:x.item(),allow_nan=False))
    def signature(x):
        return digest(json.dumps(x,sort_keys=True,allow_nan=False).encode())
    init=cap.ort.InferenceSession.__init__
    def observe(self,*a,**kw):
        init(self,*a,**kw)
        sessions.append(self.get_providers())
    target=D/"replay.json"
    ident=dict(tracker=sha(TRACKER),driver=sha(__file__),reference=sha(BASE/"results.json"),
               archive=sha(BASE/"traces.zip"))
    data=load(target) if target.exists() else dict(inputs=ident,runs={})
    require(data["inputs"]==ident,"changed replay inputs")
    files=old["trace_index"]["files"]
    with zipfile.ZipFile(BASE/"traces.zip") as z:
        for tag,h in files.items():
            payload=z.read(tag+".json")
            require(digest(payload)==h,tag)
            if tag in data["runs"]:
                continue
            before=json.loads(payload)
            mode,key,vid=tag.split("/")
            sessions=[]
            with patch.object(cap.ort.InferenceSession,"__init__",observe):
                after=cap.clip(meta["cases"][vid],meta["models"][key]["path"],mode=="crop")
            require(sessions==[["CPUExecutionProvider"]],(tag,sessions))
            trace=norm(after["trace"])
            alerts=norm(after["diag"]["alerts"])
            require(before["trace"]==trace and before["diag"]["alerts"]==alerts and
                    before["ort_calls"]==after["ort_calls"]==len(trace),tag)
            data["runs"][tag]=dict(steps=len(trace),alerts=len(alerts),sessions=len(sessions),
                trace_sha=signature(trace),reference_trace_sha=signature(before["trace"]))
            save(target,data)
            print("OK",len(data["runs"]),tag,flush=True)
            gc.collect()
    require(len(data["runs"])==len(files)==104,"coverage")
    check_version()

if __name__=="__main__":
    compare()
