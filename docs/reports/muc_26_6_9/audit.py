"""Read original downloads, rerun the frozen six-run review. Never import code from ZIPs."""
import argparse
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
D = Path(__file__).resolve().parent
ROOT = D.parents[2]
sys.path.insert(0,str(D.parent/'muc_26_6_3'))
import review
from review import sha, read, require
import json

ARCHIVES = {
    'A_ssdlite':'26_5-20261222T172940Z-1-001.zip',
    'A_26n':'26_5-20261222T172928Z-1-001.zip',
    'B_v8n':'B_v8n-20261222T162141Z-1-001.zip',
    'B_11n':'B_11n-20261222T161523Z-1-001.zip',
    'B_12n':'B_12n-20261222T162428Z-1-001.zip',
    'B_26n':'B_26n-20261222T161523Z-1-001.zip',
}

def unpack(source,root):
    provenance={}
    for key,name in ARCHIVES.items():
        path=source/name
        prefix=('26_5/batch8/' if key.startswith('A_') else '')+key+'/'
        folder=root/('26_5' if key.startswith('A_') else '26_4')/'batch8'/key
        with zipfile.ZipFile(path) as z:
            require(sum(f.file_size for f in z.infolist())<250_000_000,name)
            for f in z.infolist():
                n=f.filename
                require(n.startswith(prefix) and '\\' not in n and ':' not in n,n)
                rel=PurePosixPath(n[len(prefix):])
                require(not rel.is_absolute() and '..' not in rel.parts,n)
                if f.is_dir():continue
                target=folder/rel
                require(target.resolve().is_relative_to(folder.resolve()),n)
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(f) as src, target.open('xb') as dst:
                    shutil.copyfileobj(src,dst)
            provenance[key]=dict(file=name,sha256=sha(path),entries=len(z.infolist()))
    return provenance

def audit(source,root):
    provenance=unpack(source,root)
    dest=review.run(root,True)
    require(dest is not None,'Incomplete review')
    manifest=read(dest/'manifest.json')
    require(all(s['status']=='VERIFIED' for s in manifest['states']),'Conversion or input warning')
    for f in ('valid_A.csv','valid_B.csv','runs.csv'):
        if (D/f).exists():
            require(sha(dest/f)==sha(D/f),f)
        else:
            shutil.copyfile(dest/f,D/f)
    manifest.pop('created')
    manifest.update(archives=provenance)
    if (D/'manifest.json').exists():
        require(read(D/'manifest.json')==manifest,'Different provenance')
    else:
        (D/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),'utf8')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path,nargs='?',default=ROOT.parent)
    p.add_argument('--measure',action='store_true')
    p.add_argument('--bootstrap',action='store_true')
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT/'artifacts/runs') as temp:
        root=Path(temp)
        manifest=audit(args.source,root)
        if args.measure or args.bootstrap:
            from compare_a import compare
            saved=Path(tempfile.mkdtemp(prefix='recheck_26_6_9_',dir=ROOT/'artifacts/runs'))
            print('Recheck output',saved,flush=True)
            compare(root,manifest,args.measure,args.bootstrap,saved)
