"""Offline tests of two standalone cells. Training and Drive are not invoked."""
import ast
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import nbformat
HERE=Path(__file__).resolve().parent
MODELS={"A_ssdlite":"SSDLite320","A_26n":"YOLO26n_320"}
SOURCE=HERE.parent/"muc_26_5/DATN_26_5_Doi_chung_320.ipynb"

src=json.loads(SOURCE.read_bytes())
shared="\n".join("".join(src["cells"][i]["source"]) for i in (5,6,7,8))


def code(name):
    return (HERE/(name+".txt")).read_bytes().decode()


def unpack(text,work):
    import base64
    ctx=dict(WORK=work,base64=base64,json=json,hashlib=hashlib)
    exec(text,ctx)


def worker(key,root):
    text=code(MODELS[key])
    jobs=[]
    class Subprocess:
        @staticmethod
        def run(*args,**kwargs): pass
    env=dict(ROOT=root,WORK=root,job=lambda *args:jobs.append(args),subprocess=Subprocess,PY="fixture",
             MODEL=key,Path=Path,KEYS=list(MODELS),hashlib=hashlib,json=json)
    exec(text.split("# ----- Điều phối riêng một mô hình -----")[1].split("run_one(MODEL, MODE)")[0],env)
    return env,jobs


class CellTest(unittest.TestCase):
    def test_recovery(self):
        for name in MODELS.values():
            file=HERE/(name+".txt")
            text=code(name) if file.exists() else "\n".join("".join(c["source"]) for c in src["cells"])
            self.assertTrue('str(WORK/"resume_a.py"),action' in text,"Chưa chuyển lượt chạy sang bộ khôi phục")
            self.assertIn("for line in child.stdout:",text)
            self.assertIn('ROOT = Path("/content/drive/MyDrive") / DRIVE_FOLDER / "26_5"',text)
            self.assertNotIn('str(WORK/"control.py"),action',text)

    def test_standalone(self):
        html=(HERE/"COPY_2_CELLS.html").read_text("utf8")
        values,_=json.JSONDecoder().raw_decode(html.split("const cells=")[1])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            unpack(shared,root)
            for key,name in MODELS.items():
                n=nbformat.read(HERE/(name+".ipynb"),as_version=4)
                nbformat.validate(n)
                self.assertEqual(len(n.cells),1)
                text=code(name)
                self.assertEqual(n.cells[0].source,text)
                self.assertEqual(values[name],text)
                compile(text,name,"exec")
                constants={t.targets[0].id:t.value.value for t in ast.parse(text).body
                           if isinstance(t,ast.Assign) and isinstance(t.targets[0],ast.Name)
                           and isinstance(t.value,ast.Constant)}
                self.assertEqual((constants["MODEL"],constants["MODE"],constants["DRIVE_FOLDER"]),
                                 (key,"HUAN_LUYEN","DATN26"))
                dest=root/key
                dest.mkdir()
                unpack(text[text.index('(WORK/"protocol.yaml")'):text.index("def job(")],dest)
                self.assertEqual((dest/"resume_a.py").read_text("utf8"),(HERE/"resume_a.py").read_text("utf8"))
                for filename in ("control.py","pairdata.py","scoring26.py","inputs.json","protocol.yaml"):
                    self.assertEqual((dest/filename).read_bytes(),(root/filename).read_bytes())

    def test_single_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key in MODELS:
                env,jobs=worker(key,Path(tmp))
                env["summary"]=lambda *a: None
                run=env["run_one"]
                run(key,"HUAN_LUYEN")
                self.assertEqual(jobs,[("probe",key),("train",key),("eval",key)])
                jobs.clear()
                run(key,"KIEM_TRA")
                self.assertEqual(jobs,[("probe",key)])
                with self.assertRaises(RuntimeError):
                    run("ALL","HUAN_LUYEN")

    def test_resume_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for key in MODELS:
                env,jobs=worker(key,root)
                env["summary"]=lambda *a:None
                run=env["run_one"]
                folder=root/"batch8"/key
                (folder/"resume").mkdir(parents=True)
                (folder/"resume"/"slot0.json").touch()
                for mode in ("HUAN_LUYEN","RESUME"):
                    jobs.clear()
                    run(key,mode)
                    self.assertEqual(jobs,[("resume",key),("eval",key)])
                (folder/"trained.json").touch()
                jobs.clear()
                run(key,"RESUME")
                self.assertEqual(jobs,[("eval",key)])
                jobs.clear()
                (folder/"trained.json").unlink()
                (folder/"resume"/"slot0.json").unlink()
                (folder/key/"weights").mkdir(parents=True)
                (folder/key/"weights"/"last.pt").touch()
                run(key,"RESUME")
                self.assertEqual(jobs,[("resume",key),("eval",key)])

    def test_interruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            key="A_ssdlite"
            folder=root/"batch8"/key
            folder.mkdir(parents=True)
            env,jobs=worker(key,root)
            env["summary"]=lambda *a: None
            run=env["run_one"]
            with self.assertRaises(RuntimeError):
                run(key,"HUAN_LUYEN")
            run(key,"THU_LAI")
            self.assertEqual(jobs,[("probe",key),("retry",key),("eval",key)])
            (folder/"trained.json").touch()
            jobs.clear()
            run(key,"HUAN_LUYEN")
            self.assertEqual(jobs,[("eval",key)])
            jobs.clear()
            (folder/"complete.json").touch()
            run(key,"HUAN_LUYEN")
            self.assertFalse(jobs)

    def test_stop_on_oom_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"batch8").mkdir()
            env,jobs=worker("A_26n",root)
            def oom(action,key):
                jobs.append(action)
                (root/"batch8/OOM.json").touch()
            env["job"]=oom
            with self.assertRaises(RuntimeError):
                env["run_one"]("A_26n","HUAN_LUYEN")
            self.assertEqual(jobs,["probe"])

    def test_csv_isolation(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            unpack(shared,root)
            group=root/"batch8"
            group.mkdir()
            (group/"valid.csv").write_bytes(b"keep")
            for key in MODELS:
                env,jobs=worker(key,root)
                folder=group/key
                w=folder/key/"weights"
                w.mkdir(parents=True)
                (w/"best.pt").write_bytes(b"pt")
                out=folder/"eval_fixture"
                out.mkdir()
                (out/"best.onnx").write_bytes(b"onnx")
                def write(file,**kwargs):
                    file.write_text(json.dumps(kwargs),"utf8")
                digest=env["digest"]
                files={f.name:digest(f) for f in root.iterdir() if f.is_file()}
                write(folder/"run.json",run=key,batch=8,files=files,split="valid")
                pt=digest(w/"best.pt")
                write(folder/"trained.json",best_sha256=pt)
                pair=dict(pt=dict(ap=0),onnx=dict(ap=0),conversion=dict(passed=True))
                write(out/"metrics.json",run=key,split="valid",best_sha256=pt,
                      hashes={"best.onnx":digest(out/"best.onnx")},valid={"320":pair})
                write(folder/"complete.json",directory=out.name,sha256=digest(out/"metrics.json"))
                with patch.dict(sys.modules,{"IPython.display":SimpleNamespace(display=lambda a: None),
                                              "pandas":SimpleNamespace(DataFrame=list)}):
                    env["run_one"](key,"HUAN_LUYEN")
                self.assertFalse(jobs)
                with (folder/f"valid_{key}.csv").open(encoding="utf-8-sig") as f:
                    rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),2)
                self.assertEqual({r["run"] for r in rows},{key})
                self.assertEqual((group/"valid.csv").read_bytes(),b"keep")
                (out/"best.onnx").write_bytes(b"changed")
                with self.assertRaisesRegex(RuntimeError,"best.onnx"):
                    env["run_one"](key,"HUAN_LUYEN")


if __name__=="__main__":
    unittest.main(verbosity=2)

