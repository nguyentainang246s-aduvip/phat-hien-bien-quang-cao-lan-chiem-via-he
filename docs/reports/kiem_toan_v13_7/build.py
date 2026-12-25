from policy import *
from viz import missed,pred
import zipfile,io,shutil,yaml
from collections import Counter
FINGERPRINT='e2d15b0532f3bd7353c2a2dd4997ad1800e517ce95acbd83c90c20c1aee4cc6d'
def identity(rs):return sha(''.join(r['n']+r['sha']+r['lab'] for r in rs).encode())
def stats(rs,keys,boxes,g):
 out={}
 for s in splits+['total']:
  ids=[i for i in keys if s=='total' or rs[i]['s']==s]
  sizes=[min(b[2]*rs[i]['w'],b[3]*rs[i]['h'])/max(rs[i]['w'],rs[i]['h']) for i in ids for b in boxes[i]]
  out[s]=dict(images=len(ids),groups=len({g.get(i) for i in ids}),boxes=len(sizes),
   negative=sum(not boxes[i] for i in ids),multi=sum(len(boxes[i])>=2 for i in ids),
   named_ai=sum(rs[i]['n'].startswith(('Gemini_Generated','ChatGPT-Image','Duck-ai-')) for i in ids),
   **{f'short_lt{t}_at{k}':sum(int(x*k<t) for x in sizes) for k in [640,960] for t in [4,8,16]})
 return out
def formatlab(bs):
 return ''.join('0 '+' '.join(f'{x:.10f}' for x in b)+'\n' for b in bs).encode()
def verify_source(rs):
 assert identity(rs)==FINGERPRINT
 assert [(r['s'],r['n']) for r in enum()]==[(r['s'],r['n']) for r in rs]
 with zipfile.ZipFile(S.with_suffix('.zip')) as z:
  for r in rs:
   for p,key in [(ip(r),'sha'),(lp(r),'lab')]:
    assert sha(p.read_bytes())==r[key]==sha(z.read(p.relative_to(S).as_posix()))
  assert z.read('data.yaml')==(S/'data.yaml').read_bytes()
  assert len(z.namelist())==2*len(rs)+1
 with zipfile.ZipFile(S.parent/'Ho_so_13_2B.zip') as z:
  p=next(f for f in z.namelist() if '07_' in f and f.endswith('csv'))
  rows=list(csv.DictReader(io.StringIO(z.read(p).decode('utf-8-sig'))))
  names={v['anh'] for v in rows}
  assert len(rows)==81 and len(names)==78 and not names.intersection(r['n'] for r in rs)
