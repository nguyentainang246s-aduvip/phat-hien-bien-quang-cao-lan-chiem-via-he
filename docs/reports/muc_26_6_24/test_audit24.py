"""Synthetic artifact tests. No training, test-set access or persistent mock scores."""
import ast
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml
import audit24 as a
import build

os.environ["MPLBACKEND"]="Agg"
os.environ["YOLO_OFFLINE"]="true"
sys.path.insert(0,str(build.PREV))
import train23 as t
import scoring26 as scorer

GT=build.ground_truth()
P=a.P


def change(path,**updates):
    t.write(path,{**t.read(path),**updates})


def generate(root,key,n=26,finish=True,resume=0,conversion=True):
    r=a.RUNS[key]
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        out=root/key
        spec=dict(config=P,run=r,source=a.SOURCES)
        store=t.Store(out,work,spec)
        native=io.StringIO()
        caps=a.step_limits(r,{resume+1},n)
        for index in range(1,n+1):
            if index==1 or index==resume+1:
                store=t.Store(out,work,spec)
                t.write(out/f"session_{index-1:03d}.json",dict(torch="2.14.0+cu130",
                    torchvision="0.29.0+cu130",ultralytics="8.4.152",cuda="13",gpu="SIMULATION",
                    resume_from=index-1))
            for k in ("last","best"):
                (work/(k+".pt")).write_text("fixture "+str(index))
            row=dict(epoch=index,steps=sum(caps[:index]))
            extra={}
            if key==a.SSD:
                row.update(loss=3/index,ap_native=.52-.001*index,lr=.002,epoch_s=1)
            else:
                row[a.MAP]=.52-.001*index
                for loss in ("box","cls","dfl"):
                    row["train/"+loss+"_loss"]=3/index
                    row["val/"+loss+"_loss"]=1+index/100
                vals={k:v for k,v in row.items() if k!="steps"}
                writer=csv.DictWriter(native,list(vals))
                if index==1:
                    writer.writeheader()
                writer.writerow(vals)
                extra=dict(native_csv=native.getvalue(),stop_epoch=1,stop_fitness=.519)
            store.commit(row,work/"last.pt",work/"best.pt" if index==1 else None,
                         finish and index==n,**extra)
        if key!=a.SSD:
            args=dict(P["train"],**P["recipes"][r["recipe"]])
            args.update(imgsz=r["size"],pretrained=True,task="detect",mode="train",fraction=1.0,
                        single_cls=False,freeze=None,data="/content/v15_1_final/data.yaml",
                        model="last.pt" if resume else r["weights"],resume="last.pt" if resume else False)
            (out/"args.yaml").write_text(yaml.safe_dump(args))
        if not finish:
            return out
        s=store.info
        shutil.copyfile(out/s["best"]["name"],out/"best.pt")
        (out/"best.onnx").write_bytes(b"synthetic ONNX")
        gt=json.loads(json.dumps(GT))
        if key==a.SSD:
            scorer.ap(gt,[],P["metrics"])
        t.write(out/"valid_gt.json",gt)
        valid={}
        for size in r["eval"]:
            pair={}
            for fmt in ("pt","onnx"):
                pred=[dict(image_id=x["image_id"],bbox=x["bbox"],category_id=1,score=0.9)
                      for x in GT["annotations"][:40]] if conversion or fmt=="pt" else []
                t.write(out/f"valid_{size}_{fmt}.json",pred)
                pair[fmt]=scorer.metrics(gt,pred,P["metrics"])
            pair["conversion"]=scorer.compare(pair,P["export"])
            valid[str(size)]=pair
        t.write(out/"metrics.json",dict(model=key,split="valid",valid=valid))
        files=[*out.glob("valid_*.json"),out/"metrics.json",out/"best.onnx",out/"best.pt",out/"results.csv"]
        t.write(out/"complete.json",dict(epochs=n,best_epoch=1,conversion_passed=conversion,
                hashes={q.name:t.sha(q) for q in files}))
        return out


