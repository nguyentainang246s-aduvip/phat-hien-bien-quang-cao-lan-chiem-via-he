"""Read only selected ZIP members in memory. Never import code or deserialize PT from a submission."""
import base64
import copy
import csv
import hashlib
import io
import json
import math
import re
import statistics
import zipfile
from pathlib import Path, PurePosixPath

import yaml

D=Path(__file__).resolve().parent.parent/'muc_26_6_15'
KEY='D_26n'


def require(ok,message):
    if not ok:
        raise ValueError(str(message))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def package():
    cell=(D/'D_26n.txt').read_bytes()
    require(digest(cell)=='99b7f2b438591cc4625469e793d844d48763bf06c70a462aac83fd27d728dccf','Sai gói 26.6.15')
    files={n:base64.b64decode(b,validate=True) for n,b in
           re.findall(rb"""WORK/'([^']+)'\).write_bytes\(base64.b64decode\("([^"]+)""",cell)}
    files={n.decode():v for n,v in files.items()}
    require(len(files)==5 and files['protocol.yaml']==(D/'protocol_D.yaml').read_bytes(),'Sai giao thức D')
    return files


class Members:
    def __init__(self,z):
        self.z=z
        names=set()
        roots=[]
        require(len(z.infolist())<=5000,'Quá nhiều tệp')
        for f in z.infolist():
            path=f.filename.rstrip('/')
            require(not any(x in path for x in ('\\',':')) and
                    not any(x in ('','.','..') for x in path.split('/')) and
                    not f.flag_bits&1 and f.file_size<=512*1024**2,'Tên hoặc cỡ tệp ZIP không hợp lệ')
            require(path.casefold() not in names,'Trùng tên trong ZIP')
            names.add(path.casefold())
            if not f.is_dir() and PurePosixPath(path).name=='run.json':
                roots.append(path[:-len('run.json')])
        require(len(roots)==1,'Cần đúng một thư mục lượt chạy có run.json')
        self.root=roots[0]
        self.paths={n[len(self.root):] for n in z.namelist() if n.startswith(self.root)}

    def raw(self,name,limit=16):
        require(name in self.paths,'Thiếu '+name)
        f=self.z.getinfo(self.root+name)
        require(0<f.file_size<=limit*1024**2,'Sai dung lượng '+name)
        return self.z.read(f)

    def obj(self,name):
        return json.loads(self.raw(name))


def compare_args(actual,expected):
    bad=sorted(k for k in set(actual)|set(expected) if k not in actual or k not in expected
               or type(actual[k])!=type(expected[k]) or actual[k]!=expected[k])
    require(not bad and len(actual)==115,('Sai tham số',bad))


def csv_rows(raw):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    rows=list(reader)
    require(rows and len(reader.fieldnames)==len(set(reader.fieldnames)),'CSV trống hoặc trùng cột')
    return rows


