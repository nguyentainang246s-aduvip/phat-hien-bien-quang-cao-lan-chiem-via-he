"""Short unpaced laptop replay. No Pi or field acceptance is inferred."""
from bench import D, OUT, ROOT, PY, load, read, metadata, sha, setup, now, save, require
from unittest.mock import patch
import csv, os, sys, time, subprocess

def replay(run,mode,rep):
    setup()
    import psutil, onnxruntime as ort
    from deploy.pi4 import benchmark_pi4 as bp
    m=load(OUT/"inputs.json")
    v=m["video"]
    model=m["models"][run]
    require(sha(model["path"])==model["sha"],run)
    cfg=bp.load_settings()
    cfg["performance"]["frame_skip"]=11
    cfg["enhancements"]["roi_crop"]["enabled"]=mode=="crop"
    cfg["detector"]["onnx_path"]=model["path"]
    require(cfg["detector"]["device"]=="cpu","device")
    proc=psutil.Process()
    sizes=[]
    resources=[]
    latencies=[]
    cpu=[]
    sessions=[]
    orig_run=ort.InferenceSession.run
    orig_init=ort.InferenceSession.__init__
    def observe_init(self,path,sess_options=None,*args,**kwargs):
        opts=sess_options if sess_options is not None else ort.SessionOptions()
        opts.intra_op_num_threads=4
        opts.inter_op_num_threads=1
        orig_init(self,path,opts,*args,**kwargs)
        sessions.append(dict(path=str(path),providers=self.get_providers(),threads=self.get_session_options().intra_op_num_threads))
    def observe_run(self,outputs,feed,*args,**kwargs):
        shape=list(next(iter(feed.values())).shape)
        sizes.append(shape)
        return orig_run(self,outputs,feed,*args,**kwargs)
    def capture_metrics(frames,calls,elapsed,fps,skip,values,paced):
        latencies.extend(values)
        return original_metrics(frames,calls,elapsed,fps,skip,values,paced)
    original_metrics=bp.rate_metrics
    class Watch(bp.ResourceLog):
        def take(self,seconds,frames,calls,*,final=False):
            if final:
                cpu.append(time.process_time_ns())
            if final or not resources or calls>resources[-1][1]:
                resources.append([frames,calls,proc.memory_info().rss])
            super().take(seconds,frames,calls,final=final)
            if not frames and not final:
                cpu.append(time.process_time_ns())
    started=now()
    with patch.object(ort.InferenceSession,"__init__",observe_init),patch.object(ort.InferenceSession,"run",observe_run), \
         patch.object(bp,"rate_metrics",capture_metrics),patch.object(bp,"ResourceLog",Watch):
        result=bp.benchmark_profile(v["video"],v["roi"],model["path"],cfg,"Local CPU "+mode,640,11,
                                    max_frames=240,duration=None,pi4=False)
    require(len(cpu)==2 and cpu[1]>cpu[0],cpu)
    require(len(latencies)==len(sizes)==result["inference_count"]==20,result)
    require(result["source_frames"]==result["frames_processed"]==240 and result["source_fps"]==24,result)
    require(result["verified_records"]==result["confirmed_alerts_saved"]>0 and result["save_failures"]==0,result)
    require(result["configuration"]["roi_crop_enabled"]==(mode=="crop"),result)
    require(sessions and all(s["providers"]==["CPUExecutionProvider"] and s["threads"]==4 and
            os.path.samefile(s["path"],model["path"]) for s in sessions),sessions)
    require(all(s[:2]==[1,3] and max(s[2:]) in (640,960) for s in sizes),sizes)
    data=dict(run=run,mode=mode,rep=rep,pid=os.getpid(),started=started,ended=now(),sha=model["sha"],
              inputs_sha=sha(OUT/"inputs.json"),script_sha=sha(__file__),report=result,
              shapes=sizes,latency_ms=latencies,process_cpu_ns=cpu[1]-cpu[0],
              rss_frame_call_bytes=resources,sessions=sessions)
    save(OUT/f"video_{run}_{mode}_{rep}.json",data)
    print(run,mode,rep,result["infer_latency_p95_ms"],"ms",result["confirmed_alerts_saved"],"records",flush=True)

def launch():
    m=metadata()
    require(load(OUT/"inputs.json")==m,"Changed inputs")
    names=list(m["models"])
    for i in range(3):
        for j,k in enumerate(names[i:]+names[:i]):
            for mode in (("full","crop") if (i+j)%2==0 else ("crop","full")):
                dst=OUT/f"video_{k}_{mode}_{i+1}.json"
                if dst.exists():
                    require(load(dst)["inputs_sha"]==sha(OUT/"inputs.json") and
                            load(dst)["script_sha"]==sha(__file__),dst)
                    continue
                subprocess.run([PY,"-B","-X","utf8",str(D/"video.py"),k,mode,str(i+1)],check=True)
    require(metadata()==m,"Changed inputs")
    print("Video done",flush=True)

if __name__=="__main__":
    if len(sys.argv)==1:
        launch()
    else:
        replay(sys.argv[1],sys.argv[2],int(sys.argv[3]))
