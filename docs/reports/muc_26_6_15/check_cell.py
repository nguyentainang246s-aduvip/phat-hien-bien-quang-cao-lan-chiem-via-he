"""Run with .venv-demo and verify_26_4_local on PYTHONPATH. CPU fixtures only."""
import contextlib
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import nbformat

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
KEY='D_26n'
B=ROOT/'artifacts/runs/check_B_20261222_162428/inbox/26_4/batch8/B_26n'


class Interrupt(Exception):
    pass


class Contrast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.work=Path(cls.tmp.name)
        cls.code=(D/'D_26n.txt').read_text('utf8')
        compile(cls.code,'cell','exec')
        ns=dict(WORK=cls.work,hashlib=hashlib)
        exec(cls.code[cls.code.index('# BEGIN PACKAGE'):cls.code.index('# END PACKAGE')],ns)
        sys.path.insert(0,str(cls.work))
        cls.addClassCleanup(sys.path.remove,str(cls.work))
        os.environ.update(YOLO_OFFLINE='true',YOLO_CONFIG_DIR=str(cls.work/'settings'))
        import runner26, resume26
        cls.r,cls.recovery=runner26,resume26
        cls.r.torch.set_num_threads(2)

    def test_notebook_and_routing(self):
        doc=nbformat.read(D/'D_26n.ipynb',as_version=4)
        nbformat.validate(doc)
        self.assertEqual([c.source for c in doc.cells],[self.code])
        ns={'Path':Path,'MODEL':KEY,'DRIVE_FOLDER':'DATN26'}
        exec(self.code[self.code.index('def output_root('):self.code.index('# END ROUTING')],ns)
        self.assertEqual(ns['output_root'](self.work), self.work/'DATN26/26_6_15')
        action=ns['next_action']
        d=self.work/'route'
        self.assertEqual(action(d,'HUAN_LUYEN'),'train')
        d.mkdir()
        with self.assertRaises(RuntimeError):
            action(d,'HUAN_LUYEN')
        self.assertEqual(action(d,'THU_LAI'),'retry')
        (d/'resume').mkdir()
        self.assertEqual(action(d,'HUAN_LUYEN'),'resume')
        (d/'trained.json').touch()
        self.assertEqual(action(d,'HUAN_LUYEN'),'eval')
        (d/'complete.json').touch()
        self.assertEqual(action(d,'HUAN_LUYEN'),'summary')

    def test_original_settings_and_isolated_validation(self):
        import yaml
        r=self.r
        meta,p,runs=r.load()
        self.assertEqual(list(runs),[KEY])
        req=r.read(B/'request.json')
        a=r.arguments(p,runs[KEY],self.work,self.work,8)
        old=ROOT/'artifacts/experiments/model_comparison/results/yolo26n_960/args.yaml'
        baseline=yaml.safe_load(old.read_bytes())
        self.assertEqual(len(baseline),115)
        self.assertEqual(a['name'],KEY)
        self.assertEqual(Path(a['project']),self.work.resolve())
        self.assertEqual(Path(a['data']),self.work/'fit.yaml')
        self.assertNotIn('save_dir',a)
        self.assertNotIn('augmentations',a)
        baseline.pop('save_dir')
        baseline.update(name=KEY,data=a['data'],project=a['project'])
        self.assertEqual(a,baseline)
        self.assertIsNone(a['nms'])
        self.assertIsNone(a['conf'])
        self.assertFalse(runs[KEY]['nms'])
        self.assertEqual(meta['legacy_yaml_sha256'],r.sha(old))
        print('LEGACY MATCH 111 fields plus 4 identifiers and paths')
        self.assertEqual(meta['initial_sha256'],req['sha256'])
        self.assertEqual(meta['sources'],r.read(B/'inputs.json')['sources'])
        self.assertEqual(r.sha(self.work/'scoring26.py'),r.sha(B/'scoring26.py'))
        self.assertEqual(r.batch_for(self.work),8)
        with self.assertRaises(ValueError):
            r.arguments(p,runs[KEY],self.work,self.work,4)
        p['train']['nbs']=8
        with self.assertRaises(ValueError):
            r.arguments(p,runs[KEY],self.work,self.work,8)

    def test_reject_unintended_change(self):
        r=self.r
        _,p,runs=r.load()
        a=r.arguments(p,runs[KEY],self.work,self.work,8)
        observed=dict(a,save_dir=str(self.work/KEY))
        r.verify_effective(observed,a,False)
        for k,v in [('mosaic',.5),('nms',False),('iou',.5),('warmup_bias_lr',0),('augmentations',[])]:
            with self.subTest(field=k), self.assertRaises(ValueError):
                r.verify_effective({**observed,k:v},a,False)
        with self.assertRaises(ValueError):
            r.verify_effective(dict(observed,model='best.pt'),a,False)
        with self.assertRaises(ValueError):
            r.verify_effective(dict(observed,model='best.pt',resume='best.pt',scale=.3),a,True)

    def test_data_and_export(self):
        r=self.r
        meta,p,runs=r.load()
        data=self.work/'real'
        r.prepare(ROOT/'data/datasets/v14_final.zip',data,p)
        self.assertFalse((data/'test').exists())
        gt=r.truth(data,meta['sources'],p)
        self.assertEqual((len(gt['images']),len(gt['annotations'])),(137,395))
        with contextlib.chdir(self.work):
            r.probe(runs[KEY],p,self.work/'probe')

    def test_interrupt_resume(self):
        import cv2, numpy as np, yaml
        r,c=self.r,self.recovery
        _,p,runs=r.load()
        spec=runs[KEY]
        # Small CPU integration fixture. Keep real physical and nominal batches.
        spec['size']=64
        p['train'].update(epochs=3,workers=0,amp=False,plots=False,warmup_epochs=0)
        p['train'].update(device='cpu',imgsz=64,close_mosaic=0)
        folder=self.work/'batch8'/KEY
        folder.mkdir(parents=True)
        r.write(folder/'run.json',dict(run=KEY,batch=8,split='valid',files=r.code_id(),dataset=p['dataset']['sha256']))
        data=self.work/'tiny'
        for split,count in [('train',64),('valid',8)]:
            p['dataset']['counts'][split][0]=count
            for part in ('images','labels'):
                (data/split/part).mkdir(parents=True)
            for i in range(count):
                im=np.zeros((64,64,3),np.uint8)
                im[16:48,16:48]=(100,180,240)
                cv2.imwrite(str(data/split/'images'/f'{i}.jpg'),im)
                (data/split/'labels'/f'{i}.txt').write_text('0 .5 .5 .5 .5')
        def config(path):
            (path/'fit.yaml').write_text(yaml.safe_dump(dict(path=path.as_posix(),
                train='train/images',val='valid/images',names=p['dataset']['names'])))
        config(data)
        initial=ROOT/'artifacts/runs/verify_26_5_local/yolo26n.pt'
        self.assertEqual(r.sha(initial),r.read(B/'request.json')['sha256'])
        with contextlib.chdir(self.work):
            net=r.YOLO(str(initial))
            def interrupt(t):
                if t.epoch==2:
                    raise Interrupt()
            net.add_callback('on_train_batch_end',interrupt)
            with self.assertRaises(Interrupt):
                c.train(net,initial,p,spec,data,folder,8)
            self.assertFalse((folder/'trained.json').exists())
            self.assertEqual([x['steps'] for x in r.read(folder/'epochs.json')],[1,2])
            new=self.work/'relocated'
            data.rename(new)
            config(new)
            cp=folder/'resume/slot0.pt'
            good=cp.read_bytes()
            cp.write_bytes(b'incomplete')
            self.assertEqual(c.pick(folder,KEY,3)[0],1)
            cp.write_bytes(good)
            with (folder/KEY/'results.csv').open('a') as f:
                f.write('3,partial')
            c.restore(p,spec,new,folder,8)
            log=r.read(folder/'resume_log.json')
            self.assertEqual(log[-1]['next_epoch'],3)
            self.assertEqual([x['epoch'] for x in r.read(folder/'epochs.json')],[1,2,3])
            actual=yaml.safe_load((folder/KEY/'args.yaml').read_bytes())
            for key,value in [('nbs',64),('batch',8),('nms',None),('mosaic',1.),('degrees',0.),('scale',.5),('warmup_bias_lr',.1)]:
                self.assertEqual(actual[key],value)
            self.assertTrue((folder/'effective_start.json').is_file())
            self.assertTrue((folder/'effective_resume_2.json').is_file())
            self.assertEqual(r.read(folder/'trained.json')['best_sha256'],r.sha(folder/KEY/'weights/best.pt'))
            print('RESUME CPU PASS', log[-1]['next_epoch'])
            # Exercise the same exporter, evaluator and results writer without Drive or Colab.
            (new/'valid/labels/0.txt').write_text('0 .5 .5 .02 .5')
            p['dataset']['counts']['valid']=[8,8,0,8,1]
            spec['size']=960
            gt=r.truth(new,{f'{i}.jpg':[str(i),64,64] for i in range(8)},p)
            r.measure(new,gt,spec,p,folder)
            ns=dict(WORK=self.work,json=json,Path=Path,hashlib=hashlib)
            exec(self.code[self.code.index('import csv\n\n\ndef digest'):self.code.index('folder=ROOT/"batch8"/MODEL')],ns)
            ns['summary'](folder,KEY,8)
            with (folder/'valid_D_26n.csv').open(encoding='utf-8-sig') as f:
                result=list(csv.DictReader(f))
            self.assertEqual([(a['size'],a['backend']) for a in result],
                              [('640','pt'),('640','onnx'),('960','pt'),('960','onnx')])
            print('EXPORT CPU PASS',len(result))


if __name__=='__main__':
    unittest.main(verbosity=2)
