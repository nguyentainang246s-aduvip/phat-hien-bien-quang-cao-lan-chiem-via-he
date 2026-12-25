"""Derive one isolated C run from the original, archived B_26n job."""
import base64
import hashlib
import html
import json
from pathlib import Path
import yaml

D=Path(__file__).resolve().parent
B=D.parents[2]/'artifacts/runs/check_B_20261222_162428/inbox/26_4/batch8/B_26n'
CELL=D.parent/'muc_26_4/cells/YOLO26n.txt'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(src, old, new):
    if src.count(old)!=1:
        raise ValueError(f'Expected one match for {old!r}')
    return src.replace(old,new)


def package():
    # Only use the exact files archived alongside the completed B_26n run.
    files={name:(B/name).read_bytes() for name in
           ['request.json','protocol.yaml','inputs.json','runner26.py','resume26.py','scoring26.py']}
    expected={
        'runner26.py':'5a3ee50f0003e2c202f42d1cb104c16918243ba48414f68ff29a39e49bfbec98',
        'resume26.py':'f3ebbf9a23a20afa1befc3265329d4a49cef2c6d2e5f3c8b60724b80bf945bc7',
        'scoring26.py':'4fe5a2cf2fc4fa5e487f41dc5f10c25372ea76adb48af34a056d37dec8a4fe16',
        'protocol.yaml':'d074797a34328abacdff744556d35b04ed32166059460f6973d029f766c92490',
        'inputs.json':'a926dc9fd1ee6bfd92e0ba1dcb102718045d408d004ab6931197382ac4427719',
        'request.json':'3013678bc104d9d62d1ecfb8ca42d8a08d18e2d54d2a87c7559e72611d4b2829'}
    for name,digest in expected.items():
        if sha(files[name])!=digest:
            raise ValueError(name)
    req=json.loads(files.pop('request.json'))
    p=yaml.safe_load(files['protocol.yaml'])
    p={k:p[k] for k in ('dataset','runtime','train','augment','runs','metrics','export')}
    p.update(version='26.6.14', baseline='B_26n', changed_parameter='nbs')
    p['runs']=[dict(next(r for r in p['runs'] if r['id']=='B_26n'),id='C_26n')]
    p['train']['nbs']=64
    p['runtime'].update(fallback_batch=None,on_oom='stop',resume_final=True)
    files['protocol.yaml']=yaml.safe_dump(p,sort_keys=False).encode()
    inputs=json.loads(files['inputs.json'])
    inputs.update(protocol_sha256=sha(files['protocol.yaml']),initial_sha256=req['sha256'],
                  baseline_request_sha256=expected['request.json'],baseline_args=req['args'])
    files['inputs.json']=json.dumps(inputs,sort_keys=True).encode()
    r=files['runner26.py'].decode()
    r=once(r,'Group B only.','Isolated C_26n.').replace('26.3','26.6.14')
    r=once(r,' if r["id"].startswith("B_")','')
    r=once(r,'["B_v8n","B_11n","B_12n","B_26n"], "Sai nhóm B"','["C_26n"], "Sai mô hình C"')
    r=once(r,'nbs=batch','nbs=p["train"]["nbs"]')
    r=once(r,'    get_cfg(overrides=args)','''    require(batch==8 and args["nbs"]==64 and r["id"]=="C_26n", "Cần C_26n, batch 8, nbs 64")
    get_cfg(overrides=args)''')
    r=once(r,'    return meta,p,runs','''    actual=arguments(p,runs["C_26n"],HERE,HERE,8)
    expected=dict(meta["baseline_args"], nbs=64, name="C_26n", data=actual["data"], project=actual["project"])
    require(actual==expected, "Phát hiện thay đổi ngoài nbs")
    return meta,p,runs''')
    r=once(r,'và 4 cấu hình','• C_26n • nbs 64')
    r=once(r,'("runner26.py","scoring26.py","inputs.json","protocol.yaml")',
           '("runner26.py","scoring26.py","inputs.json","protocol.yaml","resume26.py")')
    # Only the recovery worker may launch training. No group report or fallback batch.
    r=r[:r.index('def fit(')]+'''def fit(*args):
    raise RuntimeError("Dùng resume26.py để bật lưu từng epoch")


'''+r[r.index('def measure('):]
    r=r[:r.index('def batch_for(')]+'''def batch_for(root):
    return 8


'''+r[r.index('def main('):]
    r=once(r,'    if action in ("report","bootstrap"):\n        return report(group,runs,p,action=="bootstrap")',
           '    require(key=="C_26n",key)')
    r=r.replace('Hết bộ nhớ. Dừng cả nhóm. Không ghép các batch.', 'Hết VRAM. Dừng C_26n, giữ nguyên batch 8.')
    files['runner26.py']=r.encode()
    c=files['resume26.py'].decode()
    c=once(c,'t.args.nbs==batch','t.args.nbs==64 and t.accumulate==8')
    c=once(c,'    shutil.copyfile(__file__,folder/"resume26.py")',
           '    require(sha(initial)==read(r.HERE/"inputs.json")["initial_sha256"],"Sai trọng số COCO so với B_26n")')
    c=once(c,'    require(req["weights"]==spec["weights"]',
           '    require(req["sha256"]==read(r.HERE/"inputs.json")["initial_sha256"],"Sai nguồn COCO")\n    require(req["weights"]==spec["weights"]')
    c=once(c,'        snapshot(folder,t.last,t.best,history,t.stop)','''        snapshot(folder,t.last,t.best,history,t.stop)
        print(f"Epoch {t.epoch+1}/{t.epochs} • mAP50-95 {float(t.fitness):.5f} • nbs {t.args.nbs} • tích lũy {t.accumulate} • cập nhật {steps[0]}",flush=True)''')
    c=once(c,'    if action!="resume":','''    if action in ("train","retry","resume"):
        require(torch.cuda.is_available() and "T4" in torch.cuda.get_device_name(0),"Chọn GPU T4")
    if action!="resume":''')
    files['resume26.py']=c.encode()
    for name,data in files.items():
        if name.endswith('.py'):
            compile(data,name,'exec')
    return files


