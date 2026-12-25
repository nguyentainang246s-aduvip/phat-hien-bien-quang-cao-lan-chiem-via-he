from base import *
# Search local correspondences including translated, cropped and mirrored views
cv2.setRNGSeed(421)
from groups import *
rs=data()
u,rev=twins(rs)
subset=sorted(u.groups())
def feat(r):
 im=cv2.imread(str(ip(r)),0)
 im=cv2.resize(im,(608,352),interpolation=cv2.INTER_AREA)
 out=[]
 for g in (im[40:308],cv2.flip(im,1)[48:231]):
  k,d=cv2.SIFT_create(nfeatures=400).detectAndCompute(g,None)
  out.append((np.float32([a.pt for a in k]),np.sqrt(d/(d.sum(1,keepdims=True)+1e-9))))
 return out
with ThreadPoolExecutor(5) as ex:features=dict(zip(subset,ex.map(feat,[rs[i] for i in subset])))
print('features done',flush=True)
def verify(i,j,f):
 p,u=features[i][0];q,v=features[j][f]
 mat=cv2.BFMatcher().knnMatch(u,v,k=2)
 m=[a for a,b in mat if a.distance<.74*b.distance]
 if len(m)<6:return
 x=np.float32([p[a.queryIdx] for a in m]);y=np.float32([q[a.trainIdx] for a in m])
 h,k=cv2.estimateAffinePartial2D(x,y,method=cv2.RANSAC,ransacReprojThreshold=3.5)
 if h is None:return
 pts=x[k.ravel()>0];area=cv2.contourArea(cv2.convexHull(pts))/(608*268)
 if .45<np.linalg.norm(h[0,:2])<2.2 and len(pts)>=6 and area>.006:return [i,j,f,len(pts),round(area,4),rs[i]['s']!=rs[j]['s']]
def match(ix):
 idx=np.concatenate([np.full(len(features[i][f][1]),i*2+f) for i in ix for f in [0,1]])
 desc=np.concatenate([features[i][f][1] for i in ix for f in [0,1]])
 tree=cv2.flann_Index(desc,dict(algorithm=1,trees=3))
 cand=set()
 for i in subset:
  if i>=max(ix):break
  nn,ds=tree.knnSearch(features[i][0][1],4,params={'checks':32})
  ids=idx[nn];ids[ds>.18]=-1
  for z,count in collections.Counter(ids.ravel().tolist()).items():
   if z//2>i and count>=7:cand.add((i,z//2,z%2))
 print(len(cand),'candidate pairs',flush=True)
 with ThreadPoolExecutor(5) as ex:return [v for v in ex.map(lambda a:verify(*a),sorted(cand)) if v]
out=[]
for s in ['test','valid']:
 out+=match([r['i'] for r in rs if r['s']==s and r['i'] in subset])
 table(A/'deep.csv','i j flip inliers area cross',sorted(out,key=lambda v:-v[3]))
 print(s,len(out),sum(v[-1] for v in out),flush=True)

