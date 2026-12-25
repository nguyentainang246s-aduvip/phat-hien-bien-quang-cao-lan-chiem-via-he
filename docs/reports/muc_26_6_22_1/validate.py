from scenes import *
import re
r=rows(HERE/'decisions.csv')
assert len(r)==37
a={x['file']:x for x in A}
linked=set()
for row in r:
    x,y=a[row['left']],a[row['right']]
    assert x['subset']!=y['subset'] and x['group']!=y['group']
    if row['decision']=='group':
        linked.update([row['left'],row['right']])
groups=rows(HERE/'clusters.csv')
allids=[i+'.jpg' for g in groups for s in ['train','valid','test'] for i in g[s].split()]
assert len(groups)==16 and len(set(allids))==len(allids)==71 and len(linked)==47
assert linked<=set(allids)
for row in r:
    if row['decision']=='group':
        assert sum(all(row[k][:-4] in g[row[s]].split() for k,s in [('left','split1'),('right','split2')]) for g in groups)==1
neg=rows(HERE/'negative_review.csv')
assert len(neg)==98 and all(not labels(a[v['file']]) and v['subset']!='test' for v in neg)
lab=rows(HERE/'label_review.csv')
assert sum(len(r['lines'].split()) for r in lab)==19
assert all(r['subset']!='test' for r in lab)
sampling=rows(HERE/'sampling.csv')
assert [int(x['batches8']) for x in sampling[:4]]==[116,181,116,116]
d=rows(HERE/'direction.csv')
assert len(d)==749 and all(float(r['planned'])>float(r['other']) for r in d)
for name in ('loader_check.json','verification.json'):
    assert json.loads((HERE/name).read_bytes())==json.loads((PREV/name).read_bytes())
for name in re.findall(r'\]\(([^)]+)\)',(HERE/'README.md').read_text(encoding='utf-8')):
    assert (HERE/name).exists(),name
for line in (PREV/'SHA256SUMS').read_text().splitlines():
    digest,name=line.split()
    with (DATA.parent/name).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest
print('Checks passed: 3 ZIPs, 37 decisions, 16 components, 71 representatives, 98 negatives, 17 label cases, 749 orientations')