def build():
    files=package()
    old=CELL.read_text('utf8')
    head=old[old.index('import base64,'):old.index('(WORK/"protocol.yaml")')]
    head=once(head,'ROOT = Path("/content/drive/MyDrive") / DRIVE_FOLDER / "26_4"',
              'ROOT = output_root(Path("/content/drive/MyDrive"))')
    head=head.replace('datn26_env','datn2614_env').replace('datn26_', 'datn2614_')
    head=once(head,'subprocess.run([str(PY),"-m","pip","install"', 'print("Đang cài môi trường 26.6.14",flush=True)\nsubprocess.run([str(PY),"-m","pip","install"')
    job=old[old.index('def job('):old.index('KEYS =')]
    job=once(job,'    cwd =','    print("Đang chạy",action,key,flush=True)\n    cwd =')
    summary=old[old.index('import csv\n\n\ndef digest'):old.index('def run_one(')]
    summary=once(summary,'("inputs.json","runner26.py","scoring26.py","protocol.yaml")',
                 '("inputs.json","runner26.py","scoring26.py","protocol.yaml","resume26.py")')
    summary=summary.replace('26.4','26.6.14')
    summary=once(summary,'    rows = []','''    request=read_json(folder/"request.json")
    check(request["args"]["nbs"]==64 and request["args"]["batch"]==8 and
          request["sha256"]==read_json(WORK/"inputs.json")["initial_sha256"],"Sai cấu hình lượt C")
    rows = []''')
    summary=once(summary,'''    from IPython.display import display
    import pandas as pd
    display(pd.DataFrame(rows))''','''    for line in rows:
        print(line["size"],line["backend"],"mAP50-95",line["ap"],"F1",line["f1"],"Recall nhỏ",line["small_recall"])''')
    payload='import base64\n'
    for name,buf in files.items():
        payload+=f'(WORK/{name!r}).write_bytes(base64.b64decode("{base64.b64encode(buf).decode()}"))\n'
        payload+=f'if hashlib.sha256((WORK/{name!r}).read_bytes()).hexdigest()!="{sha(buf)}": raise RuntimeError("{name}")\n'
    s=(D/'launch.py.in').read_text('utf8')
    for marker,value in [('SETUP',head),('FILES',payload),('JOB',job),('SUMMARY',summary)]:
        s=once(s,'# INSERT '+marker,value)
    compile(s,'C_26n','exec')
    doc=dict(nbformat=4,nbformat_minor=5,metadata=dict(accelerator='GPU',colab=dict(name='C_26n.ipynb',provenance=[],gpuType='T4'),
             kernelspec=dict(display_name='Python 3',language='python',name='python3')),
             cells=[dict(cell_type='code',id='C_26n',metadata=dict(id='C_26n'),execution_count=None,outputs=[],source=s.splitlines(True))])
    (D/'C_26n.txt').write_bytes(s.encode())
    (D/'C_26n.ipynb').write_bytes(json.dumps(doc,ensure_ascii=False,indent=1).encode())
    (D/'protocol_C.yaml').write_bytes(files['protocol.yaml'])
    (D/'copy.html').write_text((D/'copy.html.in').read_text('utf8').replace('@@CELL@@',html.escape(s)),encoding='utf8')
    print('C_26n',len(s),'characters',sha(s.encode()))


if __name__=='__main__':
    build()
