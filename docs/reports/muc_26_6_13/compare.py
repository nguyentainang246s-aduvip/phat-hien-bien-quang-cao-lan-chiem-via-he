"""Paired, exploratory comparison on the same validation images only."""
from scan import (D,R,OLD,NEW,MID,BASE,rows,read,save,table,check,sha,label,boxes,
                  Counter,np,yaml,Path)
from zipfile import ZipFile
from scipy.optimize import linear_sum_assignment
import pickletools

P=R/'muc_26_6_11'
M=read(P/'results.json')['models']
B=Path(M['B_26n']['path']).parents[1]
A=D.parents[2]/'artifacts/experiments/model_comparison/results/yolo26n_960'


def config():
    trained=read(B/'trained.json')
    check(sha(A/'weights/best.pt')==sha(Path('models/best.pt')), 'demo checkpoint')
    check(sha(B/'B_26n/weights/best.pt')==trained['best_sha256'], 'B checkpoint')
    check(read(B/'run.json')['dataset']==yaml.safe_load((R/'muc_26_3/protocol.yaml').read_bytes())['dataset']['sha256'],'archive')
    args=[]
    for v,path,key in [(OLD,A,'demo'),(NEW,B/'B_26n','B_26n')]:
        check(sha(Path(M[key]['path']))==M[key]['sha'],key)
        cfg=yaml.safe_load((path/'args.yaml').read_bytes())
        history=rows(path/'results.csv')
        with ZipFile(path/'weights/best.pt') as z:
            data=z.read(next(n for n in z.namelist() if n.endswith('/data.pkl')))
            check(any(value=='8.4.152' for _,value,_ in pickletools.genops(data)),key)
        peak=max(history,key=lambda r:float(r['metrics/mAP50-95(B)']))
        cfg.update(log_epochs=len(history),native_peak_epoch=peak['epoch'],
                   native_peak=peak['metrics/mAP50-95(B)'],checkpoint=sha(path/'weights/best.pt'),
                   onnx=M[key]['sha'],nominal_accumulation=max(1,round(cfg['nbs']/cfg['batch'])))
        args.append(cfg)
    table('training.csv',[dict(parameter=k,demo=str(args[0].get(k,'(absent)')),
                                B_26n=str(args[1].get(k,'(absent)'))) for k in sorted(args[0].keys()|args[1].keys())])


def iou(a,b):
    x,y,w,h=a
    u,v,p,q=b
    m=max(0,min(x+w,u+p)-max(x,u))*max(0,min(y+h,v+q)-max(y,v))
    return m/(w*h+p*q-m)


def xywh(b):
    x,y,w,h=b
    return (x-w/2,y-h/2,w,h)


def compare_labels(rs):
    delta=[]
    for r in rs:
        if r['version']!=NEW:
            continue
        s,n=r['split'],r['name']
        a,b=[[xywh(k) for k in boxes(label(v,s,n))] for v in [OLD,NEW]]
        scores=np.array([[iou(x,y) for y in b] for x in a]).reshape(len(a),len(b))
        # Maximize count above IoU .50 first, then total IoU.
        ii,jj=linear_sum_assignment(scores+(scores>=.5)*(1+min(scores.shape)),maximize=True)
        matched=[scores[i,j] for i,j in zip(ii,jj) if scores[i,j]>=.5]
        same=sum(x>=.999 for x in matched)
        delta.append(dict(split=s,name=n,sha_changed=int(sha(label(OLD,s,n))!=r['label']),
                     old=len(a),new=len(b),same=same,moved=len(matched)-same,
                     old_unmatched=len(a)-len(matched),new_unmatched=len(b)-len(matched)))
    table('label_delta.csv',delta)
    for s in ('train','valid'):
        sub=[r for r in delta if r['split']==s]
        print(s,{k:sum(r[k] for r in sub) for k in list(sub[0])[2:]},
              'edited',sum(r['same']<max(r['old'],r['new']) for r in sub))


def overlap(rs):
    links=[]
    for v in (OLD,MID,NEW):
        train=[r for r in rs if r['version']==v and r['split']=='train']
        valid=[r for r in rs if r['version']==NEW and r['split']=='valid']
        for r in valid:
            similar=[t for t in train if t['extended_group']==r['extended_group']]
            links.append(dict(train=v,valid=r['name'],group=r['extended_group'],source=r['source'],
                              exact=sum(t['sha']==r['sha'] for t in train),related=len(similar),
                              example=similar[0]['name'] if similar else ''))
    table('links.csv',links)
    for v in (OLD,MID,NEW):
        sub=[r for r in links if r['train']==v and r['related']]
        print(v,len(sub),len({r['group'] for r in sub}))
    return {r['valid'] for r in links if r['train']==OLD and r['related']}


