"""Build standalone D_26n with the recorded YOLO26n training recipe and the 26.4 evaluator."""
import base64
import csv
import hashlib
import html
import json
from pathlib import Path
import runpy
import zipfile
import pickletools
import yaml

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
C=D.parent/'muc_26_6_14'
OLD=ROOT/'artifacts/experiments/model_comparison/results/yolo26n_960'
KEY='D_26n'
PATHS={'data':'v14_final/fit.yaml','project':'MyDrive/DATN26/26_6_15/batch8/D_26n',
       'name':KEY,'save_dir':'MyDrive/DATN26/26_6_15/batch8/D_26n/D_26n'}


def sha(buf):
    return hashlib.sha256(buf).hexdigest()


def require(ok,message):
    if not ok:
        raise ValueError(message)


def legacy():
    original=(OLD/'args.yaml').read_bytes()
    require(sha(original)=='2f3751674a38cf57ddd3e0d31e93e5bd9f8d9fa9e1f37945d7093cb20c9921fa','legacy args.yaml')
    weights=OLD/'weights/best.pt'
    digest=sha(weights.read_bytes())
    require(digest==sha((ROOT/'models/best.pt').read_bytes())==
            '76f8787dd4c76690b45a8fa66d88b1d213d0ef03e437cfab3ddf6ee926487a12','legacy checkpoint')
    with zipfile.ZipFile(weights) as archive:
        buf=archive.read(next(n for n in archive.namelist() if n.endswith('/data.pkl')))
        strings={s for _,s,_ in pickletools.genops(buf) if isinstance(s,str)}
        require({'8.4.152','yolo26n.pt','yolo26n_960'}<=strings,'checkpoint metadata')
    args=yaml.safe_load(original)
    require(len(args)==115 and args['model']=='yolo26n.pt' and args['pretrained'] is True,'legacy config')
    return args,sha(original),digest


# Training uses the original nms=None, iou=0.7, conf=None. Only the post-fit evaluator
# uses the shared 26.4 export mode. Never override training parameters there.
ARGUMENTS="""
def arguments(p,r,data,project,batch):
    a=dict(p["train"],data=str(data/"fit.yaml"),project=str(project.resolve()),name=r["id"])
    require(batch==a["batch"]==8 and a["nbs"]==64 and r["id"]=="D_26n","Sai cấu hình D")
    require(a["model"]==r["weights"] and a["imgsz"]==r["size"],"Sai kiến trúc hoặc kích thước")
    get_cfg(overrides=a.copy())
    return a


def verify_effective(actual,requested,resume):
    expected=dict(requested, save_dir=str(Path(requested['project'])/requested['name']))
    if resume:
        require(isinstance(requested['resume'],str) and requested['resume'].endswith('.pt'),"Cần checkpoint")
        expected['model']=requested['resume']
    wrong={k:(expected.get(k),actual.get(k)) for k in set(expected)|set(actual)
           if k not in expected or k not in actual or expected[k]!=actual[k]}
    require(not wrong, f"Sai cấu hình thực tế D_26n {wrong}")


"""


def package():
    # Reuse the checked launcher, rolling snapshots and offline evaluator. Read only.
    require(sha((C/'build.py').read_bytes())=='3d9ad68ea049bf568bce978d0bb1cff9bfa191e9d2113ec6b6f61f90ee13eaf4','26.6.14 builder')
    source=runpy.run_path(str(C/'build.py'))
    files=source['package']()
    once=source['once']
    args,original,weights=legacy()
    p=yaml.safe_load(files['protocol.yaml'])
    p.pop('changed_parameter')
    p.pop('augment')
    p.update(version='26.6.15',baseline='yolo26n_960',train={k:v for k,v in args.items() if k not in PATHS})
    p['runtime']['device']=args['device']
    p['runs'][0].update(id=KEY,recipe='legacy_yolo26n_960')
    p['legacy']=dict(args_sha256=original,best_sha256=weights,rebound=list(PATHS))
    files['protocol.yaml']=yaml.safe_dump(p,sort_keys=False).encode()
    meta=json.loads(files['inputs.json'])
    meta.pop('baseline_args')
    meta.pop('baseline_request_sha256')
    meta.update(protocol_sha256=sha(files['protocol.yaml']),legacy_yaml_sha256=original,
                legacy_args=args,legacy_best_sha256=weights)
    files['inputs.json']=json.dumps(meta,sort_keys=True).encode()
    r=files['runner26.py'].decode().replace('C_26n',KEY).replace('26.6.14','26.6.15').replace('Sai mô hình C','Sai mô hình D')
    r=r[:r.index('    expected=dict(meta["baseline_args"]')]+'''    expected=dict(meta["legacy_args"],name="D_26n",data=actual["data"],project=actual["project"])
    expected.pop("save_dir")
    require(actual==expected and meta["legacy_yaml_sha256"]==p["legacy"]["args_sha256"],"Lệch cấu hình cũ")
'''+r[r.index('    return meta,p,runs'):]
    r=r[:r.index('def arguments(')]+ARGUMENTS+r[r.index('def session_for('):]
    files['runner26.py']=r.encode()
    c=files['resume26.py'].decode()
    c=once(c,'t.args.nms is spec["nms"]','t.args.nms is args["nms"]')
    c=once(c,'        t.optimizer.register_step_post_hook(step)','''        effective=r.yaml.safe_load((t.save_dir/"args.yaml").read_bytes())
        r.verify_effective(effective,args,resume)
        r.verify_effective(vars(t.args),args,resume)
        filename=f"effective_resume_{previous}.json" if resume else "effective_start.json"
        write(folder/filename,effective)
        print("Đã kiểm tra cấu hình D_26n",len(effective),"trường",flush=True)
        t.optimizer.register_step_post_hook(step)''')
    files['resume26.py']=c.encode()
    return files


