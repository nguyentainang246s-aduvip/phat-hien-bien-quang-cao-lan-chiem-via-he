"""YOLO11n 640 ONNX, ảnh test. Không hiệu chỉnh dựa trên kết quả."""
from pathlib import Path
import sys
data,outpath=[Path(v).resolve() for v in sys.argv[1:3]]
from video import E,C,read,sha,verify,save
import sys,csv,zipfile,collections,json
from pathlib import Path
import numpy as np
import cv2,torch,onnxruntime as ort
sys.path.insert(0,str(E/'nguon'))
from scoring26 import letterbox,decode,metrics,iou

def main(root,out):
    verify()
    p=read(E/'nguon/protocol.json');m=p['metrics']
    manifest=list(csv.DictReader((E/'nguon/manifest.csv').open(encoding='utf-8-sig')))
    groups={s:{r['group'] for r in manifest if r['subset']==s} for s in ('train','valid','test')}
    assert not (groups['train'] & groups['test'] or groups['train'] & groups['valid'] or groups['test'] & groups['valid'])
    folder=root/'test'
    truth=read(folder/'instances.json')
    files={r['file']:r for r in manifest if r['subset']=='test'}
    assert len(files)==len(truth['images'])==198 and len(truth['annotations'])==597
    db={i['id']:i for i in truth['images']}
    def group(k,b):
        s=min(b[2:])*640/max(db[k]['width'],db[k]['height'])
        return 0 if s<16 else 1 if s<32 else 2
    labels=collections.defaultdict(list)
    for a in truth['annotations']:
        a['small']=group(a['image_id'],a['bbox'])==0
        labels[a['image_id']].append(a)
    for k,im in db.items():
        name=im['file_name'];f=files[name]
        path=folder/'images'/name;txt=folder/'labels'/(path.stem+'.txt')
        assert sha(path)==f['image_sha256'] and sha(txt)==f['label_sha256']
        assert f['kind']=='A' and len(labels[k])==int(f['boxes'])
        bb=[]
        for line in txt.read_text().splitlines():
            cl,x,y,w,h=map(float,line.split())
            assert cl==0
            bb.append([(x-w/2)*im['width'],(y-h/2)*im['height'],w*im['width'],h*im['height']])
        assert np.allclose(bb,[a['bbox'] for a in labels[k]],atol=.00001)
    out.mkdir(parents=True)
    torch.set_num_threads(1);cv2.setNumThreads(1)
    opt=ort.SessionOptions();opt.intra_op_num_threads=2
    session=ort.InferenceSession(str(C/'models/best.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
    det=[];byid={};lum={};log=[]
    for k,im in db.items():
        image=cv2.imread(str(folder/'images'/im['file_name']))
        assert image.shape[:2]==(im['height'],im['width'])
        x,meta=letterbox(image,640,m['letterbox_pad'])
        output=session.run(None,{session.get_inputs()[0].name:x})[0]
        byid[k]=decode(output,False,meta,im,m)
        det.extend(byid[k])
        avg=float(cv2.cvtColor(image,cv2.COLOR_BGR2GRAY).mean())
        lum[k]=0 if avg<85 else 1 if avg<170 else 2
        log.append(dict(file=im['file_name'],id=k,mean=avg,luma=lum[k],boxes=len(labels[k])))
    with zipfile.ZipFile(out/'detector.zip','x',zipfile.ZIP_DEFLATED) as z:
        z.writestr('pred.json',json.dumps(det));z.writestr('test_gt.json',json.dumps(truth))
    save(out/'luma.csv',log)
    def row(name,grp,ids):
        gt=dict(truth,images=[db[i] for i in ids],annotations=[a for i in ids for a in labels[i]])
        if not gt['annotations']:return dict(split=name,group=grp,images=len(ids),tp=0,fp=sum(d['score']>=.25 for i in ids for d in byid[i]),fn=0,precision=None,recall=None,f1=None,ap50=None,ap=None)
        r=metrics(gt,[a for i in ids for a in byid[i]],m)
        return dict(split=name,group=grp,images=len(ids),**{k:r[k] for k in ('tp','fp','fn','precision','recall','f1','ap50','ap')})
    res=[row('test','all',list(db))]
    # One object match per prediction. For FP use predicted size, for TP use GT size.
    seen=collections.Counter();events=collections.defaultdict(list)
    for k in db:
        rem=labels[k][:]
        seen.update(group(k,a['bbox']) for a in rem)
        for d in sorted(byid[k],key=lambda x:-x['score']):
            overlaps=[iou(d['bbox'],t['bbox']) for t in rem]
            hit=bool(overlaps and max(overlaps)>=.5)
            bb=rem.pop(overlaps.index(max(overlaps)))['bbox'] if hit else d['bbox']
            events[group(k,bb)].append((d['score'],int(hit)))
    for g in range(3):
        seq=sorted(events[g],key=lambda x:-x[0])
        tp=sum(y for s,y in seq if s>=.25);fp=sum(1-y for s,y in seq if s>=.25);fn=seen[g]-tp
        hits=np.cumsum([y for s,y in seq]);pr=hits/np.arange(1,len(hits)+1)
        ap50=np.mean([max(pr[hits>=a*seen[g]],default=0.) for a in np.linspace(0,1,101)])
        res.append(dict(split='size',group=g,images='',tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp),recall=tp/seen[g],f1=2*tp/(2*tp+fp+fn),ap50=ap50,ap=None))
    for g in range(3):res.append(row('luma',g,[k for k in db if lum[k]==g]))
    save(out/'anh.csv',res)
    for k in ('size','luma'):
        for field in ['tp','fp','fn']:assert sum(r[field] for r in res if r['split']==k)==res[0][field]
    print(res[0])
if __name__=='__main__': main(data,outpath)
