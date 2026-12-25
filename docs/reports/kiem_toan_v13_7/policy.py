from groups import *
# IDs are zero-based, ordered by split and lowercase filename. Bound to the original manifest.
# Common scene or common generation template after visual comparison.
LINKS=[
 (205,2540),(205,2484),(170,2484),(2054,2484),(1653,2484),
 (1,2185),(459,2380),(1200,2380),(105,2053),(105,2050),(1925,2238),
 (844,2275),(843,2275),(1421,2294),(1442,2536),(92,2150),(96,2082),
 (544,2091),(544,2089),(1560,2250),(2008,2250),(64,2410),
 (323,2551),(1966,2547),(927,2551),(489,2327),(516,2327),
 (646,2537),(613,2537),(1424,2563),(409,2277),(1799,2505),
 (1850,2296),(738,2441),(1951,2428),(0,2182),(29,2254),
 (1077,827),(350,2334),(374,2334),(399,2334)]
# Manual decisions, normalized xywh is computed only at build time.
# Join the board and the support, or pieces of a single panel.
MERGE={103:[(2,1),(4,3)],137:[(1,0)],222:[(1,0)],266:[(2,1)],
 504:[(2,1)],762:[(2,1)],1351:[(2,1)],
 2475:[(1,2)],2533:[(1,0)],1842:[(1,0)]}
DROP={1401:[1],1403:[1],1187:[3,4],1842:[3],1074:[3]}
# Pixel coordinates on the specified original image. No model-derived test annotations.
ADD={
 419:[(434,336,471,476)],731:[(948,199,970,241)],
 763:[(610,333,628,369)],1470:[(48,328,75,374)],
 1861:[(0,461,26,540)],1938:[(1027,122,1047,157)],
 2044:[(629,117,646,169)],2277:[(98,179,121,208)],
 535:[(1001,241,1029,278)],296:[(1351,240,1373,286)],
 2176:[(209,231,227,259),(226,217,251,254)],
 2184:[(661,332,714,447)],585:[(788,487,805,548)],
 850:[(938,235,993,374)],1458:[(334,405,524,710)],
 1677:[(981,122,1034,228)],2132:[(742,241,775,304)],
 2115:[(130,332,165,405)],2212:[(195,310,220,358)],
 1307:[(995,256,1035,320)],1389:[(103,343,133,395)],
 2088:[(871,262,891,299)],
 2122:[(1111,267,1145,336)],2250:[(750,383,1028,609)],
 2253:[(548,346,714,519)],869:[(374,241,448,405)],
 250:[(8,284,45,390)],1761:[(957,219,991,277)],
 1798:[(649,260,696,355)],
 1123:[(1269,210,1308,260)],2140:[(984,269,1014,355)],
 1383:[(241,282,270,372)],1293:[(1033,363,1058,408)],
 1874:[(143,201,174,246)],1357:[(2,286,34,352)],
 1108:[(510,468,545,541)],1099:[(298,83,320,115)],
 1724:[(843,249,866,294)],2228:[(210,288,235,329)],
 2296:[(829,364,900,483)]}
REPLACE={2067:{0:(697,420,829,634)}}
# Mixed annotations on elevated signs, or a contact sheet rather than a single camera.
HOLD={1058:'montage',1077:'mixed_height',1078:'mixed_height',1080:'mixed_height',
      827:'mixed_height'}
# Test has two renditions of each of these scenes. Keep the version showing both feet on 2551.
# Keep first variant consistently for the other scenes.
REPEAT={2547:2551,2549:2543,2550:2545}
def grouped(rs):
 u,rev=twins(rs);g=source(rs,u)
 for i,j in LINKS:g.join(i,j)
 return u,rev,g
def decisions(rs):
 u,rev,g=grouped(rs)
 rank={k:max(splits.index(rs[i]['s']) for i in v) for k,v in g.groups().items()}
 reasons={}
 for r in rs:
  i=r['i'];k=u.get(i)
  if i!=k:why='twin_flip' if i in rev else 'twin'
  elif k in REPEAT:why='scene_repeat'
  elif splits.index(r['s'])!=rank[g.get(i)]:why='source_overlap'
  elif k in HOLD:why=HOLD[k]
  else:why='keep'
  reasons[i]=why
 return u,rev,g,reasons
def norm(c,w,h):
 x,y,a,b=c
 assert 0<=x<a<=w and 0<=y<b<=h,c
 return [(x+a)/(2*w),(y+b)/(2*h),(a-x)/w,(b-y)/h]
def revised(rs,u,rev,i):
 r=rs[i];w,h=r['w'],r['h'];m=[w,h]*2
 original=r['b'];bs=dict(enumerate(original));log=[]
 for k,t in MERGE.get(i,[]):
  a,b=xy(bs[k]),xy(bs.pop(t))
  bs[k]=norm(np.r_[np.minimum(a[:2],b[:2]),np.maximum(a[2:],b[2:])]*m,w,h)
  log.append(f'merge {k}+{t}')
 for k in DROP.get(i,[]):
  del bs[k];log.append(f'remove {k}')
 for k,b in REPLACE.get(i,{}).items():bs[k]=norm(b,w,h);log.append(f'extend {k}')
 out=list(bs.values())
 for j in ADD:
  if u.get(j)!=i:continue
  for coords in ADD.get(j,[]):
   b=norm(coords,rs[j]['w'],rs[j]['h'])
   if j in rev:b=flip(b)
   out.append(b);log.append(f'add from {j}')
 for k,b in enumerate(out):
  c=xy(b)
  if min(c)<-1e-10 or max(c)>1+1e-10:
   assert min(c)>-1e-6 and max(c)<1.000001
   out[k]=norm(np.clip(c,0,1),1,1);log.append(f'round {k}')
 return out,log
if __name__=='__main__':
 rs=data();u,rev,g,reasons=decisions(rs)
 for s in splits:
  print(s,collections.Counter(reasons[r['i']] for r in rs if r['s']==s))
 for k in set(ADD)|set(REPLACE)|set(MERGE)|set(DROP):
  if reasons[u.get(k)]!='keep':print('unused',k,reasons[u.get(k)])
  else:revised(rs,u,rev,u.get(k))
 print('1074',rs[1074]['b'])
 print('groups',len(g.groups()),sum(len({rs[i]['s'] for i in v})>1 for v in g.groups().values()))