def build():
    files=package()
    src=(C/'C_26n.txt').read_bytes()
    require(sha(src)=='7a9b5bd8da206aeec8b015d2753904813cbce0dc981156ac64d51de9e072a78d','launcher')
    s=src.decode()
    payload=['# BEGIN PACKAGE','import base64']
    for name,buf in files.items():
        if name.endswith('.py'):
            compile(buf,name,'exec')
        payload.append(f'(WORK/{name!r}).write_bytes(base64.b64decode("{base64.b64encode(buf).decode()}"))')
        payload.append(f'if hashlib.sha256((WORK/{name!r}).read_bytes()).hexdigest()!="{sha(buf)}": raise RuntimeError("{name}")')
    shell=s[:s.index('# BEGIN PACKAGE')]+'@@PACKAGE@@'+s[s.index('# END PACKAGE'):]
    shell=(shell.replace('26_6_14','26_6_15').replace('26.6.14','26.6.15').replace('datn2614','datn2615')
           .replace('C_26n',KEY).replace('lượt C','lượt D').replace('· YOLO26n ·','· D_26n theo v13_clean ·'))
    shell=shell.replace('    rows = []','''    reference=dict(request["args"],save_dir=str(folder/key))
    fitted=read_json(folder/"effective_start.json")
    check(set(reference)==set(fitted) and all(fitted[k]==v for k,v in reference.items()),"Sai tham số huấn luyện lưu trên Drive")
    rows = []''')
    # CPU integration uses a separate tiny training fixture and verifies its own effective settings.
    s=shell.replace('@@PACKAGE@@','\n'.join(payload)+'\n')
    compile(s,KEY,'exec')
    doc=dict(nbformat=4,nbformat_minor=5,metadata=dict(accelerator='GPU',colab=dict(name='D_26n.ipynb',provenance=[],gpuType='T4'),
        kernelspec=dict(display_name='Python 3',language='python',name='python3')),
        cells=[dict(cell_type='code',id=KEY,metadata=dict(id=KEY),execution_count=None,outputs=[],source=s.splitlines(True))])
    (D/'D_26n.txt').write_bytes(s.encode())
    (D/'D_26n.ipynb').write_bytes(json.dumps(doc,ensure_ascii=False,indent=1).encode())
    (D/'protocol_D.yaml').write_bytes(files['protocol.yaml'])
    page=(C/'copy.html.in').read_text('utf8').replace('26.6.14','26.6.15').replace('C_26n',KEY)
    page=page.replace('YOLO26n trên v14_final · nbs 64','D_26n · Cấu hình v13_clean trên v14_final')
    (D/'copy.html').write_text(page.replace('@@CELL@@',html.escape(s)),encoding='utf8')
    ref=json.loads(files['inputs.json'])['legacy_args']
    with (D/'parameters.csv').open('w',newline='',encoding='utf-8-sig') as stream:
        out=csv.writer(stream)
        out.writerow(['parameter','v13_clean','D_26n','status'])
        for k,v in ref.items():
            out.writerow([k,json.dumps(v),json.dumps(PATHS.get(k,v)), 'path_or_id' if k in PATHS else 'same'])
    print('D_26n',len(s),'characters',sha(s.encode()))


if __name__=='__main__':
    build()
