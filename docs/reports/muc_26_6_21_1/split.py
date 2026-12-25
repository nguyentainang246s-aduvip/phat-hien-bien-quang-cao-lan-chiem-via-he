"""E-only metadata simulation. No dataset paths are opened, and no split is applied."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import math
from pathlib import Path
from fractions import Fraction
import json

import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.spatial.distance import jensenshannon
import yaml

OUT = Path(__file__).resolve().parent
R = OUT.parent
SLOTS = R/'muc_26_6_21/slots.csv'
MAN = R/'kiem_toan_v13_7/manifest.csv'
META = R/'muc_26_6_18/scenes.csv'
INV = R/'muc_26_6_13/inventory.csv'
PROTOCOL = R/'muc_26_3/protocol.yaml'
RATIOS = [(70,20,10),(70,15,15),(75,15,10),(80,10,10)]


def check(ok, why):
    if not ok:
        raise ValueError(why)


def rows(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(name, data):
    with (OUT/name).open('w', newline='', encoding='utf-8-sig') as f:
        out = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(data)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def collect():
    for p in (SLOTS, META, INV):
        h, = [s.split()[0] for s in (p.parent/'SHA256SUMS').read_text().splitlines()
              if s.endswith('  '+p.name)]
        check(digest(p)==h, p)
    protocol=yaml.safe_load(PROTOCOL.read_bytes())['dataset']
    check(digest(MAN)==protocol['manifest_sha256'],'manifest')
    kept=[r for r in rows(MAN) if r['action']=='keep']
    splits=defaultdict(set)
    for r in kept:
        splits[r['source_id']].add(r['split'])
    check(len(splits)==732 and all(len(s)==1 for s in splits.values()),'source conflict')
    check(len({r['image_sha256'] for r in kept})==len(kept)==1320,'image overlap')
    slots={r['a']:r for r in rows(SLOTS)}
    inv={r['name']:r for r in rows(INV) if r['version']=='v14_final'}
    meta={r['name']:r for r in rows(META) if r['split'] in ('train','valid')}
    check(len(inv)==len(meta)==1167 and len(slots)==1030,'metadata size')
    base=[]
    groups=defaultdict(list)
    for split in ('train','valid','test'):
        part=[r for r in kept if r['split']==split]
        nums=[int(r['new_n']) for r in part]
        item=dict(split=split,images=len(part),groups=len({r['source_id'] for r in part}),
                  boxes=sum(nums),negative=nums.count(0),small=protocol['counts'][split][-1],
                  dense=sum(x>=5 for x in nums),low='',angle_known='')
        check([item[k] for k in ('images','boxes','negative','groups','small')]==protocol['counts'][split],split)
        base.append(item)
        if split=='test':
            continue
        obscured=0
        item['angle_known']=sum(bool(meta[r['filename']]['angle']) for r in part)
        for r in part:
            name,src=r['filename'],r['source_id']
            a,b=meta[name],inv[name]
            check(a['split']==b['split']==split and a['source']==b['extended_group'] and b['source']==src and
                  r['new_n']==a['count']==b['boxes'] and a['nsmall']==b['lt16'],name)
            if split=='train':
                slot=slots[name]
                check(slot['source']==src and slot['a_sha']==r['image_sha256'] and
                      slot['label_sha']==r['new_label_sha256'],name)
            n=int(a['count'])
            low=int(a['low'])
            obscured+=low
            check(low==int(float(a['luma'])<65),name)
            groups[src].append(dict(split=split,source=src,extended=b['extended_group'],
                neg=int(n==0),one=int(n==1),few=int(2<=n<5),dense=int(n>=5),
                low=low,small=int(a['nsmall']),large=n-int(a['nsmall']),pair=int(bool(slots.get(name,{}).get('b_id')))))
        item['low']=obscured
    check(len(groups)==645 and len({r['extended'] for g in groups.values() for r in g})==645 and
          all(len({r['extended'] for r in g})==1 for g in groups.values()),'extended groups')
    return base,groups


FEATURES=('neg','one','few','dense','low','small','large','pair')
def vec(group):
    return np.array([len(group),1]+[sum(x[k] for x in group) for k in FEATURES],dtype=int)


def optimize(t, v, target):
    """Fix total photos, minimize sum of equally weighted family-wise share errors."""
    requested=target-v[0]
    if not requested:
        return np.zeros(len(t),dtype=bool),0.,0.
    pool=t.sum(axis=0)+v
    share=target/pool[0]
    # Group count, density, low light (binary), small/other boxes. Pair status is outcome only.
    M=t[:,1:-1].T.astype(float)
    goal=share*pool[1:-1]-v[1:-1]
    w=np.array([1/pool[1]]+[1/pool[0]]*4+[2/pool[0]]+[1/(pool[7]+pool[8])]*2)
    n=len(t)
    m=len(w)
    eq=LinearConstraint(np.r_[t[:,0],np.zeros(m)],requested,requested)
    A=np.block([[M,-np.eye(m)],[-M,-np.eye(m)]])
    # Counts are integers. Interpolate adjacent integer penalties around fractional
    # targets to tighten the continuous relaxation without changing integer optima.
    fraction=goal-np.floor(goal)
    slope=1-2*fraction
    cut=LinearConstraint(np.c_[slope[:,None]*M,-np.eye(m)],-np.inf,
                         slope*np.floor(goal)-fraction)
    res=milp(np.r_[np.zeros(n),w],integrality=np.r_[np.ones(n),np.zeros(m)],
             bounds=Bounds(0,np.r_[np.ones(n),np.full(m,np.inf)]),
             constraints=[eq,cut,LinearConstraint(A,-np.inf,np.r_[goal,-goal])],
             options={'time_limit':12.,'mip_rel_gap':.0001})
    check(res.x is not None, res.message)
    mask=res.x[:n]>.5
    check(t[mask,0].sum()==requested,'size')
    return mask,float(res.fun),float(res.mip_gap)


def jsd(a,b):
    return round(float(jensenshannon(a,b,base=2)**2),8)


def describe(tr,va):
    density=jsd(tr[2:6],va[2:6])
    light=jsd([tr[6],tr[0]-tr[6]],[va[6],va[0]-va[6]])
    small=jsd(tr[7:9],va[7:9])
    return dict(train=tr[0],valid=va[0],test=153,train_groups=tr[1],valid_groups=va[1],
                train_pairs=tr[-1],valid_negative=va[2],valid_dense=va[5],valid_low=va[6],
                valid_small=va[7],valid_boxes=va[7]+va[8],batches=math.ceil(tr[0]/8),
                js_density=density,js_low=light,js_small=small)


def main():
    base,groups=collect()
    save('inventory.csv',base)
    ids=sorted((s for s,g in groups.items() if g[0]['split']=='train'),key=int)
    t=np.stack([vec(groups[s]) for s in ids])
    v=sum(vec(g) for g in groups.values() if g[0]['split']=='valid')
    check(len(ids)==572 and v[1]==73 and t[:,-1].sum()==749,'train groups')
    results=[]
    trial=[]
    for ratio in [None,*RATIOS]:
        if ratio:
            a,b,c=ratio
            tag='/'.join(map(str,ratio))
            requested=math.floor(Fraction(1167*b,a+b)+Fraction(1,2))
            nominal=[round(1320*p/100) for p in ratio]
        else:
            tag='current'
            requested=137
            nominal=[1030,137,153]
        target=max(137,requested)
        mask,cost,gap=optimize(t,v,target)
        tr=t[~mask].sum(0)
        va=v+t[mask].sum(0)
        results.append(dict(scenario=tag,nominal_train=nominal[0],nominal_valid=nominal[1],nominal_test=nominal[2],
                  valid_projection=requested,moved_groups=mask.sum(),**describe(tr,va),
                  objective=round(cost,10) if mask.any() else '',relative_gap=round(gap,7) if mask.any() else ''))
        for i in np.where(mask)[0]:
            trial.append(dict(scenario=tag,source=ids[i],photos=t[i,0],pairs=t[i,-1]))
        print(tag, int(tr[0]),int(va[0]),int(tr[-1]),int(va[7]),round(gap,7),flush=True)
    save('scenarios.csv',results)
    save('simulation_only.csv',trial)
    (OUT/'inputs.json').write_text(json.dumps({p.relative_to(R).as_posix():digest(p)
                    for p in (MAN,INV,SLOTS,META,PROTOCOL)},indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
