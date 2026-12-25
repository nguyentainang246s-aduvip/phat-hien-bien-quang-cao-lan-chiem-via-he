"""26.6.18: read-only audit of v14 train/valid and six development scenes."""
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
import cv2
import numpy as np
import yaml

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
DATA=ROOT/'data/datasets/v14_final'
REPORT=D.parent/'muc_26_6_17'
REF=ROOT/'artifacts/runs/report_26_6_17/reference'
INVENTORY=D.parent/'muc_26_6_13/inventory.csv'
CASES=D.parent/'muc_26_6_12/cases.csv'
GT=ROOT/'configs/ground_truth/v1.1/labels.json'
MODELS=('demo','B_26n')
FRAMES=(1,61,121,181,238)
cv2.setNumThreads(1)


def check(cond, context):
    if not cond:
        raise ValueError(str(context))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def records(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def load(path):
    return json.loads(path.read_bytes())


def write(name,rows):
    with (D/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def visual_tags():
    result={}
    for line in (D/'visual_codes.txt').read_text(encoding='utf8').splitlines():
        if line in ('train','valid','video'):
            group=line
            result[group]=[]
        elif line.strip():
            for token in line.split():
                check(re.fullmatch('[HML][WFJP][DNT]',token),token)
                result[group].append(token)
    check({k:len(v) for k,v in result.items()}==dict(train=150,valid=48,video=6),'visual sample')
    return result


def luma(img):
    return float(cv2.cvtColor(img[::4,::4],cv2.COLOR_BGR2GRAY).mean())


def thumb(img):
    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    t=cv2.resize(gray,(160,90),interpolation=cv2.INTER_AREA).astype(np.float32)
    t-=t.mean()
    return t/max(np.linalg.norm(t),1e-8)


def quantiles(ns):
    return [round(float(v),3) for v in np.percentile(ns,[10,50,90])]


def sign(split,name,w,h,xyxy,ref,wh=None):
    x,y,u,v=xyxy
    check(-.002<=x<u<=w+.002 and -.002<=y<v<=h+.002,ref)
    side=min(wh if wh is not None else (u-x,v-y))*640/max(w,h)
    return dict(split=split,name=name,ref=ref,x=x,y=y,x2=u,y2=v,short640=side,short960=1.5*side,
                bin640='lt8' if side<8 else '8_16' if side<16 else '16_32' if side<32 else 'ge32',
                small640=int(side<16),small960=int(side*1.5<16),cx=(x+u)/2/w,cy=(y+v)/2/h,
                edge=int(min(x/w,y/h,1-u/w,1-v/h)<.05))


def scene(split,name,source,w,h,values,boxes,index,tag):
    light=float(np.median(values))
    return dict(split=split,name=name,source=source,width=w,height=h,count=len(boxes),
                nsmall=sum(b['small640'] for b in boxes),nsmall960=sum(b['small960'] for b in boxes),
                dense=int(len(boxes)>=5),luma=light,low=int(light<65),index=index,
                angle=tag[:1],context=tag[1:2],lighting=tag[2:3])


def manual_summary(group):
    sample=[r for r in group if r.get("review")!="dense" and r["angle"]]
    high=[r for r in sample if r['angle']=='H']
    wide=[r for r in high if r['context']=='W']
    n=len(sample)
    p=len(high)/n
    z=1.96
    delta=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    ci=[round(100*(p+z*z/(2*n)+e)/(1+z*z/n),1) for e in [-delta,delta]]
    return dict(n=n,groups=len(set(r['source'] for r in sample)),angle=Counter(r['angle'] for r in sample),
                high_interval=ci if group[0]['split']!='video' else None,
                context=Counter(r['context'] for r in sample),lighting=Counter(r['lighting'] for r in sample),
                night_low=sum(r['low'] for r in sample if r['lighting']=='N'),
                hw=len(wide),hw5=sum(r['dense'] for r in wide),hw5small=sum(r['dense'] and r['nsmall']>0 for r in wide),
                hw5evening=sum(r['dense'] and r['lighting']!='D' for r in wide),
                hw5small_evening=sum(r['dense'] and r['nsmall']>0 and r['lighting']!='D' for r in wide))


def summary(group,boxes):
    dense=[r for r in group if r['dense']]
    return dict(n=len(group),groups=len({r['source'] for r in group}),count=sum(r['count'] for r in group),
                density=Counter(r['count'] for r in group),dense=len(dense),
                dense_groups=len({r['source'] for r in dense}),
                dense_small=sum(r['nsmall']>0 for r in dense),avg=round(len(boxes)/len(group),3),
                luma=quantiles([r['luma'] for r in group]),low=sum(r['low'] for r in group),
                nsmall=sum(r['nsmall'] for r in group),nsmall960=sum(r['nsmall960'] for r in group),
                sizes=Counter(b['bin640'] for b in boxes),short640=quantiles([b['short640'] for b in boxes]),
                edge=sum(b['edge'] for b in boxes),visual=manual_summary(group))


def run():
    meta=load(REF/'inputs.json')
    frozen=load(REF/'done.json')
    check(sha(REF/'inputs.json')==frozen['inputs.json'],'inputs')
    check(sha(INVENTORY)=='6e24473d9336169f29302d4be67d8eed27787920dc05ee5734357fb9932a4689','inventory')
    check(sha(CASES)=='b55ade45307ea30bd2eb94aa8a24550c8a543b1c39501189a0c800fec052c971','gates')
    check(sha(REPORT/'objects.csv')==frozen['objects.csv']=='b1a301ad5e824555b39761a04649d02bd01f51067d9c58fe34bdc5b2529bf8d2','outcomes')
    for f in ('configs/settings.yaml','configs/ground_truth/v1.1/labels.json','src/tracking/tracker.py'):
        check(sha(ROOT/f)==meta['inputs'][f],f)
    conf=yaml.safe_load((ROOT/'configs/settings.yaml').read_bytes())['enhancements']['zero_retraining']
    check(conf['lowlight_luma_threshold']==65 and conf['enable_lowlight_clahe'],'CLAHE config')
    cfg=yaml.safe_load((DATA/'data.yaml').read_bytes())
    check(cfg['names']=={0:'bien-quang-cao'} and cfg['train']=='train/images' and cfg['val']=='valid/images','class')
    tags=visual_tags()
    scenes,boxes,light_rows,similar,diagnosis=[],[],[],[],[]
    thumbnails=[]
    inv=records(INVENTORY)
    for split in ('train','valid'):
        records_here={r['name']:r for r in inv if r['version']=='v14_final' and r['split']==split}
        order=sorted(records_here,key=lambda name:digest(('260618/'+split+'/'+name).encode()))
        check(set(order)=={p.name for p in (DATA/split/'images').glob('*') if p.is_file()},split)
        check({Path(n).stem for n in order}=={p.stem for p in (DATA/split/'labels').glob('*.txt')},split)
        for i,name in enumerate(order,1):
            rec=records_here[name]
            raw=(DATA/split/'images'/name).read_bytes()
            label=(DATA/split/'labels'/(Path(name).stem+'.txt')).read_bytes()
            check(digest(raw)==rec['sha'] and digest(label)==rec['label'],name)
            im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
            h,w=im.shape[:2]
            check((w,h)==(int(rec['width']),int(rec['height'])),name)
            group=[]
            for line in label.decode('utf-8-sig').splitlines():
                if not line.strip():
                    continue
                k,x,y,a,b=map(float,line.split())
                check(k==0 and min(a,b)>0 and all(0<=q<=1 for q in (x,y,a,b)),name)
                coords=[(x-a/2)*w,(y-b/2)*h,(x+a/2)*w,(y+b/2)*h]
                group.append(sign(split,name,w,h,coords,str(len(group)+1),(a*w,b*h)))
            check((len(group),sum(b['small640'] for b in group))==(int(rec['boxes']),int(rec['lt16'])),name)
            boxes.extend(group)
            tag=tags[split][i-1] if i<=len(tags[split]) else ''
            scenes.append(scene(split,name,rec['extended_group'],w,h,[luma(im)],group,i,tag))
            thumbnails.append(thumb(im).ravel())
        print(split,len(order),flush=True)
    extra=[r for r in scenes if r['dense'] and not r['angle']]
    codes=(D/'dense_codes.txt').read_text(encoding='utf8').split()
    check(len(extra)==len(codes)==222,'additional dense cases')
    for r in scenes:
        r['review']='random' if r['angle'] else ''
    for r,code in zip(extra,codes):
        check(re.fullmatch('[HML][WFJP][DNT]',code),code)
        r.update(angle=code[0],context=code[1],lighting=code[2],review='dense')
    bank=np.stack(thumbnails)
    labels=load(GT)
    results={(r['model'],r['ref']):r for r in records(REPORT/'objects.csv') if r['mode']=='full'}
    gates={(r['model'],r['ref']):r for r in records(CASES) if r['mode']=='full'}
    videos={v:t for v,t in meta['cases'].items() if t['role']=='gt'}
    check(list(videos)==['video_test','videotesst2','video_test3','videotest4','videotest5','videotest6'],'order')
    for j,(v,c) in enumerate(videos.items(),1):
        src=labels['video_sources'][v]
        check(sha(ROOT/c['video'])==c['sha']==src['sha256'] and src['source_type']=='AI_GENERATED',v)
        w,h=c['width'],c['height']
        group=[]
        for g in labels['ground_truth_items']:
            if g['video_id']!=v:
                continue
            check(g['appearance_time_range_sec']==[0,10],g)
            ref=g['object_id']
            b=sign('video',v,w,h,g['approx_box_xyxy'],ref)
            group.append(b)
            for model in MODELS:
                r=results[model,ref]
                check(r['label']==g['ground_truth_label'] and abs(float(r['short_at640'])-b['short640'])<.001,ref)
                gate=gates.get((model,ref),{})
                if r['result']=='FN':
                    check(gate and gate['result']=='FN' and gate['video']==v,ref)
                diagnosis.append(dict(video=v,ref=ref,model=model,label=r['label'],result=r['result'],
                                      short640=b['short640'],short960=b['short960'],gate=gate.get('gate',''),
                                      raw=gate.get('raw',''),seen=r['seen'],track=r['track']))
        boxes.extend(group)
        applied={}
        for model in MODELS:
            f=model+'/'+v+'.json'
            check(sha(REF/f)==frozen[f],f)
            applied[model]={t['f']:t['clahe'] for t in load(REF/f)['trace']}
            check(list(applied[model])==list(range(1,241,3)),f)
        cap=cv2.VideoCapture(str(ROOT/c['video']))
        vals=[]
        probes=[]
        try:
            check(cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-24)<.001,v)
            for f in range(1,241):
                ok,img=cap.read()
                check(ok and img.shape[:2]==(h,w),v)
                value=luma(img)
                vals.append(value)
                if f in FRAMES:
                    gray=thumb(img)
                    probes.extend([gray.ravel(),gray[:,::-1].ravel()])
                sampled=f in applied['demo']
                if sampled:
                    check(all(applied[k][f]==(value<65) for k in MODELS),('CLAHE mismatch',v,f))
                light_rows.append(dict(video=v,frame=f,luma=value,low=int(value<65),sampled=int(sampled),
                                       clahe=int(applied['demo'][f]) if sampled else ''))
            check(not cap.read()[0],v)
        finally:
            cap.release()
        scenes.append(scene('video',v,v,w,h,vals,group,j,tags['video'][j-1]))
        ncc=bank@np.stack(probes).T
        for idx,scores in enumerate(ncc):
            slot=int(np.argmax(scores))
            match=scenes[idx]
            similar.append(dict(video=v,split=match['split'],name=match['name'],index=match['index'],
                                ncc=round(float(scores[slot]),6),frame=FRAMES[slot//2],flip=slot%2))
        print(v,len(group),quantiles(vals),flush=True)
    report={}
    for s in ('train','valid','video'):
        report[s]=summary([r for r in scenes if r['split']==s],[b for b in boxes if b['split']==s])
    for r in scenes:
        if r['split']=='video':
            r['review']='video'
    for key,stat in report.items():
        dense=[r for r in scenes if r['split']==key and r['dense']]
        hw=[r for r in dense if r['angle']=='H' and r['context']=='W']
        intersection=[r for r in hw if r['nsmall'] and r['lighting'] in 'NT']
        stat['dense_census']=dict(total=len(dense),high=sum(r['angle']=='H' for r in dense),hw=len(hw),
            hw_groups=len({r['source'] for r in hw}),hwsmall=sum(r['nsmall']>0 for r in hw),
            hwevening=sum(r['lighting'] in 'NT' for r in hw),hwsmall_evening=len(intersection),
            hwsmall_evening_groups=len({r['source'] for r in intersection}))
    report['positive']=Counter(r['bin640'] for r in boxes if r['split']=='video' and results['demo',r['ref']]['label']=='VIOLATION')
    report['gates']={k:Counter(r['gate'] for r in diagnosis if r['model']==k and r['result']=='FN') for k in MODELS}
    report['clahe']=dict(frames=len(light_rows),low=sum(r['low'] for r in light_rows),
                         sampled=sum(r['sampled'] for r in light_rows),activated=sum(r['clahe'] or 0 for r in light_rows))
    report['max_ncc']={v:{s:max(r['ncc'] for r in similar if r['video']==v and r['split']==s)
                           for s in ('train','valid')} for v in videos}
    write('scenes.csv',scenes)
    write('sample.csv',[r for r in scenes if r['angle']])
    write('boxes.csv',boxes)
    write('lighting.csv',light_rows)
    write('similarity.csv',similar)
    write('diagnostics.csv',diagnosis)
    (D/'summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


if __name__=='__main__':
    run()
