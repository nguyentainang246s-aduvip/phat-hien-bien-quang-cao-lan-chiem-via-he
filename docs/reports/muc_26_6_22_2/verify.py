"""Check all published files against the parents, the assignment and both annotation formats."""
import hashlib, json, yaml, zipfile
from collections import defaultdict,Counter
from decimal import Decimal
from pathlib import Path
from plan import HERE, PRIOR, AUDIT
from split import DATA, BASE, OLD, inputs, readcsv, sha, check

root=DATA/'v15_1_final'
parents,variants=inputs()
plan={r['a_id']:r for r in readcsv(HERE/'assignment.csv')}
check(set(plan)==set(parents),'representatives')
records=readcsv(HERE/'manifest.csv')
changes={r['file']:r for r in readcsv(HERE/'changes.csv')}
original={r['file']:r for r in readcsv(PRIOR/'manifest_v15.csv')}
changed_files=[]
actual=defaultdict(set)
seen=set()
groups=defaultdict(set)
members=defaultdict(set)
digests=set()
report={}
def parse(raw):
    return [tuple(map(Decimal,t.split())) for t in raw.decode('utf-8-sig').splitlines() if t.strip()]

for subset in ['train','valid','test','reserve/valid','reserve/test']:
    folder=root/subset
    rows=readcsv(folder/'manifest.csv')
    check(rows==[r for r in records if r['subset']==subset],subset)
    check({p.name for p in (folder/'images').iterdir()}=={r['file'] for r in rows},subset)
    check({p.stem for p in (folder/'labels').iterdir()}=={Path(r['file']).stem for r in rows},subset)
    active=not subset.startswith('reserve/')
    if active:
        coco=json.loads((folder/'instances.json').read_bytes())
        check(coco['categories']==[dict(id=1,name='bien-quang-cao')],subset)
        ci={r['file_name']:r for r in coco['images']}
        check(len(rows)==len(ci)==len(coco['images'])==len({r['id'] for r in ci.values()}),subset)
        ca=defaultdict(list)
        for box in coco['annotations']:
            check(box['category_id']==1 and box['iscrowd']==0,box)
            ca[box['image_id']].append(box)
    cnt=Counter()
    for row in rows:
        i=row['a_id']
        kind=row['kind']
        r=parents[i]
        split=plan[i]['split']
        check((i,kind) not in seen and row['group']==plan[i]['group'] and r['source_id']==plan[i]['source'],i)
        seen.add((i,kind))
        groups[r['source_id']].add(split)
        members[split].add(row['group'])
        actual[row['group']].add(split)
        is_b=kind=='B'
        check(subset==(split if not is_b or split=='train' else 'reserve/'+split),i)
        digest=variants[i]['b_sha'] if is_b else r['image_sha256']
        img=folder/'images'/row['file']
        check(sha(img.read_bytes())==digest==row['image_sha256'] and digest not in digests,i)
        digests.add(digest)
        truth=parse((BASE/r['split']/'labels'/Path(r['filename']).with_suffix('.txt')).read_bytes())
        raw=(folder/'labels'/img.with_suffix('.txt').name).read_bytes()
        check(sha(raw)==row['label_sha256'],i)
        before=original[row['file']]
        check(digest==before['image_sha256'],i)
        if sha(raw)!=before['label_sha256']:changed_files.append(row['file'])
        edit=changes.get('A'+i.zfill(5)+'.jpg')
        if edit:
            check(edit['previous']==r['new_label_sha256'],i)
            gone=set(map(int,edit['remove'].split()))
            truth=[v for j,v in enumerate(truth,1) if j not in gone]
            if edit['add_xyxy']:
                l,t,u,v=map(Decimal,edit['add_xyxy'].split())
                w,h=Decimal(r['width']),Decimal(r['height'])
                coords=((l+u)/2/w,(t+v)/2/h,(u-l)/w,(v-t)/h)
                truth.append((0,*(c.quantize(Decimal('1e-12')) for c in coords)))
        if not is_b:
            check(sha(raw)==(edit['corrected'] if edit else r['new_label_sha256']),i)
        boxes=parse(raw)
        check(len(boxes)==len(truth)==len(set(boxes))==int(row['boxes']),i)
        flip=is_b and variants[i]['flip']=='1'
        check(int(row['flip'])==int(flip),i)
        cnt['images']+=1
        cnt['flipped']+=int(flip)
        cnt['negatives']+=int(not boxes)
        cnt['boxes']+=len(boxes)
        cnt['variants']+=int(is_b)
        W,H=int(r['width']),int(r['height'])
        if active:
            meta=ci[row['file']]
            cboxes=ca[meta['id']]
            check((meta['width'],meta['height'],len(cboxes))==(W,H,len(boxes)),i)
        for j,((c,x,y,w,h),(C,X,Y,U,V)) in enumerate(zip(boxes,truth)):
            check(c==C==0 and (y,w,h)==(Y,U,V) and (x+X==1 if flip else x==X),i)
            check(min(w,h)>0 and min(x-w/2,1-x-w/2,y-h/2,1-y-h/2)>=Decimal('-1e-8'),i)
            cnt['small640']+=int(min(w*W,h*H)*640<16*max(W,H))
            if active:
                left,top,bw,bh=cboxes[j]['bbox']
                delta=[left+bw/2-float(x*W),top+bh/2-float(y*H),bw-float(w*W),bh-float(h*H)]
                check(max(map(abs,delta))<1e-5 and cboxes[j]['area']==bw*bh,i)
    if active:
        check(len(coco['annotations'])==cnt['boxes'],subset)
    report[subset]=dict(cnt)
