"""Paired CPU benchmark. No calls to training, dashboard or production persistence."""
from pathlib import Path
import argparse
import contextlib
import csv
import gc
import json
import os
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREV = HERE.parent/'muc_26_6_11'
DEST = ROOT/'artifacts/runs/report_26_6_17'
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'artifacts/runs/verify_26_4_local'))
sys.path.insert(0, str(PREV))
import paired
import score
from images import sc, cv2, np, ort, sha, read
from paired import check


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False),encoding='utf8')
    tmp.replace(path)


def freeze():
    meta=paired.inputs()
    gtfile=Path(meta['models']['B_26n']['path']).parent/'valid_gt.json'
    ref=next(x for x in read(HERE.parent/'muc_26_6_9/manifest.json')['states'] if x['run']=='B_26n')
    check(sha(gtfile)==ref['prediction_hashes']['valid_gt.json'],'valid GT')
    gt=read(gtfile)
    raw=read(HERE.parent/'muc_26_6_6/raw/inputs.json')
    paths={Path(f).name:f for f,h in raw['images'].items()
           if Path(f).parent.as_posix()=='data/datasets/v14_final/valid/images' and sha(f)==h}
    check(len(paths)==len(gt['images'])==137 and len(gt['annotations'])==395,'valid 137')
    links=HERE.parent/'muc_26_6_13/links.csv'
    expected=next(l.split()[0] for l in (links.parent/'SHA256SUMS').read_text().splitlines() if l.endswith('  links.csv'))
    check(sha(links)==expected,'links.csv')
    with links.open(encoding='utf-8-sig') as f:
        strict={r['valid'] for r in csv.DictReader(f) if r['train']=='v13_clean' and not int(r['related'])}
    check(len(strict)==101 and strict<=paths.keys(),'strict 101')
    meta['locked']={'valid_gt':sha(gtfile),'links':sha(links),'scoring':sha(sc.__file__),
                    'video_scoring':sha(score.__file__),'driver':sha(__file__)}
    return meta,gt,paths,strict,raw['metrics']


def subset(gt,pred,strict):
    images=[x for x in gt['images'] if x['file_name'] in strict]
    ids={x['id'] for x in images}
    return dict(gt,images=images,annotations=[x for x in gt['annotations'] if x['image_id'] in ids]),[
        x for x in pred if x['image_id'] in ids]


def bench(out,meta,gt,paths,strict,metrics):
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    opts.inter_op_num_threads=1
    sessions={}
    for k,v in meta['models'].items():
        s=ort.InferenceSession(v['path'],opts,providers=['CPUExecutionProvider'])
        check(s.get_providers()==['CPUExecutionProvider'] and len(s.get_inputs())==1 and
              s.get_inputs()[0].type=='tensor(float)' and len(s.get_outputs())==1,k)
        sessions[k]=s
    rows=[]
    for size in (640,960):
        samples={k:[] for k in sessions}
        preds={k:[] for k in sessions}
        for i,im in enumerate(gt['images'][:20]+gt['images']):
            frame=cv2.imread(paths[im['file_name']])
            check(frame.shape[:2]==(im['height'],im['width']),'shape')
            keys=list(sessions)
            shift=(i+int(size==960))%len(keys)
            for k in keys[shift:]+keys[:shift]:
                sess=sessions[k]
                name=sess.get_inputs()[0].name
                start=time.perf_counter_ns()
                x,ctx=sc.letterbox(frame,size,114)
                y=sess.run(None,{name:x})[0]
                check(y.shape==(1,300,6) and np.isfinite(y).all(),k)
                result=sc.decode(y,True,ctx,im,metrics)
                ms=(time.perf_counter_ns()-start)/1e6
                if i>=20:
                    preds[k].extend(result)
                    samples[k].append(ms)
        for k,pred in preds.items():
            save(out/f'{k}_{size}.json',pred)
            for group,(g,p) in [('valid137',(gt,pred)),('strict101',subset(gt,pred,strict))]:
                r=sc.metrics(g,p,metrics)
                row=dict(model=k,size=size,group=group,images=len(g['images']),**r,p50_ms=None,p95_ms=None)
                if group=='valid137':
                    row.update(p50_ms=float(np.median(samples[k])),p95_ms=float(np.percentile(samples[k],95)))
                rows.append(row)
                print(k,size,group,r['ap'],r['tp'],r['fp'],r['fn'],flush=True)
        save(out/f'times_{size}.json',samples)
    return rows


