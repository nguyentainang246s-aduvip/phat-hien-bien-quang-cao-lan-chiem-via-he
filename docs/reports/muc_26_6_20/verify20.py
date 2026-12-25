"""Recompute counts and intervals independently from saved CSVs. Requires numpy."""
from itertools import product
from pathlib import Path
from collections import Counter
import csv
import json
import hashlib
from zipfile import ZipFile
import sys
import numpy as np

D=Path(__file__).resolve().parent
ROOT=D.parents[2]


def rows(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(str(label))


def close(value, ref):
    require(abs(value-float(ref))<0.000051,(value,ref))


def percentiles(values,row,pre=''):
    valid=values[np.isfinite(values)]
    lo,hi=np.percentile(valid,[2.5,97.5])
    close(lo,row[pre+'low'])
    close(hi,row[pre+'high'])


def images():
    data=rows('paired_images')
    detail=rows('small_boxes')
    groups=rows('image_groups')
    require(len(data)==274 and len(groups)==10 and len(detail)==148,'coverage')
    for size in ('640','960'):
        sample=[r for r in data if r['size']==size]
        require(len({r['image'] for r in sample})==137,'images')
        for im in sample:
            require(sum(int(im[k]) for k in ('both','demo_only','d_only','neither'))==int(im['boxes']),im)
            for k in ('demo','d'):
                require(int(im['both'])+int(im[k+'_only'])==int(im[k+'_tp']),im)
                if im['related']=='0':
                    objs=[r for r in detail if r['size']==size and r['image']==im['image']]
                    require(len(objs)==int(im['small']) and sum(int(r[k]) for r in objs)==int(im[k+'_small']),im)
        for row in (r for r in groups if r['size']==size):
            subset=row['subset']
            part=[r for r in sample if {'valid137':True,'strict101':r['related']=='0',
                  'related36':r['related']=='1','strict_unchanged':r['related']==r['changed']=='0',
                  'strict_changed':r['related']=='0' and r['changed']=='1'}[subset]]
            labels=sorted({r['source'] for r in part})
            n=len(labels)
            require((n,len(part))==(int(row['groups']),int(row['images'])),row)
            for k in list(sample[0])[5:]:
                require(sum(int(r[k]) for r in part)==int(row[k]),k)
            keys=('boxes','demo_tp','demo_fp','d_tp','d_fp','small','demo_small','d_small')
            x=np.zeros((n,len(keys)),dtype=np.int64)
            for obj in part:
                x[labels.index(obj['source'])]+=np.array([int(obj[k]) for k in keys])
            draws=np.random.default_rng(42).integers(n,size=(10000,n))
            weights=np.array([np.bincount(draw,minlength=n) for draw in draws])
            totals=np.vstack((x.sum(0),x.sum(0)-x,weights@x)).T
            gt,a,fa,b,fb,small,sa,sb=totals
            with np.errstate(invalid='ignore'):
                for metric,first,second in [('f1_',200*a/(gt+a+fa),200*b/(gt+b+fb)),
                                             ('small_recall_',100*sa/small,100*sb/small)]:
                    delta=first-second
                    close(first[0],row[metric+'demo'])
                    close(second[0],row[metric+'d'])
                    close(delta[0],row[metric+'delta'])
                    close(np.nanmin(delta[1:n+1]),row[metric+'loo_min'])
                    close(np.nanmax(delta[1:n+1]),row[metric+'loo_max'])
                    percentiles(delta[n+1:],row,metric)


def videos(local):
    obj,per,stats=map(rows,['objects','clips','video_groups'])
    require(len(per)==24 and len(stats)==16 and len(rows('paired_video'))==86,'GT rows')
    for c in per:
        same=[r for r in obj if all(c[k]==r[k] for k in ('hz','model','video'))]
        count=Counter(r['result'].lower() for r in same)
        require(all(int(c[k])==count[k] for k in ('tp','fp','fn','tn')),c)
        require(int(c['alerts'])==count['tp']+count['fp'],c)
    for r in stats:
        v=sorted({c['video'] for c in per}-set(r['omitted'].split('+')))
        n=len(v)
        require(n==int(r['clips']),r)
        idx=np.array(list(product(range(n),repeat=n))) if n!=5 else np.empty((0,n),dtype=int)
        require(len(idx)==int(r['resamples']),r)
        result=[]
        for key,m in [('demo','demo'),('d','D_26n')]:
            by={c['video']:c for c in per if c['model']==m and c['hz']==r['hz']}
            a=np.array([[int(by[z][k]) for k in ['tp','fp','fn']] for z in v])
            tp,fp,fn=np.vstack((a.sum(0),a[idx].sum(1))).T
            require([tp[0],fp[0],fn[0]]==[int(r[key+'_'+k]) for k in ['tp','fp','fn']],r)
            f=200*tp/(2*tp+fp+fn)
            close(f[0],r[key+'_f1'])
            result.append(f)
        diff=result[0]-result[1]
        close(diff[0],r['delta'])
        if len(idx):
            percentiles(diff[1:],r)
    if local:
        with ZipFile(D/'gt_traces.zip') as z:
            require(len(z.namelist())==24 and z.testzip() is None,'GT archive')
            for c in per:
                run=json.loads(z.read('/'.join(c[k] for k in ('hz','model','video'))+'.json'))
                trace=run['trace']
                require([f['f'] for f in trace]==list(range(1,241,24//int(c['hz']))),c)
                actual=Counter((a['id'],f['t']) for f in trace for a in f['tracks'] if a['alert'])
                expected=Counter((int(r['track']),float(r['alert_s'])) for r in obj
                                 if r['alert_s'] and all(r[k]==c[k] for k in ['hz','model','video']))
                require(actual==expected,c)


def main():
    local='--local' in sys.argv
    for line in (D/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        h,name=line.split('  ',1)
        require(digest(D/name)==h,name)
    if local:
        m=json.loads((D/'sources.json').read_bytes())
        require(digest(D/'gt_traces.zip')==m['local_trace_archive'],'GT trace checksum')
        require(digest(ROOT/'models/best.onnx')==m['weights']['demo'],'active model')
        require(digest(ROOT/'configs/settings.yaml')==m['settings_sha'],'settings')
        require(digest(ROOT/'configs/ground_truth/v1.1/labels.json')==m['gt_v1_1'],'labels')
        require(digest(D.parent/'muc_26_3/protocol.yaml')==m['protocol_26_3'],'protocol')
        for f,h in m['report_inputs'].items():
            require(digest(D.parent/f)==h,f)
    images()
    videos(local)
    print('PASS: 274 image rows, 148 small-box rows, 10 group analyses, 24 video runs, 16 video subsets.',
          'Local evidence verified.' if local else 'CSV snapshot verified.')


if __name__=='__main__':
    main()
