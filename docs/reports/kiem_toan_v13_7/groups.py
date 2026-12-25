from base import *
def family(r):
 n=r['n'].split('.rf.')[0]
 if n.startswith('Gemini_Generated_Image_'):return n[:len('Gemini_Generated_Image_')+16]
 if n.startswith(('ChatGPT-Image-','0c65dbaf-')):return re.sub(r'_\d+_(png|jpg|jpeg)$','',n)
 if n.startswith(('Bon-','Canh-','Man-','Can-canh-')):return re.sub(r'\d?_png$','',n)
 if n.startswith('cctv_'):return n.split('angle_')[0]
 if n.startswith('Duck-ai-'):return re.sub(r'-\d+-_jpeg$','_jpeg',n)
 return ''
class UF:
 def __init__(self,rs):self.p=list(range(len(rs)))
 def get(self,i):
  while self.p[i]!=i:i=self.p[i]
  return i
 def join(self,i,j):
  a,b=sorted([self.get(i),self.get(j)])
  self.p[b]=a
 def groups(self):
  g=collections.defaultdict(list)
  for i in range(len(self.p)):g[self.get(i)].append(i)
  return g
def readcsv(p):return list(csv.reader(p.open(encoding='utf-8-sig')))[1:]
def twins(rs):
 u=UF(rs);rev=set()
 for i,j,f,c,*_ in readcsv(A/'pairs.csv'):
  i,j,f=int(i),int(j),int(f)
  if float(c)<.85:continue
  a,b=rs[i],rs[j]
  if a['n'].split('.rf.')[0]!=b['n'].split('.rf.')[0]:continue
  if len(a['b'])==len(b['b']) and all(max(iou(flip(x) if f else x,y) for y in b['b'])>.999 for x in a['b']):
   u.join(i,j)
   if f:rev.add(j)
 return u,rev
def source(rs,u):
 g=UF(rs);seen={}
 for r in rs:
  i=r['i'];g.join(i,u.get(i))
  k=family(r)
  if k:g.join(i,seen.setdefault(k,i))
 for i,j,f,c,*_ in readcsv(A/'pairs.csv'):
  if float(c)>=.85:g.join(int(i),int(j))
 return g
if __name__=='__main__':
 rs=data();u,rev=twins(rs);g=source(rs,u)
 print(len(u.groups()),len(g.groups()),collections.Counter(len(v) for v in u.groups().values()))
 print([(k,rs[k]['n'][:35],len(v),collections.Counter(rs[i]['s'] for i in v)) for k,v in g.groups().items() if len(set(rs[i]['s'] for i in v))>1])
 print('960',len((A/'pred960.jsonl').read_text().splitlines()))