def video(out,meta):
    totals,clips,items=[],[],[]
    for k,m in meta['models'].items():
        data={}
        for v,c in meta['cases'].items():
            if c['role']!='gt' and v!='S03':
                continue
            with (out/'engine.log').open('a',encoding='utf8') as log,contextlib.redirect_stdout(log):
                x=paired.clip(c,m['path'],False,2)
            check(x['ort_calls']==len(x['trace'])==80 and not x['diag']['roi_crop_count'],v)
            check(all(not t['coast'] for f in x['trace'] for t in f['tracks'] if t['alert']),v)
            save(out/k/(v+'.json'),x)
            if c['role']=='gt':
                loaded=read(out/k/(v+'.json'))
                loaded['result']['tracks']={int(i):t for i,t in loaded['result']['tracks'].items()}
                data[v]=loaded
            print(k,v,len(x['diag']['alerts']),flush=True)
            gc.collect()
        check(len(data)==6,'six videos')
        row,per,objs=score.gt_metrics(meta,'full',k,data,2)
        totals.append(row)
        clips.extend(per)
        items.extend(objs)
    return totals,clips,items


def validate(rows,totals,old,archive):
    for r in rows:
        if r['group']!='valid137':
            continue
        if r['model']=='D_26n':
            ref=archive['valid'][str(r['size'])]['onnx']
        else:
            ref=next(x for x in old['images'] if x['size']==r['size'] and x['model']==r['model'])
        check(all(abs(ref[k]-r[k])<1e-7 for k in ('ap','ap50','tp','fp','fn','small_tp')),
              ('ONNX drift',r,ref))
    for r in totals:
        if r['model']!='D_26n':
            ref=next(x for x in old['video'] if x['profile']=='skip2' and x['mode']=='full' and x['model']==r['model'])
            check(all(ref[k]==r[k] for k in ('tp','fp','fn','tn','small_tp','alerts')),('video drift',r))


def run(args):
    cv2.setNumThreads(1)
    sc.torch.set_num_threads(1)
    meta,gt,paths,strict,metrics=freeze()
    reference=read(PREV/'results.json')
    check(meta['models']==reference['models'],'baselines')
    archive=None
    if args.zip:
        from intake import inspect_zip
        archive,model=inspect_zip(args.zip,gt,sc,DEST)
        print('D_26n',archive['status'],flush=True)
        if args.check_only:
            print(json.dumps(archive['training'],ensure_ascii=False))
            return
        check(archive['status']=='PASS','PT/ONNX conversion outside protocol')
        meta['models']['D_26n']=model
    else:
        check(not args.check_only,'--check-only requires --zip')
    slug='reference' if not archive else 'D_'+archive['zip_sha256'][:12]
    out=DEST/(slug+('_'+str(time.time_ns()) if args.repeat else ''))
    if out.exists():
        raise SystemExit('Đã có thư mục kết quả. Dùng --repeat để tạo lượt đo mới.')
    out.mkdir(parents=True)
    save(out/'inputs.json',meta)
    if archive:
        save(out/'intake.json',archive)
    rows=bench(out,meta,gt,paths,strict,metrics)
    totals,clips,items=video(out,meta)
    validate(rows,totals,reference,archive)
    after=freeze()[0]
    if archive:
        check(sha(model['path'])==model['sha'] and sha(args.zip)==archive['zip_sha256'],'D changed')
        after['models']['D_26n']=model
    check(after==meta,'input drift')
    for name,table in [('images',rows),('video',totals),('clips',clips),('objects',items)]:
        (out/(name+'.csv')).write_bytes(score.text_csv(table))
    save(out/'results.json',dict(images=rows,video=totals,clips=clips,objects=items))
    from report17 import render
    render(out,gt,strict)
    save(out/'done.json',{p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file() and p.name!='done.json'})
    print('OK',out/'index.html')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    choice=parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--zip',type=lambda p:Path(p).resolve())
    choice.add_argument('--baseline',action='store_true')
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--repeat',action='store_true')
    run(parser.parse_args())
