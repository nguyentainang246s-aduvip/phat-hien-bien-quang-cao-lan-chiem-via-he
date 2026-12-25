"""Paired validation at 320. Reuse frozen scoring and cached within-image COCO matches."""
import sys, os, time, platform, zipfile
from pathlib import Path
from copy import deepcopy
from collections import defaultdict
from importlib.metadata import version
import numpy as np
import cv2
import onnx
import onnxruntime as ort
from review import read, sha, require, P, checked
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'muc_26_6_4'))
from bootstrap_B import PerImage, REF, sc
KEYS=('A_ssdlite','A_26n')
METRICS=('ap','small_recall')

def paired(gt,preds,base,saved):
    m=P['metrics']
    n=m['group_bootstrap_repetitions']
    images=defaultdict(list)
    small=defaultdict(int)
    for im in gt['images']:
        images[im['source_id']].append(im['id'])
    for a in gt['annotations']:
        small[a['image_id']]+=a['small']
    groups=sorted(images)
    require(len(groups)==73 and n==2000 and P['train']['seed']==42,'protocol')
    rng=np.random.default_rng(42)
    cache={k:PerImage(gt,preds[k],m) for k in KEYS}
    series=[]
    error=0.
    for i in range(n):
        draw=rng.choice(groups,size=len(groups),replace=True)
        ids=[j for g in draw for j in images[g]]
        count=sum(small[j] for j in ids)
        row={k:cache[k].score(ids,count) for k in KEYS}
        if i in REF:
            subset,ds=sc.grouped_sample(gt,preds,draw)
            for k in KEYS:
                ref=sc.metrics(subset,ds[k],m)
                error=max(error,*(abs(ref[t]-row[k][t]) for t in METRICS))
                require(error<1e-12,'bootstrap reference')
        series.append(row)
        if (i+1)%500==0:print('Bootstrap',i+1,flush=True)
    a,b=KEYS
    results={}
    for t in METRICS:
        values=[r[a][t]-r[b][t] for r in series if None not in (r[a][t],r[b][t])]
        results[t]=dict(valid_samples=len(values),delta=base[a][t]-base[b][t],
                        ci95=np.percentile(values,[2.5,97.5]).tolist())
    print(results,flush=True)
    sc.write(saved/'bootstrap_samples.json',series)
    sc.write(saved/'bootstrap_320_onnx.json',dict(left=a,right=b,seed=42,groups=len(groups),draws=n,
             metrics=results,max_reference_error=error,reference_draws=[i+1 for i in REF],
             pycocotools=version('pycocotools'),numpy=np.__version__))

def measure(gt,paths,base,saved):
    archive=D.parents[2]/'data/datasets/v14_final.zip'
    checked(archive,P['dataset']['sha256'])
    cv2.setNumThreads(1)
    sc.torch.set_num_threads(2)
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    opts.inter_op_num_threads=1
    sessions={}
    info={}
    for k,path in paths.items():
        graph=onnx.load(path,load_external_data=False)
        require(all(t.data_location==0 for t in graph.graph.initializer),k)
        onnx.checker.check_model(graph)
        session=ort.InferenceSession(graph.SerializeToString(),opts,providers=['CPUExecutionProvider'])
        inp=session.get_inputs()[0]
        require(inp.type=='tensor(float)' and session.get_providers()==['CPUExecutionProvider'],k)
        sessions[k]=(session,inp.name)
        info[k]=dict(sha256=sha(path),bytes=path.stat().st_size,input_shape=inp.shape,
                     opsets={o.domain:o.version for o in graph.opset_import})
    photos=gt['images']
    samples={k:[] for k in KEYS}
    detections={k:[] for k in KEYS}
    with zipfile.ZipFile(archive) as z:
        for i,im in enumerate(photos[:10]+photos):
            frame=cv2.imdecode(np.frombuffer(z.read('valid/images/'+im['file_name']),np.uint8),cv2.IMREAD_COLOR)
            arr,meta=sc.letterbox(frame,320,114)
            for k in (KEYS[::-1] if i%2 else KEYS):
                session,name=sessions[k]
                feed={name:arr}
                t=time.perf_counter_ns()
                raw=session.run(None,feed)[0]
                ms=(time.perf_counter_ns()-t)/1e6
                rows=sc.decode(raw,True,meta,im,P['metrics'])
                if i>=10:
                    samples[k].append(ms)
                    detections[k].extend(rows)
    for k in KEYS:
        scores=sc.metrics(deepcopy(gt),detections[k],P['metrics'])
        delta={t:v-base[k][t] for t,v in scores.items()}
        info[k].update(local=scores,delta=delta,median_ms=float(np.median(samples[k])),
                       p95_ms=float(np.percentile(samples[k],95)),n=len(samples[k]))
        print(k,info[k],flush=True)
    cpu=platform.processor()
    if os.name=='nt':
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as handle:
            cpu=winreg.QueryValueEx(handle,'ProcessorNameString')[0].strip()
    sc.write(saved/'timing_320.json',dict(scope='HOST_CPU_ORT_ONLY',cpu=cpu,platform=platform.platform(),
        ort=ort.__version__,opencv=cv2.__version__,provider='CPUExecutionProvider',warmup=10,intra=2,inter=1,
        order='alternate, SSDLite first on even 0-based iterations',models=info,samples_ms=samples,
        image_ids=[im['id'] for im in photos]))

def compare(root,manifest,run_measure,run_bootstrap,saved):
    paths,base,preds={},{},{}
    gt=None
    for k in KEYS:
        s=next(s for s in manifest['states'] if s['run']==k)
        f=root/s['path']/s['directory']
        paths[k]=f/'best.onnx'
        truth=read(f/'valid_gt.json')
        require(gt is None or gt==truth,'different labels')
        gt=truth
        preds[k]=read(f/'valid_320_onnx.json')
        base[k]=read(f/'metrics.json')['valid']['320']['onnx']
    if run_measure: measure(gt,paths,base,saved)
    if run_bootstrap: paired(gt,preds,base,saved)
