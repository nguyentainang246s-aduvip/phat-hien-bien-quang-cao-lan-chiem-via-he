"""Check packaging, fit-only data, rotations and the 960px Mosaic loader offline."""
import ast
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import nbformat
import train23 as t
from build import HERE, FILES, TITLE, cell


def check_colab_backend(tree, key):
    from unittest.mock import patch
    launcher = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name=="run_colab")
    env_stmt = next(n for n in launcher.body if isinstance(n, ast.Assign)
                    and isinstance(n.targets[0], ast.Name) and n.targets[0].id=="env")
    inline = "module://matplotlib_inline.backend_inline"
    with patch.dict(os.environ, MPLBACKEND=inline):
        scope = {"os":os}
        exec(compile(ast.Module(body=[env_stmt], type_ignores=[]), key, "exec"), scope)
        assert os.environ["MPLBACKEND"] == inline
        assert scope["env"]["MPLBACKEND"] == "Agg"
        if key=="B_12n":
            subprocess.run([sys.executable,"-B","-c",
                            "import matplotlib; from matplotlib import font_manager; "
                            "assert matplotlib.get_backend().lower()=='agg'"],
                           env=scope["env"],check=True)
            print("OK Colab inline -> Agg, Matplotlib font_manager")


def package():
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        digest, f = line.split("  ")
        assert t.sha(HERE/f) == digest
    html = (HERE/"copy.html").read_text("utf8")
    codes = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
    all_cells = nbformat.read(HERE/(TITLE+".ipynb"), as_version=4)
    nbformat.validate(all_cells)
    assert len(all_cells.cells)==7 and len(codes)==6
    with zipfile.ZipFile(HERE/(TITLE+".zip")) as z:
        assert len(z.namelist()) == 6
        for idx,(k,s) in enumerate(codes.items(),1):
            one = nbformat.reads(z.read(k+".ipynb").decode(),as_version=4)
            nbformat.validate(one)
            assert len(one.cells)==2
            assert s==cell(k)==(HERE/"cells"/(k+".txt")).read_text("utf8")
            assert s==one.cells[1].source==all_cells.cells[idx].source
            tree=ast.parse(s)
            check_colab_backend(tree,k)
            values={a.targets[0].id:ast.literal_eval(a.value) for a in tree.body if isinstance(a,ast.Assign)}
            assert values["MODEL"]==k and values["FOLDER"]=="DATN26"
            for f in FILES:
                assert values["SOURCES"][f]==(HERE/f).read_text("utf8").rstrip()+"\n"
            assert "v15_1_final_test" not in s and 'stderr=subprocess.STDOUT' in s
            print("OK",k,"html/txt/ipynb/zip",len(s))


def interrupted_write(root):
    from unittest.mock import patch
    out = root/"drive"
    work = root/"session"
    work.mkdir()
    last = work/"last.pt"
    last.write_bytes(b"fixture-epoch-1")
    s = t.Store(out,work,{"test":1})
    s.commit({"epoch":1},last,last,False)
    last.write_bytes(b"fixture-epoch-2")
    try:
        with patch.object(t,"write",side_effect=OSError("stopped before state commit")):
            s.commit({"epoch":2},last,last,False)
    except OSError:
        pass
    s = t.Store(out,work,{"test":1})
    assert last.read_bytes()==b"fixture-epoch-1" and s.start==1
    last.write_bytes(b"fixture-epoch-2")
    try:
        with patch.object(s,"table",side_effect=OSError("stopped before CSV")):
            s.commit({"epoch":2},last,None,True)
    except OSError:
        pass
    s = t.Store(out,work,{"test":1})
    assert s.start==2 and (work/"best.pt").read_bytes()==b"fixture-epoch-1"
    assert [r["epoch"] for r in t.rows(out/"results.csv")]==["1","2"]
    assert s.info["finished"] and s.info["best_epoch"]==1
    (out/s.info["last"]["name"]).write_bytes(b"bad")
    try:
        t.Store(out,work,{"test":1})
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted invalid checkpoint")
    print("OK interrupted state, CSV reconstruction, corrupt checkpoint rejected")


def check(root):
    p=t.read(HERE/"protocol.json")
    data, gt=t.setup(HERE.parents[2]/"data/datasets/v15_1_final_fit.zip",root,p)
    assert not (data/"test").exists()
    assert len(gt["images"])==198 and len(gt["annotations"])==598
    t.torch.set_num_threads(2)
    for ssd in (False,True):
        ds=t.rotating(data,.5,ssd)
        for epoch in (1,2,3):
            ds.select(epoch)
            assert len(ds)==924
            assert len(t.DataLoader(ds,batch_size=8))==116
            assert len(ds[0])>0
    opts=dict(p["train"],**p["recipes"]["edge"])
    opts.update(model="yolo26n.yaml",device="cpu",data=str(data/"data.yaml"),imgsz=960,
                project=str(root),name="loader")
    trainer=t.Trainer(overrides=opts)
    trainer.setup_model()
    loader=trainer.get_dataloader(str(data/"train/images"),8,rank=-1)
    assert len(loader)==116 and loader.num_workers==0
    ds=loader.dataset
    ordered=t.phases(data)
    for epoch in (1,2,3):
        ds.select(epoch)
        actual={Path(k).name for k in ds.current.im_files}
        assert actual==set(ordered[(epoch-1)%2])
        assert ds.current.transforms.transforms[0].transforms[0].dataset is ds.current
        batch=next(iter(loader))
        assert tuple(batch["img"].shape)==(8,3,960,960)
        assert all(Path(k).name in actual for k in batch["im_file"])
    print("OK fit SHA256, valid 198/598, odd-even-odd 924/116, 320 and 960, Mosaic")


if __name__=="__main__":
    package()
    parent=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir=parent) as d:
        interrupted_write(Path(d))
        check(Path(d))