check(seen=={(i,'A') for i in parents}|{(i,'B') for i in variants},'coverage')
check(len(groups)==732 and all(len(s)==1 for s in groups.values()),'source overlap')
check([report[s]['images'] for s in report]==[1448,198,198,112,113],'counts')
for file in ['data.yaml','final.yaml']:
    cfg=yaml.safe_load((root/file).read_bytes())
    expected={'train':'train/images','val':'valid/images','nc':1,'names':{0:'bien-quang-cao'}}
    if file=='final.yaml':
        expected['test']='test/images'
    check(cfg==expected,file)
packages={'fit':{'train','valid','data.yaml'},'test':{'test','final.yaml'},'reserve':{'reserve'}}
checks=dict(reversed(line.split()) for line in (HERE/'SHA256SUMS').read_text().splitlines())
for key,allowed in packages.items():
    path=DATA/f'v15_1_final_{key}.zip'
    with path.open('rb') as fp:
        check(hashlib.file_digest(fp,'sha256').hexdigest()==checks[path.name],path)
    files={p.relative_to(DATA).as_posix():p for p in root.rglob('*')
           if p.is_file() and p.relative_to(root).parts[0] in allowed and p.suffix!='.cache'}
    with zipfile.ZipFile(path) as z:
        check(len(z.namelist())==len(files) and set(z.namelist())==set(files),path)
        for name,p in files.items():
            check(z.read(name)==p.read_bytes(),name)
check(len(actual)==693 and all(len(s)==1 for s in actual.values()),'merged source overlap')
check(len(changed_files)==36 and set(changed_files)==set(changes)|{t['variant'] for t in changes.values() if t['variant']},'changed files')
edges=readcsv(HERE/'edges.csv')
links={(e['left'],e['right']) for e in edges if e['bind']=='1'}
for e in readcsv(AUDIT/'decisions.csv'):
    if e['decision']!='skip':
        check(tuple(str(int(e[k][1:-4])) for k in ('left','right')) in links,e)
for a,b in links:
    check(plan[a]['group']==plan[b]['group'] and plan[a]['split']==plan[b]['split'],(a,b))
check(len(links)==53,'link count')
for src in [HERE/'rescan.csv',AUDIT/'inner.csv']:
    check({(str(int(t['left'].split('.')[0].lstrip('A'))),str(int(t['right'].split('.')[0].lstrip('A')))) for t in readcsv(src)}<={(t['left'],t['right']) for t in edges},src)
phase=readcsv(root/'train/rotation.csv')
check(phase==readcsv(HERE/'rotation.csv'),'rotation')
train={r['file']:r for r in records if r['subset']=='train'}
check(len(phase)==924 and len({r['a_id'] for r in phase})==924,'slots')
for x in phase:
    for k in ('odd','even'):check(train[x[k]]['a_id']==x['a_id'] and train[x[k]]['group']==x['group'],x)
    check(x['odd']!=x['even'] or x['odd'][0]=='A',x)
check(({r['even'] for r in phase}|{r['odd'] for r in phase})==set(train),'train coverage')
phase_report={}
for k in ('odd','even'):
    names=[r[k] for r in phase]
    check(len(set(names))==924 and sum(n.startswith('B') for n in names)==262,k)
    phase_report[k]=dict(images=len(names),boxes=sum(int(train[n]['boxes']) for n in names),
                         negatives=sum(int(train[n]['boxes'])==0 for n in names))
for line in (PRIOR/'SHA256SUMS').read_text().splitlines():
    digest,oldzip=line.split()
    with (DATA/oldzip).open('rb') as f:check(hashlib.file_digest(f,'sha256').hexdigest()==digest,oldzip)
result=dict(changed_label_files=len(changed_files),checked_scene_links=len(links),phase=phase_report,subsets=report,source_groups={s:len(g) for s,g in members.items()},
            duplicate_sha256=len(records)-len(digests),overlapping_sources=0,
            checked_zips=len(packages),checked_images=len(seen),
            migration={s:dict(Counter(r['split'] for r in plan.values() if r['old']==s))
                       for s in ['train','valid','test']})
print(result)
(HERE/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
