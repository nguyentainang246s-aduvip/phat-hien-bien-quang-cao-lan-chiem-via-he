from base import *
def pred(size=640):
 return dict(json.loads(s) for s in (A/f'pred{size}.jsonl').read_text().splitlines())
def missed(rs,y):
 return sorted([(round(c,4),i,b) for i in y for c,*b in y[i] if max([iou(a,b) for a in rs[i]['b']]+[0])<.20],reverse=True)
def box(im,b,col):
 h,w=im.shape[:2];x,y,u,v=np.rint(xy(b)*[w,h,w,h]).astype(int)
 cv2.rectangle(im,(x,y),(u,v),col,1)
def sheet(items,name,w=300,h=176,cols=4):
 rs=data()
 def tile(item):
  i,b,t=item
  r=rs[i];im=cv2.imread(str(ip(r)))
  im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
  for old in r['b']:box(im,old,(0,255,0))
  if b is not None:box(im,b,(0,0,255))
  im=cv2.copyMakeBorder(im,19,0,0,0,cv2.BORDER_CONSTANT)
  cv2.putText(im,f'{i} {t}',(2,15),0,.52,(255,255,255),1,cv2.LINE_AA)
  return im
 with ThreadPoolExecutor(5) as ex:parts=list(ex.map(tile,items))
 if not parts:return
 parts.extend([np.zeros_like(parts[0])]*((-len(parts))%cols))
 cv2.imwrite(str(A/(name+'.jpg')),np.vstack([np.hstack(parts[i:i+cols]) for i in range(0,len(parts),cols)]),[1,93])
if __name__=='__main__':
 rs=data();y=pred();m=missed(rs,y)
 print(len(y),len(m),[(v,sum(c>=v for c,*_ in m),sum(c>=v and not rs[i]['b'] for c,i,b in m)) for v in [.9,.8,.7,.6,.5,.4,.3,.2]])
 seen=set();todo=[]
 for c,i,b in m:
  k=(rs[i]['n'].split('.rf.')[0],round(min(b[0],1-b[0]),1),round(b[1],1))
  if k not in seen:todo.append((i,b,str(c)))
  seen.add(k)
 print(len(todo))
 for off in range(0,len(todo),40):sheet(todo[off:off+40],'miss'+str(off))
 sheet([(i,None,'') for i in [1251,1902,1245,1897,172,231,1381,1785,2548,2551,2544,2549]],'check',350,196)

