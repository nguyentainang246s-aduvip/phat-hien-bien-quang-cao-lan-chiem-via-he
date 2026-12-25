"""Supplemental paired comparison. Does not alter protocol 26.3, labels, model or thresholds."""
from collections import Counter
from itertools import product
from pathlib import Path
import json
import sys
import numpy as np

D=Path(__file__).resolve().parent
R=D.parent
A=R/'muc_26_6_13'
B=R/'muc_26_6_17_D'
OLD=D.parents[2]/'artifacts/runs/report_26_6_17/D_bd6a53f7067b'
sys.path.insert(0,str(A))
from compare import count, iou, xywh
from scan import rows, sha, check, label, boxes, read, yaml, BASE

MODELS=('demo','D_26n')


def save(name, data):
    import csv
    with (D/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(data[0]))
        w.writeheader()
        w.writerows(data)


def locked(path):
    h,=[line.split()[0] for line in (path.parent/'SHA256SUMS').read_text(encoding='utf8').splitlines()
        if line.endswith('  '+path.name)]
    check(sha(path)==h,path)
    return path


def get_pair():
    lock=read(OLD/'done.json')
    for name in ('inputs.json','images.csv','demo_640.json','demo_960.json','D_26n_640.json','D_26n_960.json'):
        check(sha(OLD/name)==lock[name],name)
    meta=read(OLD/'inputs.json')
    gtfile=Path(meta['models']['B_26n']['path']).parent/'valid_gt.json'
    check(sha(gtfile)==meta['locked']['valid_gt'],'valid_gt.json')
    gt=read(gtfile)
    inv=rows(locked(A/'inventory.csv'))
    links=rows(locked(A/'links.csv'))
    versions=('v13_clean','v14_final')
    train={v:Counter(r['extended_group'] for r in inv if r['version']==v and r['split']=='train')
           for v in versions}
    valid={v:{r['name']:r for r in inv if r['version']==v and r['split']=='valid'} for v in versions}
    check([len(valid[v]) for v in versions]==[267,137],'validation count')
    check([sum(train[v].values()) for v in versions]==[2140,1030],'train count')
    check(len(gt['images'])==137 and len(gt['annotations'])==395,'GT')
    records=[]
    details=[]
    preds={(size,m):read(OLD/f'{m}_{size}.json') for size in (640,960) for m in MODELS}
    for im in gt['images']:
        n=im['file_name']
        prior,cur=[valid[v][n] for v in versions]
        group=cur['extended_group']
        check(prior['sha']==cur['sha']==sha(BASE/'v14_final/valid/images'/n),n)
        for v in versions:
            x,=[r for r in links if r['train']==v and r['valid']==n]
            check(x['group']==group and int(x['related'])==train[v][group] and int(x['exact'])==0,n)
            check(sha(label(v,'valid',n))==valid[v][n]['label'],n)
        check(train['v14_final'][group]==0,n)
        ann=[a for a in gt['annotations'] if a['image_id']==im['id']]
        small={a['id'] for a in ann if a['small']}
        for box,a in zip(boxes(label('v14_final','valid',n)),ann,strict=True):
            xy=[v*k for v,k in zip(xywh(box),[im['width'],im['height']]*2)]
            check(iou(xy,a['bbox'])>.999999 and (min(xy[2:])*640/max(im['width'],im['height'])<16)==a['small'],n)
        old_boxes=[[v*k for v,k in zip(xywh(box),[im["width"],im["height"]]*2)]
                   for box in boxes(label("v13_clean","valid",n))]
        for size in (640,960):
            (x,fp),(y,fpy)=[count(im,gt,preds[size,m]) for m in MODELS]
            if not train['v13_clean'][group]:
                for a in ann:
                    if a['small']:
                        best=max((iou(a['bbox'],b) for b in old_boxes),default=0)
                        details.append(dict(size=size,image=n,group=group,annotation=a['id'],
                                            label_file_changed=int(prior['label']!=cur['label']),
                                            gemini_prefix=int(n.startswith('Gemini_Generated_Image_')),
                                            max_legacy_iou=round(best,7),same_box=int(best>=.999),
                                            demo=int(a['id'] in x),d=int(a['id'] in y),bbox=json.dumps(a['bbox'])))
            records.append(dict(size=size,image=n,source=group,related=int(train['v13_clean'][group]>0),
                                changed=int(prior['label']!=cur['label']),boxes=len(ann),small=len(small),
                                demo_tp=len(x),demo_fp=fp,d_tp=len(y),d_fp=fpy,
                                demo_small=len(x&small),d_small=len(y&small),both=len(x&y),
                                demo_only=len(x-y),d_only=len(y-x),neither=len(ann)-len(x|y),
                                demo_only_small=len((x-y)&small),d_only_small=len((y-x)&small)))
    check(len({r['image'] for r in records})==137,'unique')
    check(len(details)==148,'small boxes')
    save('small_boxes',details)
    save('paired_images',records)
    return records


