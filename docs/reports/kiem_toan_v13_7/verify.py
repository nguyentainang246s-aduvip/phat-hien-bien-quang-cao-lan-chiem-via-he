import os,tempfile,zipfile,collections,sys
from base import *
os.environ.update(YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',YOLO_VERBOSE='false',YOLO_CONFIG_DIR=str(A/'ultra'))
import ultralytics as ul
from ultralytics.data.dataset import YOLODataset
from ultralytics.data import utils
from unittest.mock import patch
from ultralytics.utils import LOGGER
LOGGER.setLevel(40)
def main():
 rows=list(csv.DictReader((D/'manifest.csv').open(encoding='utf-8-sig')))
 stats=load(D/'audit.json')
 assert len(rows)==stats['input']['total']['images']
 groups={};images=set();decoded=set();expected={'data.yaml'};report={}
 path=T.with_suffix('.zip')
 assert sha(path.read_bytes())==stats['zip_sha256']
 for r in rows:
  if r['action']!='keep':continue
  s=r['split'];k=r['source_id'];n=r['filename']
  assert groups.setdefault(k,s)==s
  im=T/s/'images'/n;lab=T/s/'labels'/(im.stem+'.txt')
  expected.update([im.relative_to(T).as_posix(),lab.relative_to(T).as_posix()])
  ident=sha(im.read_bytes())
  assert ident==r['image_sha256'] and ident not in images and sha(lab.read_bytes())==r['new_label_sha256']
  images.add(ident)
  arr=cv2.imread(str(im))
  key=min(sha(arr.tobytes()),sha(arr[:,::-1].tobytes()))
  assert key not in decoded
  decoded.add(key)
  labels=lab.read_text('utf8').splitlines()
  assert len(labels)==int(r['new_n'])==len(set(labels))
  for line in labels:
   cls,x,y,w,h=map(float,line.split())
   assert cls==0 and w>0 and h>0 and 0<=x<=1 and 0<=y<=1
   assert w<=2*min(x,1-x)+1e-9 and h<=2*min(y,1-y)+1e-9
 assert {f.relative_to(T).as_posix() for f in T.rglob('*') if f.is_file() and f.suffix!='.cache'}==expected
 with tempfile.TemporaryDirectory(dir=A) as tmp:
  root=Path(tmp)
  with zipfile.ZipFile(path) as z:
   assert len(z.namelist())==len(expected) and set(z.namelist())==expected and z.testzip() is None
   for f in expected:assert z.read(f)==(T/f).read_bytes()
   z.extractall(tmp)
  # Font check is unrelated to data and may request an online download.
  with patch.object(utils,'check_font',lambda *args,**kwargs: None):
   info=utils.check_det_dataset(str(root/'data.yaml'),autodownload=False)
  assert info['names']=={0:'bien-quang-cao'}
  for s in splits:
   p=Path(info['val' if s=='valid' else s])
   assert p.resolve()==(root/s/'images').resolve()
   ds=YOLODataset(img_path=str(p),data=info,imgsz=640,augment=False,cache=False,batch_size=4,task='detect')
   counts=[len(x['cls']) for x in ds.labels]
   v=dict(images=len(ds),boxes=sum(counts),negative=counts.count(0))
   assert all(stats['candidate'][s][k]==n for k,n in v.items()),v
   assert {Path(f).name for f in ds.im_files}=={r['filename'] for r in rows if r['split']==s and r['action']=='keep'}
   report[s]=v;print(s,v,flush=True)
 result=dict(zip_sha256=stats['zip_sha256'],zip_files=len(expected),zip_crc=True,byte_match=True,
  loader=ul.__version__,groups=len(groups),duplicate_pixels_or_exact_flip=0,group_overlap=0,splits=report)
 save(D/'verified.json',result)
 print('PASS',result)
if __name__=='__main__':main()