class Check(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.key="B_12n"

    def status(self,expected):
        info=a.audit([self.root])["runs"][self.key]
        self.assertEqual(info["status"],expected,info["note"])
        return info

    def test_all_six_two_accounts_dir_and_zip(self):
        one=self.root/"one"
        two=self.root/"two"
        for i,key in enumerate(a.RUNS):
            generate(one if i%2 else two,key,resume=10)
        z=self.root/"two.zip"
        with zipfile.ZipFile(z,"w",compression=zipfile.ZIP_DEFLATED) as f:
            for x in two.rglob("*"):
                if x.is_file():
                    f.write(x,"MyDrive/26_6_23/"+x.relative_to(two).as_posix())
        result=a.audit([one,z])
        self.assertTrue(result["ready"],[r["note"] for r in result["runs"].values()])
        self.assertEqual(len(list(a.score_rows(result))),20)
        self.assertTrue(all(r["resumes"]==[11] for r in result["runs"].values()))
        a.publish(result,self.root/"report")
        self.assertIn("6/6",(self.root/"report/report.html").read_text("utf8"))
        with (self.root/"report/valid.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))),20)
        with self.assertRaises(FileExistsError):
            a.publish(result,self.root/"report")

    def test_before_first_epoch_partial_resume_and_export(self):
        self.status("missing")
        f=self.root/self.key
        f.mkdir()
        t.write(f/"protocol.json",dict(config=P,run=a.RUNS[self.key],source=a.SOURCES))
        self.status("waiting")
        generate(self.root,self.key,n=4,finish=False,resume=2)
        self.assertEqual(self.status("partial")["resumes"],[3])
        (f/"session_002.json").unlink()
        self.status("incomplete")
        shutil.rmtree(f)
        generate(self.root,self.key)
        (f/"complete.json").unlink()
        self.status("export")

    def test_duplicate_and_broken_zip(self):
        generate(self.root,self.key,n=1,finish=False)
        generate(self.root/"another",self.key,n=2,finish=False)
        self.status("duplicate")
        broken=self.root/"bad.zip"
        broken.write_bytes(b"invalid")
        self.assertTrue(a.audit([broken])["issues"])

    def test_wrong_protocol_or_effective_config(self):
        f=generate(self.root,self.key,n=2,finish=False)
        p=f/"protocol.json"
        initial=t.read(p)
        for field in ("run","source","config"):
            bad=t.read(p)
            if field=="run":
                bad[field]["sha256"]="0"*64
            elif field=="source":
                bad[field]["train23.py"]="old"
            else:
                bad[field]["dataset"]["id"]="v14_final"
            t.write(p,bad)
            self.status("invalid")
            t.write(p,initial)
        args=yaml.safe_load((f/"args.yaml").read_text())
        args["nbs"]=8
        (f/"args.yaml").write_text(yaml.safe_dump(args))
        self.status("invalid")

    def test_history_changes(self):
        f=generate(self.root,self.key,n=4,finish=False)
        for key,value in [("epoch",1),("phase","odd"),("steps",0),("images",1448),
                          ("batches",115),("variants",0),("resumed",2)]:
            with self.subTest(field=key):
                state=t.read(f/"state.json")
                state["history"][1][key]=value
                t.write(f/"state.json",state)
                self.status("invalid")
                shutil.rmtree(f)
                generate(self.root,self.key,n=4,finish=False)
        (f/"results.csv").write_text("epoch\n1\n")
        self.status("invalid")

    def test_bad_checkpoint_or_missing_file(self):
        f=generate(self.root,self.key)
        cp=f/t.read(f/"state.json")["last"]["name"]
        cp.write_bytes(b"changed")
        self.status("invalid")
        cp.unlink()
        self.status("incomplete")

    def test_export_mismatch_excluded(self):
        generate(self.root,self.key,conversion=False)
        self.status("review")
        self.assertFalse(list(a.score_rows(a.audit([self.root]))))

    def test_scores_recomputed_despite_changed_manifest(self):
        f=generate(self.root,self.key)
        meta=t.read(f/"complete.json")
        for name in ("metrics.json","valid_gt.json","valid_640_onnx.json"):
            with self.subTest(filename=name):
                path=f/name
                old=path.read_bytes()
                obj=t.read(path)
                if name=="metrics.json":
                    obj["valid"]["640"]["pt"]["ap"]=.999
                elif name=="valid_gt.json":
                    obj["annotations"].pop()
                else:
                    obj[0]["image_id"]=500
                t.write(path,obj)
                meta["hashes"][name]=t.sha(path)
                t.write(f/"complete.json",meta)
                self.status("invalid")
                path.write_bytes(old)
                meta["hashes"][name]=t.sha(path)

    def test_stop_and_curves(self):
        f=generate(self.root,self.key)
        state=t.read(f/"state.json")
        self.assertTrue(a.trends(state["history"],False)["observations"])
        change(f/"state.json",best_epoch=25)
        self.status("invalid")
        shutil.rmtree(f)
        generate(self.root,self.key,n=3,finish=True)
        self.status("invalid")
        self.assertTrue(a.trends([dict(loss=1,ap_native=.1)]*20,True)["observations"])

    def test_legacy_zip(self):
        with zipfile.ZipFile(self.root/"old.zip","w") as z:
            z.writestr("B_12n/request.json","{}")
            z.writestr("B_12n/complete.json","{}")
            z.writestr("B_12n/B_12n/results.csv","epoch")
        self.assertIn("request.json",self.status("invalid")["note"])

    def test_step_bounds_match_trainer(self):
        import numpy as np
        for key in ("B_12n","A_26n","A_ssdlite"):
            factor=8 if key=="B_12n" else 1
            expected=[]
            for epoch in range(100):
                if epoch in (0,2,19):
                    last=-1
                n=0
                for i in range(116):
                    ni=116*epoch+i
                    acc=int(np.interp(ni,[0,348],[1,factor]).round())
                    if ni-last>=acc:
                        n+=1
                        last=ni
                expected.append(n)
            self.assertEqual(expected,a.step_limits(a.RUNS[key],{3,20},100))
        f=generate(self.root,self.key,n=2,finish=False)
        s=t.read(f/"state.json")
        s["history"][0]["steps"]=116
        t.write(f/"state.json",s)
        self.assertIn("sai steps",self.status("invalid")["note"])

    def test_colab(self):
        home=build.HERE
        src=(home/"Kiem_tra_26_6_24.txt").read_text("utf8")
        nb=t.read(home/"Kiem_tra_26_6_24.ipynb")
        self.assertEqual(src,"".join(nb["cells"][0]["source"]))
        compile(src,"cell","exec")
        tree=ast.parse(src)
        bundle=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=="files")
        self.assertEqual(set(bundle),{"audit24.py","report24.py","reference24.py"})
        for name,text in bundle.items():
            self.assertEqual(text,(home/name).read_text("utf8"))


if __name__=="__main__":
    unittest.main(verbosity=2)