def ratio(x,y):
    return np.divide(100*x,y,out=np.full(np.shape(x),np.nan),where=y>0)


def image_stats(records):
    measured=rows(locked(B/'images.csv'))
    results=[]
    for size in (640,960):
        for subset in ['valid137','strict101','related36','strict_unchanged','strict_changed']:
            take={'valid137':lambda r:True,'strict101':lambda r:not r['related'],
                  'related36':lambda r:r['related'],'strict_unchanged':lambda r:not r['related'] and not r['changed'],
                  'strict_changed':lambda r:not r['related'] and r['changed']}[subset]
            rs=[r for r in records if r['size']==size and take(r)]
            groups=sorted({r['source'] for r in rs})
            keys=list(rs[0])[5:]
            a=np.array([[sum(r[k] for r in rs if r['source']==g) for k in keys] for g in groups],dtype=int)
            t=a.sum(axis=0)
            out=dict(size=size,subset=subset,images=len(rs),groups=len(a),**dict(zip(keys,t)))
            if subset in ['valid137','strict101']:
                for tag,m in zip(('demo','d'),MODELS):
                    ref,=[r for r in measured if r['model']==m and r['group']==subset and int(r['size'])==size]
                    check(all(out[tag+'_'+k]==int(ref[v]) for k,v in
                              [('tp','tp'),('fp','fp'),('small','small_tp')]),(m,subset))
                    check(out['boxes']==int(ref['tp'])+int(ref['fn']) and out['small']==int(ref['small_gt']),subset)
            draws=np.random.default_rng(42).integers(len(a),size=(10000,len(a)))
            sample=a[draws].sum(axis=1)
            def f1(x,k):
                return ratio(2*x[...,k],x[...,0]+x[...,k]+x[...,k+1])
            def recall(x,k):
                return ratio(x[...,k],x[...,1])
            for key,func,k,l in [('f1',f1,2,4),('small_recall',recall,6,7)]:
                delta=func(sample,k)-func(sample,l)
                valid=delta[np.isfinite(delta)]
                lo,hi=np.percentile(valid,[2.5,97.5])
                loo=func(t-a,k)-func(t-a,l)
                values={'demo':func(t,k),'d':func(t,l),'delta':func(t,k)-func(t,l),
                        'low':lo,'high':hi,'draws':len(valid),'loo_min':np.nanmin(loo),'loo_max':np.nanmax(loo)}
                out.update({key+'_'+name:round(float(v),4) for name,v in values.items()})
            results.append(out)
    save('image_groups',results)


