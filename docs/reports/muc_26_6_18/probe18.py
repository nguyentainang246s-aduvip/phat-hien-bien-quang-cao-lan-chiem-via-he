"""Paired detector-only experiment, before tracking, no crop, no enhancement."""
from audit18 import (D,ROOT,MODELS,REF,GT,REPORT,records,load,write,sha,check,cv2,np)
import sys
from collections import defaultdict
sys.path.insert(0,str(ROOT/'artifacts/runs/verify_26_4_local'))
sys.path.insert(0,str(D.parent/'muc_26_4'))
import scoring26 as sc
import onnxruntime as ort


def match(pool,ds):
    remaining=list(pool)
    hit={}
    for det in sorted([d for d in ds if d['score']>=.25],key=lambda d:-d['score'])[:300]:
        scores=[sc.iou(det['bbox'],a['bbox']) for a in remaining]
        if scores and max(scores)>=.5:
            item=remaining.pop(scores.index(max(scores)))
            hit[item['ref']]=det['score']
    return hit


def report(data):
    out=[]
    for split in ('valid','video'):
        for k in MODELS:
            for size in (640,960):
                sub=[r for r in data if r['split']==split and r['model']==k and r['size']==size]
                for group,cond in [
                    ('all',lambda r: True),('small',lambda r:r['small']),
                    ('large',lambda r:not r['small']),('dense',lambda r:r['count']>=5),
                    ('sparse',lambda r:r['count']<5),('dense_small',lambda r:r['count']>=5 and r['small']),
                    ('dense_large',lambda r:r['count']>=5 and not r['small']),
                    ('sparse_small',lambda r:r['count']<5 and r['small']),
                    ('sparse_large',lambda r:r['count']<5 and not r['small']),
                    ('low',lambda r:r['low']),('lit',lambda r:not r['low']),
                    ('lt8',lambda r:r['short640']<8),('8_16',lambda r:8<=r['short640']<16),
                    ('16_32',lambda r:16<=r['short640']<32),('ge32',lambda r:r['short640']>=32)]:
                    sample=[r for r in sub if cond(r)]
                    if not sample:
                        continue
                    n=sum(x['steps'] for x in sample)
                    hits=sum(x['hits'] for x in sample)
                    out.append(dict(split=split,model=k,size=size,group=group,scenes_with_gt=len({x['name'] for x in sample}),
                                    boxes=len(sample),opportunities=n,hits=hits,coverage=round(hits/n,6)))
    return out


def main():
    sc.torch.set_num_threads(1)
    meta=load(REF/'inputs.json')
    cfg=load(D.parent/'muc_26_6_6/raw/inputs.json')['metrics']
    check((cfg['operating_score'],cfg['match_iou'],cfg['max_predictions'])==(.25,.5,300),'scoring')
    locked=load(REF/'done.json')
    videos={v:t for v,t in meta['cases'].items() if t['role']=='gt'}
    truth=load(GT)['ground_truth_items']
    labels={r['object_id']:r['ground_truth_label'] for r in truth}
    check(sha(GT)==meta['inputs']['configs/ground_truth/v1.1/labels.json'],'labels')
    by=defaultdict(list)
    for b in records(D/'boxes.csv'):
        if b['split']=='train':
            continue
        x,y,u,v=(float(b[k]) for k in ('x','y','x2','y2'))
        by[b['name']].append(dict(ref=b['ref'],bbox=[x,y,u-x,v-y],short640=float(b['short640']),small=int(b['small640'])))
    scenes={r['name']:r for r in records(D/'scenes.csv') if r['split']!='train'}
    gt=load((ROOT/meta['models']['B_26n']['path']).parent/'valid_gt.json')
    check(len(gt['images'])==137,'valid')
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    opts.inter_op_num_threads=1
    sessions={}
    for k in MODELS:
        m=meta['models'][k]
        check(sha(ROOT/m['path'])==m['sha'],m)
        sessions[k]=ort.InferenceSession(str(ROOT/m['path']),opts,providers=['CPUExecutionProvider'])
    data=[]
    def collect(name,k,size,hits,steps):
        s=scenes[name]
        for item in by[name]:
            ref=item['ref']
            scores=hits[ref]
            data.append(dict(split=s['split'],name=name,model=k,size=size,ref=ref,label=labels.get(ref,'SIGN'),
                             count=int(s['count']),low=int(s['low']),small=item['small'],short640=item['short640'],
                             steps=steps,hits=len(scores),mean_hit_score=round(float(np.mean(list(scores.values()))),5) if scores else '',
                             frames=' '.join(map(str,scores))))
    for k in MODELS:
        for size in (640,960):
            file=f'{k}_{size}.json'
            check(sha(REF/file)==locked[file],file)
            pred=defaultdict(list)
            for r in load(REF/file):
                pred[r['image_id']].append(r)
            for im in gt['images']:
                name=im['file_name']
                hits=defaultdict(dict)
                for ref,conf in match(by[name],pred[im['id']]).items():
                    hits[ref][1]=conf
                collect(name,k,size,hits,1)
    for v,c in videos.items():
        check(sha(ROOT/c['video'])==c['sha'],v)
        seen={(k,s):defaultdict(dict) for k in MODELS for s in (640,960)}
        cap=cv2.VideoCapture(str(ROOT/c['video']))
        try:
            for f in range(1,241):
                check(cap.grab(),v)
                if (f-1)%3:
                    continue
                ok,img=cap.retrieve()
                check(ok and img.shape[:2]==(c['height'],c['width']),v)
                for size in (640,960):
                    x,ctx=sc.letterbox(img,size,114)
                    for k,session in sessions.items():
                        y=session.run(None,{session.get_inputs()[0].name:x})[0]
                        ds=sc.decode(y,True,ctx,dict(id=1,**c),cfg)
                        for ref,conf in match(by[v],ds).items():
                            seen[k,size][ref][f]=conf
        finally:
            cap.release()
        for (k,size),hits in seen.items():
            collect(v,k,size,hits,80)
        print(v,flush=True)
    out=report(data)
    for r in records(REPORT/'images.csv'):
        if r['group']!='valid137':
            continue
        for label,key in [('all','tp'),('small','small_tp')]:
            t=next(t for t in out if t['group']==label and t['split']=='valid' and
                   t['model']==r['model'] and t['size']==int(r['size']))
            check(t['hits']==int(r[key]),(r,t))
    check(len(data)==4*(395+45),'missing rows')
    write('detector.csv',data)
    write('breakdown.csv',out)
    print('OK',len(data),len(out))


if __name__=='__main__':
    main()
