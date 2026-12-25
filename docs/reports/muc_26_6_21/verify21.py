"""Verify the frozen design without opening any images, model weights or test labels."""
import hashlib
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path
import csv
import yaml

D=Path(__file__).resolve().parent
R=D.parent


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def table(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def verify():
    for line in (D/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1)
        check(digest(D/name)==h,name)
    cfg=yaml.safe_load((D/'protocol_E.yaml').read_bytes())
    info=json.loads((D/'audit.json').read_bytes())
    check(cfg['status']==info['status']=='DESIGN_ONLY' and not cfg['evaluation']['test_access']
          and not cfg['dataset']['test_access'],'scope')
    for name,h in info['inputs'].items():
        check(digest(R/name)==h,name)
    ref=D/cfg['inherit']['file']
    check(digest(ref)==cfg['inherit']['sha256'],'protocol D')
    base=yaml.safe_load(ref.read_bytes())
    check(cfg['dataset']['base_zip_sha256']==base['dataset']['sha256'],'base')
    check(cfg['inherit']['initial_sha256']==info['budget']['initial_sha256'],'weights')
    check(cfg['inherit']['baseline_archive_sha256']==info['budget']['zip_sha256'],'archive')
    man=R/'kiem_toan_v13_7/manifest.csv'
    check(digest(man)==info['manifest']==base['dataset']['manifest_sha256'],'lineage')
    slots=table(D/'slots.csv')
    mapping={r['a_id']:r for r in slots}
    paired={i for i,r in mapping.items() if r['b_id']}
    check(len(slots)==len(mapping)==1030 and len(paired)==749 and
          len({mapping[i]['b_id'] for i in paired})==749,'slot coverage')
    check(len({r['a_sha'] for r in slots}|{mapping[i]['b_sha'] for i in paired})==1779,'physical input collision')
    original=table(man)
    keep={r['id']:r for r in original if r['split']=='train' and r['action']=='keep'}
    held={r['source_id'] for r in original if r['split']!='train' and r['action']=='keep'}
    check(set(keep)==mapping.keys(),'slots drift')
    for i,r in mapping.items():
        check(r['label_sha']==keep[i]['new_label_sha256'] and r['a_sha']==keep[i]['image_sha256']
              and r['source']==keep[i]['source_id'] and r['source'] not in held,i)
    excl=table(D/'excluded.csv')
    check(Counter(x['reason'] for x in excl)==dict(source_overlap=105,mixed_height=3,montage=1),'exclusions')
    check(not paired.intersection(r['a_id'] for r in excl),'excluded')
    for r in table(R/'muc_26_6_16/pairs.csv'):
        if r['split']!='train':
            continue
        if r['id'] in paired:
            x=mapping[r['id']]
            check((r['b_id'],r['flip'],r['B'])==(x['b_id'],x['flip'],x['b']),r['id'])
        else:
            check(any(e['b_id']==r['b_id'] and e['a_id']==r['id'] for e in excl),r['id'])
    check(sum(int(mapping[i]['flip']) for i in paired)==357,'flip')
    check(sum(int(mapping[i]['changed_label']) for i in paired)==33,'labels')
    check(sum(int(mapping[i]['small640']) for i in paired)==481,'small')
    check(len(table(D/'boundary.csv'))==2,'boundary')
    plan=table(D/'budget.csv')
    check(len(plan)==100,'epochs')
    seen=Counter()
    targets=[]
    for nb in (129,223):
        last=-1
        n=0
        counts=[]
        for j in range(nb*100):
            # Exact rational interpolation, independent of NumPy in audit21.
            accumulation=round(1+7*min(Fraction(j,3*nb),1))
            if j-last>=accumulation:
                n+=1
                last=j
            if (j+1)%nb==0:
                counts.append(n)
        targets.append(counts)
    for epoch,row in enumerate(plan,1):
        template=cfg['sampling']['key']
        def rank(i):
            text=template.format(block=(epoch-1)//2,a_id=i)
            return hashlib.sha256(text.encode('utf8')).digest()
        first=set(sorted(paired,key=rank)[:374])
        b=first if epoch%2 else paired-first
        if epoch%2:
            prev=b
        else:
            check(not b&prev and b|prev==paired,epoch)
        signature=hashlib.sha256(','.join(sorted(b,key=int)).encode('ascii')).hexdigest()
        check(int(row['epoch'])==epoch and row['b_set_sha256']==signature and
              int(row['a_count'])==1030-len(b) and int(row['b_count'])==len(b),epoch)
        check(int(row['planned_attempts'])==int(row['d_ema'])==targets[0][epoch-1]
              and int(row['naive_attempts'])==targets[1][epoch-1] and
              int(row['d_steps'])<=int(row['d_ema']),epoch)
        seen.update(b)
    check(set(seen.values())=={50} and len(seen)==749 and sum(seen.values())==37450,'balance')
    check(int(plan[-1]['d_steps'])==1677 and targets[0][-1]==1683 and targets[1][-1]==2909,'budget')
    images=table(R/'muc_26_6_17_D/images.csv')
    d,=[r for r in images if r['model']=='D_26n' and r['size']=='960' and r['group']=='valid137']
    m=cfg['evaluation']
    check((int(d['small_tp']),int(d['small_gt']),int(d['fp']))==
          (m['expected_D_small_tp'],m['small_denominator'],m['expected_D_fp']),'baseline')
    light=[r for r in table(D/m['low_light']['source']) if r['split']=='valid' and r['low']=='1']
    check(len(light)==19 and sum(int(r['nsmall']) for r in light)==8,'low light')
    print('PASS: 1030 slots, 749 twins, 109 excluded, 100 planned epochs, 37450 B draws, 1683 D attempts, 1677 D updates.')


if __name__=='__main__':
    verify()