def video_stats():
    clips=rows(D/'clips.csv')
    objects=rows(D/'objects.csv')
    summary=[]
    pairs=[]
    for hz in ['8','2']:
        videos=sorted({r['video'] for r in clips if r['hz']==hz})
        check(len(videos)==6,'clips')
        for v in videos:
            for m in MODELS:
                cl,=[r for r in clips if (r['hz'],r['video'],r['model'])==(hz,v,m)]
                c=Counter(r['result'].lower() for r in objects if (r['hz'],r['video'],r['model'])==(hz,v,m))
                check(all(c[k]==int(cl[k]) for k in ('tp','fp','fn','tn')),(hz,v,m))
        positive=[r for r in objects if r['hz']==hz and r['label']=='VIOLATION']
        check(len(positive)==86 and len({r['ref'] for r in positive})==43,hz)
        for r in positive:
            if r['model']!='demo':
                continue
            d,=[x for x in positive if x['model']=='D_26n' and x['ref']==r['ref']]
            pairs.append(dict(hz=hz,video=r['video'],ref=r['ref'],name=r['description'],small=r['small'],
                              demo=r['result'],d=d['result'],demo_s=r['confirmed_s'],d_s=d['confirmed_s']))
        for omitted in [[],*[ [v] for v in videos ],['videotesst2','video_test3']]:
            kept=[v for v in videos if v not in omitted]
            def array(m):
                index={r['video']:r for r in clips if r['hz']==hz and r['model']==m}
                return np.array([[int(index[v][k]) for k in ('tp','fp','fn')] for v in kept])
            def score(x):
                tp,fp,fn=x.T
                return ratio(2*tp,2*tp+fp+fn)
            a,b=map(array,MODELS)
            x,y=a.sum(axis=0),b.sum(axis=0)
            lo=hi=''
            n=0
            if len(omitted)!=1:
                idx=np.array(list(product(range(len(kept)),repeat=len(kept))))
                n=len(idx)
                delta=score(a[idx].sum(axis=1))-score(b[idx].sum(axis=1))
                lo,hi=np.round(np.percentile(delta,[2.5,97.5]),4)
            summary.append(dict(hz=hz,omitted='+'.join(omitted) or 'none',clips=len(kept),
                         demo_tp=x[0],demo_fp=x[1],demo_fn=x[2],d_tp=y[0],d_fp=y[1],d_fn=y[2],
                         demo_f1=round(float(score(x)),4),d_f1=round(float(score(y)),4),
                         delta=round(float(score(x)-score(y)),4),low=lo,high=hi,resamples=n))
    save('paired_video',pairs)
    save('video_groups',summary)


def protocol():
    params=rows(locked(R/'muc_26_6_15/parameters.csv'))
    check(len(params)==115 and {r['parameter'] for r in params if r['status']!='same'}==
          {'data','name','project','save_dir'},'parameters')
    proto=yaml.safe_load((R/'muc_26_3/protocol.yaml').read_bytes())
    check(not set(MODELS).intersection(proto['selection']['deployable_runs']),'protocol boundary')
    check(read(locked(B/'training.json'))['status']=='PASS','intake')
    base=read(OLD/'inputs.json')
    reports=[A/'inventory.csv',A/'links.csv',A/'training.csv',B/'training.json',B/'images.csv',B/'video.csv',
             R/'muc_26_6_19/summary.csv',R/'muc_26_6_19/truck.csv',R/'muc_26_6_15/parameters.csv']
    files={str(f.relative_to(R).as_posix()):sha(locked(f)) for f in reports}
    files['muc_26_6_13/compare.py']=sha(locked(A/'compare.py'))
    files['muc_26_6_13/scan.py']=sha(locked(A/'scan.py'))
    files['muc_26_6_11/score.py']=sha(locked(R/'muc_26_6_11/score.py'))
    out={'local_trace_archive':sha(D/'gt_traces.zip'),'scope':'laptop_demo','protocol_26_3':sha(R/'muc_26_3/protocol.yaml'),
         'registered':proto['selection']['deployable_runs'],'weights':{m:base['models'][m]['sha'] for m in MODELS},
         'settings_sha':base['settings_sha'],'report_inputs':files,'gt_v1_1':sha(Path(proto['video']['ground_truth'])),
         'previous_checks':sha(OLD/'done.json')}
    (D/'sources.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    protocol()
    image_stats(get_pair())
    video_stats()
    print('Verified paired image counts, validation lineage, GT video events and protocol boundary.')