def count(im,gt,pred):
    pool=[a for a in gt['annotations'] if a['image_id']==im['id']]
    hit=set()
    fp=0
    for d in sorted((d for d in pred if d['image_id']==im['id'] and d['score']>=.25),
                    key=lambda d:-d['score'])[:300]:
        vals=[iou(d['bbox'],a['bbox']) for a in pool]
        if vals and max(vals)>=.5:
            hit.add(pool.pop(vals.index(max(vals)))['id'])
        else:
            fp+=1
    return hit,fp


def stats(per,subset,size):
    # Resample paired source groups with replacement, preserving all images in each group.
    a=np.array([[sum(r[k] for r in per if r['group']==group)
                 for k in ('boxes','small','demo_tp','demo_fp','demo_small','B_tp','B_fp','B_small')]
                 for group in sorted({r['group'] for r in per})],dtype=float)
    rng=np.random.default_rng(42)
    draws=rng.integers(0,len(a),size=(10000,len(a)))
    samples=a[draws].sum(axis=1)
    data=dict(subset=subset,size=size,images=len(per),groups=len(a),boxes=int(a[:,0].sum()),small=int(a[:,1].sum()))
    def f1(x,k):
        return 2*x[...,k]/np.maximum(1,x[...,0]+x[...,k]+x[...,k+1])
    for model,k in [('demo',2),('B',5)]:
        t=a.sum(axis=0)
        for j,name in enumerate(['tp','fp','small']):
            data[model+'_'+name]=int(t[k+j])
        data[model+'_f1']=round(100*f1(t,k),3)
    diff=(f1(samples,2)-f1(samples,5))*100
    data['delta_pp']=round((f1(t,2)-f1(t,5))*100,3)
    data['lo_pp'],data['hi_pp']=np.round(np.percentile(diff,[2.5,97.5]),3)
    return data


def score(rs,excluded):
    gtfile=Path(M['B_26n']['path']).parent/'valid_gt.json'
    meta=next(k for k in read(R/'muc_26_6_9/manifest.json')['states'] if k['run']=='B_26n')
    check(sha(gtfile)==meta['prediction_hashes']['valid_gt.json'],'valid_gt')
    gt=read(gtfile)
    valid={r['name']:r for r in rs if r['version']==NEW and r['split']=='valid'}
    small={a['id'] for a in gt['annotations'] if a['small']}
    prior=read(P/'sensitivity.json')
    omit={r['id'] for r in prior['excluded']}
    check({im['file_name'] for im in gt['images'] if im['id'] in omit}<=excluded,'nested exclusions')
    summary=[]
    results=[]
    with ZipFile(P/'traces.zip') as z:
        for size in (640,960):
            preds=[__import__('json').loads(z.read(f'{key}_{size}.json')) for key in ('demo','B_26n')]
            per=[]
            for im in gt['images']:
                r=valid[im['file_name']]
                ann=[a for a in gt['annotations'] if a['image_id']==im['id']]
                check(len(ann)==int(r['boxes']) and sum(a['small'] for a in ann)==int(r['lt16']),r['name'])
                for box,a in zip(boxes(label(NEW,'valid',r['name'])),ann,strict=True):
                    xy=[v*k for v,k in zip(xywh(box),[im['width'],im['height']]*2)]
                    check(iou(xy,a['bbox'])>.999999,'GT box mismatch')
                (h,fp),(j,fpb)=[count(im,gt,p) for p in preds]
                per.append(dict(size=size,name=r['name'],group=r['extended_group'],
                                known=int(im['id'] in omit),risk=int(r['name'] in excluded),
                                boxes=len(ann),small=int(r['lt16']),demo_tp=len(h),demo_fp=fp,demo_small=len(h&small),
                                B_tp=len(j),B_fp=fpb,B_small=len(j&small),
                                only_demo=len(h-j),only_B=len(j-h)))
            results.extend(per)
            for key,subset in [('all',per),('prior',[r for r in per if not r['known']]),
                              ('strict',[r for r in per if not r['risk']]),('related',[r for r in per if r['risk']])]:
                st=stats(subset,key,size)
                if key in ('all','prior'):
                    refs=rows(P/'images.csv') if key=='all' else prior['results']
                    for k,model in [('demo','demo'),('B','B_26n')]:
                        old=next(r for r in refs if r['model']==model and int(r['size'])==size)
                        check(all(st[k+'_'+a]==int(old[b]) for a,b in [('tp','tp'),('fp','fp'),('small','small_tp')]),(st,old))
                summary.append(st)
    table('per_image.csv',results)
    table('sensitivity.csv',summary)


if __name__=='__main__':
    records=rows(D/'inventory.csv')
    config()
    compare_labels(records)
    score(records,overlap(records))
