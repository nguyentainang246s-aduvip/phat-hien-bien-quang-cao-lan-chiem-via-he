from base import *
import onnxruntime as ort
opt=ort.SessionOptions()
opt.intra_op_num_threads=4
opt.inter_op_num_threads=1
model=R/'models/best.onnx'
net=ort.InferenceSession(str(model),sess_options=opt,providers=['CPUExecutionProvider'])
def predict(im,size):
 h,w=im.shape[:2];k=size/max(h,w)
 nw,nh=round(w*k),round(h*k)
 l,t=(size-nw)//2,(size-nh)//2
 buf=np.full((size,size,3),114,np.uint8)
 buf[t:t+nh,l:l+nw]=cv2.resize(im,(nw,nh))
 arr=np.ascontiguousarray(buf[:,:,::-1].transpose(2,0,1)[None],np.float32)/255.
 pred=net.run(None,{net.get_inputs()[0].name:arr})[0][0]
 out=[]
 for x,y,u,v,c,cls in pred.tolist():
  if c<.2:continue
  assert cls==0
  x,u=np.clip([(x-l)/nw,(u-l)/nw],0,1).tolist()
  y,v=np.clip([(y-t)/nh,(v-t)/nh],0,1).tolist()
  if u>x and v>y:out.append([c,(x+u)/2,(y+v)/2,u-x,v-y])
 return out
if __name__=='__main__':
 size=int(sys.argv[1]);p=A/f'pred{size}.jsonl'
 with p.open('w') as f:
  for r in enum():
   if r['s']=='test':continue
   o=predict(cv2.imread(str(ip(r))),size)
   print(json.dumps([r['i'],o]),file=f,flush=True)
   if r['i']%500==0:print(r['i'],len(o),flush=True)
 save(A/f'pred{size}.meta',dict(sha=sha(model.read_bytes()),size=size,ort=ort.__version__))

