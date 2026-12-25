"""Compare both E2E ONNX files on the same frozen valid split. No test inference."""
from pathlib import Path
from collections import defaultdict
import json, sys, csv, time, hashlib
import cv2, numpy as np, onnxruntime as ort
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
W=ROOT/'artifacts/runs/report_26_6_11'
sys.path.insert(0,str(D.parent/'muc_26_4'))
import scoring26 as sc
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def main():
    cv2.setNumThreads(1)
    sc.torch.set_num_threads(1)
    meta=read(W/'inputs.json')
    m=read(D.parent/'muc_26_6_6/raw/inputs.json')
    models=meta['models']
    ref=next(r for r in read(D.parent/'muc_26_6_9/manifest.json')['states'] if r['run']=='B_26n')
    gtfile=Path(models['B_26n']['path']).parent/'valid_gt.json'
    sc.require(sha(gtfile)==ref['prediction_hashes']['valid_gt.json'],'GT')
    gt=read(gtfile)
    paths={Path(f).name:f for f,h in m['images'].items() if sha(f)==h}
    sc.require(len(paths)==len(gt['images'])==137 and all(Path(p).parent.as_posix()=='data/datasets/v14_final/valid/images' for p in paths.values()),'valid')
    old=Path('data/datasets/v13_clean/train/images')
    hashes={sha(p) for p in old.iterdir() if p.is_file()}
    overlap=[Path(p).name for p,h in m['images'].items() if h in hashes]
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    opts.inter_op_num_threads=1
    sess={}
    for k,s in models.items():
        sc.require(sha(s['path'])==s['sha'],k)
        sess[k]=ort.InferenceSession(s['path'],opts,providers=['CPUExecutionProvider'])
        sc.require(sess[k].get_providers()==['CPUExecutionProvider'],k)
    results=[]
    for size in (640,960):
        preds={k:[] for k in models}
        samples={k:[] for k in models}
        images=gt['images']
        for i,im in enumerate(images[:20]+images):
            frame=cv2.imread(paths[im['file_name']])
            sc.require(frame.shape[:2]==(im['height'],im['width']),'shape')
            order=list(models)
            if (i+(size==960))%2:order.reverse()
            for k in order:
                session=sess[k]
                name=session.get_inputs()[0].name
                start=time.perf_counter_ns()
                x,ctx=sc.letterbox(frame,size,114)
                y=session.run(None,{name:x})[0]
                rows=sc.decode(y,True,ctx,im,m['metrics'])
                ms=(time.perf_counter_ns()-start)/1e6
                if i>=20:
                    preds[k].extend(rows)
                    samples[k].append(ms)
        for k in models:
            result=sc.metrics(gt,preds[k],m['metrics'])
            if k=='B_26n':
                prior=read(D.parent/'muc_26_6_8/evidence.json')['models'][k]['images'][str(size)]
                sc.require(all(abs(float(prior[h])-v)<1e-9 for h,v in result.items()),result)
            sc.write(W/f'{k}_{size}.json',preds[k])
            results.append(dict(model=k,size=size,**result,p50_ms=float(np.median(samples[k])),
                p95_ms=float(np.percentile(samples[k],95)),samples_ms=samples[k],
                predictions_sha256=sha(W/f'{k}_{size}.json')))
            print(k,size,result,results[-1]['p50_ms'],flush=True)
    sc.write(W/'images.json',dict(results=results,exact_train_matches=overlap,
        old_train_unique_sha=len(hashes),warmup=20,threads=4,gt_sha256=sha(gtfile),driver=sha(__file__)))
if __name__=='__main__':main()