def training(z,p,info):
    req=z.obj('request.json')
    a=req['args']
    require(req['sha256']==info['initial_sha256'] and req['weights']=='yolo26n.pt','Sai nguồn trọng số')
    require(a['project'].endswith('/26_6_15/batch8/D_26n') and a['data'].endswith('/dataset/fit.yaml'),
            'Đường dẫn huấn luyện')
    want=dict(p['train'],name=KEY,data=a['data'],project=a['project'],save_dir=a['project']+'/'+KEY)
    compare_args(want,dict(info['legacy_args'],**{k:want[k] for k in p['legacy']['rebound']}))
    require('save_dir' not in a,'request.save_dir')
    compare_args(dict(a,save_dir=want['save_dir']),want)
    compare_args(z.obj('effective_start.json'),want)
    history=z.obj('epochs.json')
    stamp=z.obj('trained.json')
    csvbuf=z.raw(KEY+'/results.csv')
    for file,key in [('best','best_sha256'),('last','last_sha256')]:
        require(digest(z.raw(KEY+'/weights/'+file+'.pt',256))==stamp[key],file+'.pt')
    require(digest(csvbuf)==stamp['results_sha256'],'results.csv')
    table=csv_rows(csvbuf)
    n=len(history)
    require(n==stamp['epochs']==len(table) and 0<n<=want['epochs'],'Số epoch')
    events=z.obj('resume_log.json') if 'resume_log.json' in z.paths else []
    snapshots={}
    for event in events:
        j=event['last_epoch']
        require(1<=j<=n and event['next_epoch'] in (None,j+1) and
                re.fullmatch('[a-f0-9]{64}',event['checkpoint_sha256']) and
                (event['next_epoch'] is not None or j==n),'Lỗi resume')
        if event['next_epoch'] is not None:
            name=f'effective_resume_{j}.json'
            current=z.obj(name)
            cp=current['resume']
            require(isinstance(cp,str) and cp.endswith('.pt'),'Đường dẫn resume')
            require(current['data'].endswith('/dataset/fit.yaml'),'Đường dẫn sau resume')
            compare_args(current,dict(want,model=cp,resume=cp,data=current['data']))
            snapshots[name]=current
    require(set(snapshots)=={f for f in z.paths if re.fullmatch(r'effective_resume_\d+\.json',f)},
            'Thiếu nhật ký resume')
    actual=yaml.safe_load(z.raw(KEY+'/args.yaml'))
    compare_args(actual,list(snapshots.values())[-1] if snapshots else want)
    steps=ema=elapsed=0
    points=[]
    for i,(row,h) in enumerate(zip(table,history),1):
        require(None not in row and all(v is not None and math.isfinite(float(v)) for v in row.values()),'NaN hoặc CSV bị khuyết')
        require(i==int(row['epoch'])==h['epoch'] and steps<h['steps']<=h['ema_updates'] and
                ema<h['ema_updates'] and elapsed<h['elapsed_s'] and math.isfinite(h['elapsed_s']),'Gián đoạn epoch hoặc cập nhật')
        steps,ema,elapsed=h['steps'],h['ema_updates'],h['elapsed_s']
        ap=h['ap_native']
        require(0<=ap<=1 and abs(float(row['metrics/mAP50-95(B)'])-ap)<=.00001,'mAP native lệch CSV')
        points.append(dict(epoch=i,ap=ap,train=float(row['train/box_loss']),val=float(row['val/box_loss'])))
    best=max(history,key=lambda h:(h['ap_native'],h['epoch']))
    require(stamp['steps']==steps and stamp['best']==best and stamp['elapsed_gpu_session_s']==elapsed,'Sai epoch tốt nhất')
    require(n==want['epochs'] or n-best['epoch']>=want['patience'],'Thiếu epoch, chưa đủ patience')
    alerts=[]
    if n>=10:
        first,last=points[:5],points[-5:]
        mean=lambda block,key:statistics.mean(r[key] for r in block)
        if mean(last,'train')<mean(first,'train') and mean(last,'val')>mean(first,'val') and best['ap_native']-mean(last,'ap')>.02:
            alerts.append('Loss train giảm, loss valid tăng và AP cuối thấp hơn đỉnh trên 0,02. Kiểm tra quá khớp.')
        if mean(last,'ap')-mean(first,'ap')<.01 and mean(last,'train')>=.95*mean(first,'train'):
            alerts.append('AP tăng dưới 0,01 và box loss train giảm dưới 5%. Kiểm tra học chưa đủ hoặc chững sớm.')
        if n==want['epochs'] and mean(last,'ap')-mean(points[-10:-5],'ap')>.01:
            alerts.append('AP còn tăng trên 0,01 ở 5 epoch cuối. Kiểm tra hội tụ.')
    else:
        alerts.append('Quá ít epoch để đánh giá xu hướng.')
    return dict(fields=len(actual),epochs=n,best=best['epoch'],best_ap=best['ap_native'],steps=steps,
                ema_updates=ema,resumes=[r['last_epoch'] for r in events],warnings=alerts,points=points)


