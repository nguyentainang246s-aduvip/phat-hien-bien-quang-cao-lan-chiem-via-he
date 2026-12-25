from viewer import *
from notes import NOTES
import subprocess
def main():
 info=load(D/'audit.json')
 assert set(info['review_ids'])==set(NOTES)
 v=load(D/'verified.json')
 assert v['zip_sha256']==info['zip_sha256']==sha(T.with_suffix('.zip').read_bytes())
 rs=data()
 import policy
 u,rev,g,reasons=policy.decisions(rs)
 ids=[i for i in reasons if reasons[i]=='keep']
 after={};changes={}
 for i in ids:
  bs,log=policy.revised(rs,u,rev,i)
  if log:changes[i]=log
  after[i]=bs
  assert np.allclose(np.array([list(map(float,l.split()[1:])) for l in lp(rs[i],T).read_text().splitlines()]),bs,atol=1e-9,rtol=0)
 assert len(changes)==info['edited']
 watch={}
 with (D/'proposals.csv').open(encoding='utf-8-sig') as f:
  for p in csv.DictReader(f):
   if p['status']!='unresolved' or float(p['confidence'])<.5:continue
   b=[float(p[a]) for a in 'xywh'];j=int(p['representative'])
   watch.setdefault(j,[]).append([int(p['size']),float(p['confidence']),flip(b) if int(p['id']) in rev else b])
 assert set(watch)==set(NOTES)
 table(D/'review_notes.csv','id split filename decision explanation max_confidence',([i,rs[i]['s'],rs[i]['n'],flag,msg,max(x[1] for x in watch[i])] for i,(flag,msg) in sorted(NOTES.items())))
 output(rs,ids,changes,after,watch,reasons,g,u)
 page=(D/'review.html').read_text('utf8')
 js=page.split('<script>')[1].split('</script>')[0]
 assert not any(not (D/'../../../data/datasets/v13_7'/r['s']/'images'/r['n']).exists() for r in rs)
 tmp=A/'testview.js'
 tmp.write_text("""
const dom={};
const document={getElementById(id){return dom[id]??={value:id=='mode'?'ed':'',style:{},classList:{toggle(){}},getContext(){return {drawImage(){},setLineDash(){},strokeRect(){}}}}}};
class Image {set src(value){this.width=100;this.height=100;this.onload()}}
"""+js+"""
for(let [m,n] of Object.entries({ed:EDIT,scope:20,keep:1320,empty:115,qa:40,all:2566})){
 el('mode').value=m;filter();if(list.length!=n)throw Error(m+' '+list.length);move(-1);move(1)}
el('find').value='2067';filter();if(list.length!==1||list[0].s!='valid')throw Error('search');
""".replace('EDIT',str(len(changes))),encoding='utf8')
 subprocess.run(['node',str(tmp)],check=True)
 print('PASS review filters, labels, ZIP, paths',len(changes),len(ids),len(watch))
 print('splits',collections.Counter(rs[i]['s'] for i in changes),collections.Counter(rs[i]['s'] for i,(flag,_) in NOTES.items() if flag=='scope'))
if __name__=='__main__':main()

