"""Read-only train audit. Write only local CSV/JSON reports, never create images or a training run."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import csv
import hashlib
import json
import math
import sys

import cv2
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
R = HERE.parent
MAN = R/'kiem_toan_v13_7/manifest.csv'
P16 = R/'muc_26_6_16'
P13 = R/'muc_26_6_13'
PROTO = R/'muc_26_6_15/protocol_D.yaml'
TRAIN = R/'muc_26_6_17_D/training.json'
ROOT = HERE.parents[2]/'data/datasets'
sys.path.insert(0, str(P16))
from audit import read, require, sha, geometry, labels, decode


def locked(path):
    digest, = [s.split()[0] for s in (path.parent/'SHA256SUMS').read_text().splitlines()
               if s.endswith('  '+path.name)]
    require(sha(path.read_bytes())==digest,path)
    return digest


def write(name, rows):
    with (HERE/name).open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def image(version, name):
    require(Path(name).name==name and name.lower().endswith('.jpg'),name)
    return (ROOT/version/'train/images'/name).read_bytes()


def annotation(version, name, expected):
    raw = (ROOT/version/'train/labels'/Path(name).with_suffix('.txt')).read_bytes()
    require(sha(raw)==expected,name)
    boxes = labels(raw)
    require(len(boxes)==len(set(boxes)) and all(-1e-6<=v<=1+1e-6 for b in boxes for v in b), name)
    return boxes


def audit_pairs(cfg):
    require(sha(MAN.read_bytes())==cfg['dataset']['manifest_sha256'],'manifest')
    manifest=read(MAN)
    base={r['id']:r for r in manifest if r['split']=='train'}
    keep={k:r for k,r in base.items() if r['action']=='keep'}
    protected=[r for r in manifest if r['split'] in ('valid','test') and r['action']=='keep']
    require(len(keep)==1030 and len(protected)==290,'splits')
    held={r['source_id'] for r in protected}
    banned={r['image_sha256'] for r in protected}
    retained={r['image_sha256'] for r in keep.values()}
    inventory=read(P13/'inventory.csv')
    valid={r['extended_group'] for r in inventory if r['split']=='valid' and r['version']=='v14_final'}
    idx={(r['version'],r['name']):r for r in inventory if r['split']=='train'}
    pairs=[r for r in read(P16/'pairs.csv') if r['split']=='train']
    require(len(pairs)==len({r['id'] for r in pairs})==len({r['b_id'] for r in pairs})==858,'pairs')
    require({r['b_id'] for r in pairs}=={k for k,r in base.items() if r['action'] in ('twin','twin_flip')},'twins')
    candidate={r['id']:r for r in pairs if r['id'] in keep}
    excluded=[dict(a_id=r['id'],b_id=r['b_id'],reason=base[r['id']]['action']) for r in pairs if r['id'] not in keep]
    require(len(candidate)==749 and len(excluded)==109,'history')
    slots=[]
    seen=set()
    for key,a in sorted(keep.items(),key=lambda kv:int(kv[0])):
        name=a['filename']
        cur=idx['v14_final',name]
        raw=image('v14_final',name)
        require(sha(raw)==a['image_sha256']==cur['sha'] and cur['label']==a['new_label_sha256'],key)
        require(a['source_id'] not in held and cur['extended_group'] not in valid and sha(raw) not in banned,key)
        gt=annotation('v14_final',name,a['new_label_sha256'])
        require(len(gt)==int(a['new_n'])==int(cur['boxes']),key)
        row=dict(a_id=key,a=name,source=a['source_id'],a_sha=cur['sha'],label_sha=cur['label'],
                 boxes=len(gt),small640=int(cur['lt16']),small960=int(cur['lt16_at960']),
                 b_id='',b='',b_sha='',flip='',ncc='',changed_label='',weak='')
        if key in candidate:
            pair=candidate[key]
            b=base[pair['b_id']]
            n=b['filename']
            alt=idx['v13_7',n]
            flip=int(b['action']=='twin_flip')
            require(b['twin_id']==key and b['source_id']==a['source_id']==pair['source']
                    and pair['A']==name and pair['B']==n and flip==int(pair['flip'])
                    and pair['kept']=='1' and alt['extended_group']==cur['extended_group'],key)
            require(all(pair[k]=='0' for k in ('linked_valid','linked_test','direct_valid')),key)
            other=image('v13_7',n)
            h=sha(other)
            require(h==alt['sha']==b['image_sha256']==idx['v13_clean',n]['sha']
                    and h not in banned and h not in retained and h not in seen,n)
            seen.add(h)
            x,y=decode(raw),decode(other)
            require(x.shape==y.shape==(int(cur['height']),int(cur['width']),3),key)
            def gray(img):
                return cv2.resize(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),(256,160),interpolation=cv2.INTER_AREA)
            left=gray(x).ravel()
            scores=[np.corrcoef(left,gray(img).ravel())[0,1] for img in (y,y[:,::-1])]
            require(scores[flip]>=.85 and scores[flip]>scores[1-flip] and
                    abs(scores[flip]-float(pair['ncc']))<.00001,key)
            old_a=annotation('v13_7',name,a['old_label_sha256'])
            old_b=annotation('v13_7',n,b['old_label_sha256'])
            require(geometry(old_a,old_b,flip)>.999,key)
            # In-memory geometry check only. No output labels.
            mapped=[(1-u,y1,1-x1,y2) if flip else (x1,y1,u,y2) for x1,y1,u,y2 in gt]
            require(geometry(gt,mapped,flip)>.999999 and
                    all(-1e-6<=v<=1+1e-6 for box in mapped for v in box),key)
            row.update(b_id=b['id'],b=n,b_sha=h,flip=flip,ncc=round(float(scores[flip]),6),
                       changed_label=int(a['old_label_sha256']!=a['new_label_sha256']),weak=int(pair['weak']))
        slots.append(row)
    require(len(seen)==749,'variant count')
    write('slots.csv',slots)
    write('excluded.csv',excluded)
    def stat(group):
        return dict(images=len(group),sources=len({r['source'] for r in group}),
                    boxes=sum(r['boxes'] for r in group),negative=sum(not r['boxes'] for r in group),
                    small640=sum(r['small640'] for r in group),small960=sum(r['small960'] for r in group))
    paired=[r for r in slots if r['b_id']]
    return slots,dict(all=stat(slots),paired=stat(paired),single=stat([r for r in slots if not r['b_id']]),
                      excluded=Counter(r['reason'] for r in excluded),flip=sum(r['flip'] for r in paired),
                      weak=sum(r['weak'] for r in paired),changed=sum(r['changed_label'] for r in paired),
                      min_ncc=min(r['ncc'] for r in paired))


def choose(ids,epoch):
    """1-based epoch. Two complementary assignments per block, independent of the training RNG."""
    require(1<=epoch<=100 and len(set(ids))==len(ids)==749,'schedule')
    block=(epoch-1)//2
    ordered=sorted(ids,key=lambda i:sha(f'E_26n|42|{block}|{i}'.encode('ascii')))
    return set(ordered[:374] if epoch%2 else ordered[374:])


def attempts(n, train):
    batch=train['batch']
    nb=math.ceil(n/batch)
    warmup=round(train['warmup_epochs']*nb)
    last=-1
    steps=0
    for i in range(train['epochs']*nb):
        acc=max(1,round(float(np.interp(i,[0,warmup],[1,train['nbs']/batch]))))
        if i-last>=acc:
            last=i
            steps+=1
        if (i+1)%nb==0:
            yield steps


def design(path,cfg,slots):
    record=json.loads(TRAIN.read_bytes())
    with path.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()==record['zip_sha256'],'D archive')
    with ZipFile(path) as z:
        def obj(name): return json.loads(z.read('D_26n/'+name+'.json'))
        eff,history,inputs,request=map(obj,['effective_start','epochs','inputs','request'])
    train=cfg['train']
    require(len(eff)==115 and set(eff)-set(train)=={'name','project','save_dir','data'}
            and all(eff[k]==v for k,v in train.items()),'D args')
    require(inputs['protocol_sha256']==sha(PROTO.read_bytes()) and request['sha256']==inputs['initial_sha256'],'init')
    require(record['status']=='PASS' and not record['training']['resumes'] and len(history)==100,'D history')
    ids=[r['a_id'] for r in slots if r['b_id']]
    schedule=[]
    naive=list(attempts(len(slots)+len(ids),train))
    for i,(h,step) in enumerate(zip(history,attempts(len(slots),train),strict=True),1):
        require(h['epoch']==i and h['ema_updates']==step and h['steps']<=step,i)
        selected=choose(ids,i)
        schedule.append(dict(epoch=i,a_count=len(slots)-len(selected),b_count=len(selected),
                        b_set_sha256=sha(','.join(sorted(selected,key=int)).encode('ascii')),
                        planned_attempts=step,d_steps=h['steps'],d_ema=h['ema_updates'],naive_attempts=naive[i-1]))
    write('budget.csv',schedule)
    return dict(zip_sha256=record['zip_sha256'],initial_sha256=inputs['initial_sha256'],fields=len(eff),
                d_steps=history[-1]['steps'],d_ema=history[-1]['ema_updates'],naive_attempts=naive[-1],
                b_primary=sum(r['b_count'] for r in schedule),batches=math.ceil(len(slots)/train['batch']))


def main():
    files=[PROTO,TRAIN,P16/'pairs.csv',P16/'audit.py',P13/'inventory.csv']
    fingerprints={p.relative_to(R).as_posix():locked(p) for p in files}
    cfg=yaml.safe_load(PROTO.read_bytes())
    slots,stats=audit_pairs(cfg)
    budget=design(Path(sys.argv[1]),cfg,slots)
    result=dict(status='DESIGN_ONLY',inputs=fingerprints,manifest=sha(MAN.read_bytes()),audit=stats,budget=budget)
    (HERE/'audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(stats),json.dumps(budget))


if __name__=='__main__':
    main()