def inspect_zip(path,gt,sc,dest):
    path=Path(path)
    with path.open('rb') as f:
        signature=hashlib.file_digest(f,'sha256').hexdigest()
    files=package()
    p=yaml.safe_load(files['protocol.yaml'])
    info=json.loads(files['inputs.json'])
    with zipfile.ZipFile(path) as archive:
        z=Members(archive)
        run=z.obj('run.json')
        require((run['run'],run['split'],run['batch'],run['dataset'])==
                (KEY,'valid',8,p['dataset']['sha256']),'Sai lượt D, batch hoặc dữ liệu')
        require('T4' in str(run['environment']['gpu']),'Thiếu GPU T4')
        require(run['files']=={n:digest(raw) for n,raw in files.items()} and
                all(z.raw(n)==raw for n,raw in files.items()),'Sai mã nguồn Colab')
        train=training(z,p,info)
        link=z.obj('complete.json')
        folder=link['directory']
        require(re.fullmatch('eval_[0-9a-f]{10}',folder),'Sai liên kết eval')
        prefix=folder+'/'
        buf=z.raw(prefix+'metrics.json')
        require(digest(buf)==link['sha256'],'Sai metrics.json')
        doc=json.loads(buf)
        require(doc['run']==KEY and doc['split']=='valid' and set(doc['valid'])=={'640','960'} and
                doc['provider']==['CPUExecutionProvider'] and doc['opsets'].get('')==18 and
                doc['best_sha256']==z.obj('trained.json')['best_sha256'],'Sai mô hình hoặc giao thức xuất')
        allowed={'valid_gt.json','best.onnx'}|{f'valid_{s}_{b}.json' for s in (640,960) for b in ('pt','onnx')}
        require(set(doc['hashes'])==allowed,'Thiếu tệp đánh giá hoặc tệp ngoài giao thức')
        for name,h in doc['hashes'].items():
            require(digest(z.raw(prefix+name,128))==h,'Sai SHA-256 '+name)
        require(z.obj(prefix+'valid_gt.json')==gt,'Ground Truth khác bộ 137 ảnh')
        ids={im['id'] for im in gt['images']}
        summary=csv_rows(z.raw('valid_D_26n.csv'))
        require(len(summary)==4,'Thiếu 4 dòng chấm')
        for s,pair in doc['valid'].items():
            for backend in ('pt','onnx'):
                pred=z.obj(prefix+f'valid_{s}_{backend}.json')
                require(all(r['image_id'] in ids and r['category_id']==1 and 0<=r['score']<=1 and
                            len(r['bbox'])==4 and all(math.isfinite(x) for x in r['bbox']) and min(r['bbox'][2:])>0
                            for r in pred),'Dự đoán không hợp lệ')
                calculated=sc.metrics(copy.deepcopy(gt),pred,p['metrics'])
                require(set(calculated)==set(pair[backend]) and all(abs(v-pair[backend][k])<1e-8
                        for k,v in calculated.items()),'Không tái tạo được chỉ số '+s+backend)
                found=[r for r in summary if r['size']==s and r['backend']==backend and r['run']==KEY]
                require(len(found)==1 and all(found[0][k]==str(v) for k,v in {**pair[backend],**pair['conversion']}.items()),
                        'Bảng tổng hợp sai')
            require(sc.compare(pair,p['export'])==pair['conversion'],'Sai đối chiếu PT và ONNX')
        passed=all(t['conversion']['passed'] for t in doc['valid'].values())
        buf=z.raw(prefix+'best.onnx',128)
        h=digest(buf)
        model=dest/'models'/h/'best.onnx'
        if passed:
            import onnxruntime as ort
            opt=ort.SessionOptions()
            opt.intra_op_num_threads=1
            session=ort.InferenceSession(buf,opt,providers=['CPUExecutionProvider'])
            require(len(session.get_inputs())==len(session.get_outputs())==1 and
                    session.get_inputs()[0].type=='tensor(float)','Đầu vào ONNX')
            for size in (640,960):
                x=sc.np.zeros((1,3,size,size),dtype=sc.np.float32)
                y=session.run(None,{session.get_inputs()[0].name:x})[0]
                require(y.shape==(1,300,6) and sc.np.isfinite(y).all(),'Đầu ra ONNX')
            model.parent.mkdir(parents=True,exist_ok=True)
            if not model.exists():
                with model.open('xb') as f:
                    f.write(buf)
            require(digest(model.read_bytes())==h,'Sai tệp ONNX cục bộ')
        return dict(zip_sha256=signature,training=train,valid=doc['valid'],onnx_sha256=h,
                    status='PASS' if passed else 'HOLD'),dict(path=str(model),sha=h)
