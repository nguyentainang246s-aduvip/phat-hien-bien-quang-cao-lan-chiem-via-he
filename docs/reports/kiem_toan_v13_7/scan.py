from base import *
def scan(r):
 p=ip(r);q=lp(r)
 raw=p.read_bytes();lab=q.read_bytes()
 with Image.open(p) as im:
  ori=im.getexif().get(274,1);im.verify()
 img=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
 h,w=img.shape[:2]
 assert ori==1 and min(w,h)>9 and raw.endswith(b'\xff\xd9'),p
 boxes=[]
 for row in lab.decode('utf-8-sig').splitlines():
  if not row.strip():continue
  c,*b=map(float,row.split())
  assert c==0 and len(b)==4 and all(0<=z<=1 for z in b) and min(b[2:])>0,p
  boxes.append(b)
 g=cv2.resize(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),(256,160),interpolation=cv2.INTER_AREA)
 r.update(sha=sha(raw),lab=sha(lab),pix=sha(img.tobytes()),rev=sha(cv2.flip(img,1).tobytes()),w=w,h=h,b=boxes)
 return r,g
def normalized(g):
 v=g.astype(np.float32).reshape(len(g),-1)
 v-=v.mean(1,keepdims=True)
 return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-6)
def pairs(rs,gs):
 small=np.array([cv2.resize(g,(48,32),interpolation=cv2.INTER_AREA) for g in gs])
 big=normalized(gs);sm=normalized(small)
 out=[]
 for f in (0,1):
  a=sm@normalized(small[:,:,::-1] if f else small).T
  b=normalized(gs[:,:,::-1]) if f else big
  for i,j in zip(*np.where(np.triu(a>=.72,k=1))):
   c=float(big[i]@b[j])
   if c>=.6:out.append((int(i),int(j),f,round(c,6),round(float(a[i,j]),6),rs[i]['s']!=rs[j]['s']))
 out.sort(key=lambda row:-row[3])
 table(A/'pairs.csv','i j flip ncc ncc_small cross',out)
 print('candidates',len(out))
 for t in [.99999,.99,.97,.94,.90,.85,.75,.6]:
  print(t,collections.Counter((rs[i]['s'],rs[j]['s']) for i,j,f,c,*_ in out if c>=t))
if __name__=='__main__':
 with ThreadPoolExecutor(5) as pool:rs,gs=zip(*pool.map(scan,enum()))
 save(A/'rows.json',rs);np.save(A/'gray.npy',np.array(gs))
 for s in splits:
  t=[r for r in rs if r['s']==s]
  print(s,len(t),sum(len(r['b']) for r in t),sum(not r['b'] for r in t),len(set(r['sha'] for r in t)),len(set(min(r['pix'],r['rev']) for r in t)))
 print(collections.Counter((r['w'],r['h']) for r in rs).most_common(10))
 print('out',collections.Counter(round(max(-xy(b).min(),xy(b).max()-1),7) for r in rs for b in r['b'] if xy(b).min()<-1e-8 or xy(b).max()>1.00000001).most_common(15))
 print('overlap',[(r['i'],round(iou(a,b),3)) for r in rs for a,b in itertools.combinations(r['b'],2) if iou(a,b)>.85][:30])
 pairs(rs,np.array(gs))

