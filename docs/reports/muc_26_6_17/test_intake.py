"""Regression checks on temporary ZIPs. D schema only, B predictions, B ONNX and inert PT bytes."""
import copy
import csv
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml
from compare17 import freeze, sc
from intake import inspect_zip, digest, package, KEY


def js(x):
    return json.dumps(x).encode()


def fixture(bdir):
    files=package()
    p=yaml.safe_load(files['protocol.yaml'])
    init=json.loads(files['inputs.json'])['initial_sha256']
    files['run.json']=js(dict(files={k:digest(v) for k,v in files.items()},batch=8,run=KEY,split='valid',
                              environment=dict(gpu='TEST T4'),dataset=p['dataset']['sha256']))
    args=dict(p['train'],data='/content/example/dataset/fit.yaml',
              project='/content/drive/MyDrive/DATN26/26_6_15/batch8/D_26n',name=KEY)
    files['request.json']=js(dict(args=args,sha256=init,weights=args['model']))
    start=dict(args,save_dir=args['project']+'/'+KEY)
    files['effective_start.json']=js(start)
    files[KEY+'/args.yaml']=yaml.safe_dump(start).encode()
    hist=[dict(epoch=i,steps=i*16,ema_updates=i*16,ap_native=.5 if i==1 else .4,elapsed_s=i*40)
          for i in range(1,27)]
    files['epochs.json']=js(hist)
    table=('epoch,train/box_loss,val/box_loss,metrics/mAP50-95(B)\n'+
           ''.join(f"{r['epoch']},{1/r['epoch']},{r['epoch']},{r['ap_native']}\n" for r in hist)).encode()
    files[KEY+'/results.csv']=table
    files[KEY+'/weights/best.pt']=b'dummy best'
    files[KEY+'/weights/last.pt']=b'dummy last'
    files['trained.json']=js(dict(epochs=len(hist),best=hist[0],steps=hist[-1]['steps'],
               elapsed_gpu_session_s=hist[-1]['elapsed_s'],best_sha256=digest(b'dummy best'),
               last_sha256=digest(b'dummy last'),results_sha256=digest(table)))
    folder='eval_123456789a'
    metrics=json.loads((bdir/'metrics.json').read_bytes())
    metrics.update(run=KEY,best_sha256=digest(b'dummy best'))
    for name in metrics['hashes']:
        buf=(bdir/name).read_bytes()
        files[folder+'/'+name]=buf
        metrics['hashes'][name]=digest(buf)
    files[folder+'/metrics.json']=js(metrics)
    files['complete.json']=js(dict(directory=folder,sha256=digest(js(metrics))))
    rows=[dict(run=KEY,size=size,backend=b,**pair[b],**pair['conversion'])
          for size,pair in metrics['valid'].items() for b in ('pt','onnx')]
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    files['valid_D_26n.csv']=buf.getvalue().encode('utf-8-sig')
    return files


class IntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        meta,cls.gt,*_=freeze()
        cls.data=fixture(Path(meta['models']['B_26n']['path']).parent)

    def setUp(self):
        self.f=copy.copy(self.data)

    def parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'fixture.zip'
            with zipfile.ZipFile(path,'w') as z:
                for k,v in self.f.items():
                    z.writestr('drive/D_26n/'+k,v)
            return inspect_zip(path,self.gt,sc,Path(tmp))[0]

    def test_schema_and_warning(self):
        data=self.parse()
        self.assertEqual(data['status'],'PASS')
        self.assertEqual(data['training']['fields'],115)
        self.assertTrue(data['training']['warnings'])

    def test_resume_changed_workdir(self):
        self.f['resume_log.json']=js([dict(last_epoch=10,next_epoch=11,checkpoint_sha256='a'*64)])
        resume=dict(json.loads(self.f['effective_start.json']),data='/content/new/dataset/fit.yaml',
                    resume='slot0.pt',model='slot0.pt')
        self.f['effective_resume_10.json']=js(resume)
        self.f[KEY+'/args.yaml']=yaml.safe_dump(resume).encode()
        self.assertEqual(self.parse()['training']['resumes'],[10])

    def test_wrong_batch(self):
        self.f['effective_start.json']=js(dict(json.loads(self.f['effective_start.json']),nbs=8))
        with self.assertRaisesRegex(ValueError,'nbs'):self.parse()

    def test_bad_weight(self):
        self.f[KEY+'/weights/best.pt']=b'changed'
        with self.assertRaisesRegex(ValueError,'best.pt'):self.parse()

    def test_missing_file(self):
        del self.f['complete.json']
        with self.assertRaisesRegex(ValueError,'complete.json'):self.parse()

    def test_broken_epoch(self):
        h=json.loads(self.f['epochs.json'])
        h[3]['epoch']=9
        self.f['epochs.json']=js(h)
        with self.assertRaisesRegex(ValueError,'epoch'):self.parse()

    def test_bad_path(self):
        self.f['../oops']=b'xx'
        with self.assertRaisesRegex(ValueError,'ZIP'):self.parse()

    def test_fake_score(self):
        k='eval_123456789a/metrics.json'
        r=json.loads(self.f[k])
        r['valid']['640']['pt']['ap']=1
        self.f[k]=js(r)
        self.f['complete.json']=js(dict(directory='eval_123456789a',sha256=digest(self.f[k])))
        with self.assertRaisesRegex(ValueError,'tái tạo'):self.parse()

    def test_no_coCO_mutation(self):
        before=copy.deepcopy(self.gt)
        self.parse()
        self.assertEqual(self.gt,before)

    def test_bad_csv(self):
        self.f['valid_D_26n.csv']=self.f['valid_D_26n.csv'].replace(b'640',b'321')
        with self.assertRaisesRegex(ValueError,'tổng hợp'):self.parse()

    def test_bad_gt(self):
        self.gt_copy=copy.deepcopy(self.gt)
        old=self.gt
        try:
            self.gt=self.gt_copy
            self.gt['images'].pop()
            with self.assertRaisesRegex(ValueError,'Ground Truth'):self.parse()
        finally:
            self.gt=old


if __name__=='__main__':
    unittest.main(verbosity=2)