def run():
 if 'write' in sys.argv and (T.exists() or T.with_suffix('.zip').exists()):
  raise FileExistsError('Choose an unused output path')
 rs=data();verify_source(rs)
 u,rev,g,reasons=decisions(rs)
 before={r['i']:r['b'] for r in rs}
 ids=[i for i in reasons if reasons[i]=='keep']
 ug=u.groups();gg=g.groups()
 assert all(len(set(rs[i]['s'] for i in v if i in ids))<=1 for v in gg.values())
 assert all(reasons[u.get(i)]=='keep' for i in set(ADD)|set(MERGE)|set(DROP)|set(REPLACE))
 assert all(i==u.get(i) for i in set(MERGE)|set(DROP)|set(REPLACE))
 stats0=stats(rs,reasons,before,g)
 info=dict(source_fingerprint=identity(rs),source_zip_sha256=sha(S.with_suffix('.zip').read_bytes()),
  input=stats0,twins=len(rs)-len(ug),exact_excess=len(rs)-len(set(r['sha'] for r in rs)),
  source_conflicts=sum(len({rs[i]['s'] for i in v})>1 for v in gg.values()),
  out_of_bounds=sum(int(min(xy(b))<-1e-10 or max(xy(b))>1+1e-10) for r in rs for b in r['b']),
  excluded_history=dict(records=81,unique=78,reintroduced=0))
 info['actions']={s:Counter(reasons[r['i']] for r in rs if r['s']==s) for s in splits}
 after={};changes={};dst={};details=[]
 for i in ids:
  r=rs[i];bs,log=revised(rs,u,rev,i)
  assert all(iou(a,b)<.9 for a,b in itertools.combinations(bs,2)),i
  after[i]=bs
  dst[i]=formatlab(bs) if log else lp(r).read_bytes()
  if log:
   changes[i]=log
   details.append([i,r['s'],r['n'],' | '.join(log),json.dumps(before[i]),json.dumps(bs)])
 info['candidate']=stats(rs,ids,after,g)
 info['edited']=len(changes);info['edits']=Counter(l.split()[0] for v in changes.values() for l in v)
 table(D/'changes.csv','id split filename actions old_xywh new_xywh',details)
 table(D/'manifest.csv','id split filename width height source_id twin_id action image_sha256 old_label_sha256 new_label_sha256 old_n new_n',
  ([i,r['s'],r['n'],r['w'],r['h'],g.get(i),u.get(i),reasons[i],r['sha'],r['lab'],sha(dst[i]) if i in dst else '',len(r['b']),len(after[i]) if i in after else ''] for i,r in enumerate(rs)))
 table(D/'source_conflicts.csv','group train valid test retain',([k,*[' '.join(str(i) for i in v if rs[i]['s']==s) for s in splits],' '.join(str(i) for i in v if i in ids)] for k,v in gg.items() if len({rs[i]['s'] for i in v})>1))
 info['screening']={};suggestions=[];watch={}
 for size in (640,960):
  y=pred(size);meta=load(A/f'pred{size}.meta')
  assert set(y)=={i for i in reasons if rs[i]['s']!='test'}
  m=missed(rs,y);info['screening'][size]=dict(meta,images=len(y),unmatched=len(m),at_50=sum(c>=.5 for c,i,b in m))
  for c,i,b in m:
   j=u.get(i);q=flip(b) if i in rev else b
   state='excluded' if j not in after else 'matched_after' if any(iou(q,a)>=.2 for a in after[j]) else 'unresolved'
   suggestions.append((size,i,c,*b,j,state))
   if state=='unresolved' and c>=.5:watch.setdefault(j,[]).append([size,c,q])
 table(D/'proposals.csv','size id confidence x y w h representative status',suggestions)
 info['review_ids']=sorted(watch)
 from viewer import output
 output(rs,ids,changes,after,watch,reasons,g,u)
 print(info['candidate']['total'],info['edits'],len(watch),flush=True)
 path=T.with_suffix('.zip')
 if 'check' in sys.argv:
  with zipfile.ZipFile(path) as z:
   for i in ids:
    for p,key in [(ip(rs[i],T),rs[i]['sha']),(lp(rs[i],T),sha(dst[i]))]:
     assert sha(p.read_bytes())==key==sha(z.read(p.relative_to(T).as_posix()))
   assert len(z.namelist())==2*len(ids)+1
  info['zip_sha256']=sha(path.read_bytes());info['zip_bytes']=path.stat().st_size
  save(D/'audit.json',info)
  print('verified', info['zip_sha256'])
  return
 if 'write' not in sys.argv:return
 assert not T.exists() and not path.exists(),'Choose an unused output path'
 for s in splits:
  for p in ['images','labels']:(T/s/p).mkdir(parents=True,exist_ok=True)
 (T/'data.yaml').write_text('train: train/images\nval: valid/images\ntest: test/images\nnc: 1\nnames:\n  0: bien-quang-cao\n',encoding='utf8')
 for i in ids:
  r=rs[i];shutil.copyfile(ip(r),ip(r,T));lp(r,T).write_bytes(dst[i])
 with zipfile.ZipFile(path,'x') as z:
  for p in sorted(T.rglob('*')):
   if p.is_file():z.writestr(zipfile.ZipInfo(p.relative_to(T).as_posix(),(2026,1,1,0,0,0)),p.read_bytes())
 info['zip_sha256']=sha(path.read_bytes());info['zip_bytes']=path.stat().st_size
 save(D/'audit.json',info)
 print('built',info['zip_sha256'])
if __name__=='__main__':run()

