"""Mục 26.6.22.2. Build an auditable plan from immutable parent labels."""
import sys,json
from collections import Counter
from pathlib import Path
from decimal import Decimal as D
HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'muc_26_6_22'
AUDIT=HERE.parent/'muc_26_6_22_1'
sys.path.insert(0,str(PRIOR))
from split import DATA, inputs, sha, check, save, readcsv, labelpath, labels, optimize

NAME='v15_1_final'
# 1-based lines of frozen A, not renumbered after removals.
REMOVE={
  1073:[5],1076:[4],1182:[6,7],1184:[4],1186:[1],
  1933:[1,3],1935:[2,3],1989:[4,7],1991:[4,5],
  746:[3],1996:[3],1838:[4],2457:[4,6,7,8],2459:[4,8],
  # Further views in the reviewed scenes. Only clearly elevated targets.
  1060:[5,6],1062:[1,3],1063:[1,4],745:[7],2461:[1],1840:[1],
}
# Pixel edges of visible freestanding yellow unit, clipped to image, including legs.
ADD={1569:(1228,440,1364,739),1573:(1217,377,1335,587),1574:(1147,291,1268,540)}
def corrected(r):
    i=int(r['id'])
    raw=labelpath(r).read_bytes()
    check(sha(raw)==r['new_label_sha256'],i)
    if i not in REMOVE and i not in ADD:return raw
    lines=raw.decode('utf-8-sig').strip().splitlines()
    drop=REMOVE.get(i,[])
    check(len(lines)==int(r['new_n']) and all(1<=k<=len(lines) for k in drop),i)
    result=[s for j,s in enumerate(lines,1) if j not in drop]
    if i in ADD:
        x,y,u,v=map(D,ADD[i]);w,h=D(r['width']),D(r['height'])
        check(0<=x<u<=w and 0<=y<v<=h,i)
        vals=((x+u)/(2*w),(y+v)/(2*h),(u-x)/w,(v-y)/h)
        result.append('0 '+' '.join(f'{z:.12f}' for z in vals))
    check(bool(result),i)
    return ''.join(s+'\n' for s in result).encode()

def pair(t):
    return (int(t['left'].split('.')[0].lstrip('A')),int(t['right'].split('.')[0].lstrip('A')))
def links(a):
    decisions=readcsv(AUDIT/'decisions.csv')
    known={pair(t):t for t in decisions}
    past=set(pair(t) for t in readcsv(AUDIT/'inner.csv'))
    more=set(pair(t) for t in readcsv(HERE/'rescan.csv'))
    avoid={(511,2327),(1781,1859),(278,357),(174,176),(1595,1735),
           (1677,2444),(1595,1677),(1735,2444),(1595,2444),
           (305,1254),(650,651),(1743,2248)}
    protect={(94,110):'Same sign, motorcycles, pole and curb. Road background differs.',
             (150,255):'Same corner, roof lines, cables and shop structure. Shop text differs.',
             (47,207):'Similar boards, pavement and traffic layout. Keep together conservatively.',
             (75,344):'Matching Banh mi lettering, roadside market, gate and shelter.',
             (410,706):'Same Thu Trang pharmacy and street under rain in daylight and at night.',
             (1175,1591):'Bun bo Hue scene, same family as A01176 and A01591.'}
    check({pair(r) for r in decisions if r['decision']=='skip'}==avoid.intersection(known),'decision mismatch')
    check((more-past)<=set(protect)|avoid,'unreviewed rescan pair')
    table=[]
    for x,y in sorted(set(known)|past|more):
        t=known.get((x,y),{})
        keep=(x,y) not in avoid
        note=protect.get((x,y),t.get('reason','Repeated scene, already in one split.' if keep else 'Only overlay, logo, text or generic street similarity.'))
        table.append(dict(left=x,right=y,g1=a[str(x)]['source_id'],g2=a[str(y)]['source_id'],
            before=t.get('decision','same_split' if (x,y) in past else 'rescan'),rescan=int((x,y) in more),
            bind=int(keep),note=note))
    return table
def plan():
    a,b=inputs()
    old={r['a_id']:r for r in readcsv(PRIOR/'assignment.csv')}
    check(sha((PRIOR/'assignment.csv').read_bytes().replace(b'\r\n',b'\n'))=='f5d41220f368667a01551c9bd50b7e3abb5483ead0b403f88c073e93e2667cef','parent assignment')
    review=readcsv(AUDIT/'label_review.csv')
    for t in review:
        i=int(t['file'][1:-4])
        check((t['action']=='check_missing' and i in ADD) or (i in REMOVE and set(map(int,t['lines'].split()))<=set(REMOVE[i])),i)
    edges=links(a)
    parent={int(r['source_id']):int(r['source_id']) for r in a.values()}
    def root(i):
        i=int(i)
        while i!=parent[i]:i=parent[i]
        return i
    for row in edges:
        if row['bind']:
            lo,hi=sorted([root(row['g1']),root(row['g2'])])
            parent[hi]=lo
    features=[]; edits=[];first=set()
    for row in readcsv(PRIOR/'features.csv'):
        i=row['a_id'];n=int(i);r=a[i]
        check(row['group']==old[i]['group']==r['source_id'],i)
        new=corrected(r)
        gets=sha(new)
        if n in REMOVE or n in ADD:
            edits.append(dict(file=f'A{n:05d}.jpg',remove=' '.join(map(str,REMOVE.get(n,[]))),
                add_xyxy=' '.join(map(str,ADD.get(n,[]))),variant=f'B{n:05d}.jpg' if i in b else '',
                previous=r['new_label_sha256'],corrected=gets))
        W,H=D(r['width']),D(r['height'])
        sides=[min(w*W,h*H)/max(W,H) for x,y,w,h in labels(new)]
        small=sum(s*640<16 for s in sides)
        count=len(sides)
        group=root(row['group'])
        feat={k:(v if k in ('a_id','old') else int(v)) for k,v in row.items() if k!='group'}
        feat.update(boxes=count,negatives=int(not count),single=int(count==1),crowded=int(count>=5),
            tiny640=sum(s*640<8 for s in sides),small640=small,large640=sum(s*640>=32 for s in sides),
            b_boxes=count*int(i in b),b_negative=int(not count and i in b),b_small=small*int(i in b),
            small960=sum(s*960<16 for s in sides),scene_count=int(group not in first),group=group)
        first.add(group)
        features.append(feat)
    check(len(features)==len(a)==len({f['a_id'] for f in features}), 'coverage')
    assignment,stats=optimize(features,(70,15,15))
    plan=[dict(a_id=f['a_id'],source=f['source'],group=f['group'],old=old[f['a_id']]['split'],
        split=assignment[f['group']],paired=f['paired']) for f in features]
    for e in edges:
        e.update(split1=assignment[root(e['g1'])],split2=assignment[root(e['g2'])])
        check(not e['bind'] or e['split1']==e['split2'],e)
    save(HERE/'edges.csv',edges)
    save(HERE/'changes.csv',edits)
    save(HERE/'features.csv',features)
    save(HERE/'assignment.csv',plan)
    save(HERE/'balance.csv',stats)
    print('bound',Counter(t['before'] for t in edges if t['bind']),'all',len(edges),'groups',len(first))
    print('edits',len(edits),sum(map(len,REMOVE.values())),sum(bool(r['variant']) for r in edits))
    print('lock',sha((HERE/'assignment.csv').read_bytes()))
    print(*stats,sep='\n')
if __name__=='__main__':plan()
