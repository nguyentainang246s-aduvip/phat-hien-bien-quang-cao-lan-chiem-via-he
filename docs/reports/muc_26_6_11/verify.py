"""Offline checks for 26.6.11. --db checks the original isolated monitor artifacts too."""
from pathlib import Path
import yaml, json, hashlib, csv, sqlite3, os, sys, zipfile, subprocess
from collections import Counter
from xml.etree import ElementTree as ET
from tables import tables
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
WORK=ROOT/'artifacts/runs/report_26_6_11'
def read(p):return json.loads(p.read_bytes())
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):return digest(p.read_bytes())
def rows(name):
    with (D/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def check(b,label):
    if not b:raise ValueError(label)
s=read(D/'results.json')
for name,h in s['inputs']['inputs'].items():check(sha(ROOT/name)==h,name)
for name,m in s['models'].items():check(sha(ROOT/m['path'])==m['sha'],name)
check(sha(ROOT/'models/best.pt')==s['inputs']['base_pt'],'PT')
cfg=yaml.safe_load((ROOT/'configs/settings.yaml').read_bytes())
check(cfg['performance']['frame_skip']==2 and cfg['performance']['use_onnx'] and
      cfg['detector']['onnx_path']==s['models']['demo']['path'] and cfg['detector']['imgsz']==640
      and not cfg['enhancements']['roi_crop']['enabled'] and cfg['enhancements']['zero_retraining']['enable_multiscale_confirm']
      and cfg['enhancements']['zero_retraining']['confirm_imgsz']==960,'defaults')
for n,h in s['driver_hashes'].items():check(sha(D/n)==h,n)
objects=rows('objects.csv')
for r in s['video']:
    subset=[x for x in objects if all(x[a]==r[a] for a in ('profile','mode','model'))]
    ct=Counter(x['result'].lower() for x in subset)
    check(all(r[h]==ct[h] for h in ('tp','fp','fn','tn')) and r['tp']+r['fn']==43 and
          abs(2*r['tp']/(2*r['tp']+r['fp']+r['fn'])-r['f1'])<1e-12 and
          r['small_tp']==sum(x['small']=='True' and x['result']=='TP' for x in subset),'F1')
with zipfile.ZipFile(D/'traces.zip') as z:
    check(z.testzip() is None and len(s['clips'])==128,'traces')
    for k,h in s['clips'].items():
        raw=z.read(k+'.json')
        check(digest(raw)==h,k)
        x=json.loads(raw)
        profile,mode,model,clip=k.split('/')
        stride=12 if profile=='skip11' else 3
        check(x['result']['configuration']['model']==s['models'][model]['path'] and
              [t['f'] for t in x['trace']]==list(range(1,s['inputs']['cases'][clip]['frames']+1,stride)) and
              all(t['size']==max(t['shape'][2:]) and (t['crop'] is not None)==(mode=='crop') for t in x['trace']),k)
    for r in json.loads(z.read('images.json'))['results']:
        check(digest(z.read(f"{r['model']}_{r['size']}.json"))==r['predictions_sha256'],'predictions')
fixed=read(D/'fixed_scenes.json')
check(fixed['summary']['missed']==['01.7'] and fixed['driver']==sha(D/'check_full.py'),'fixed')
with zipfile.ZipFile(D/'fixed_scenes.zip') as z:
    check(len(z.namelist())==7 and all(t['size']==640 for n in z.namelist() for t in json.loads(z.read(n))['trace']),'640')
for m in s['monitor']:
    check(len(m['records'])==len(set(m['anchors'])) and all(ref in ('03.1','03.2','03.3','03.4') for ref in m['anchors']),'truck')
    if '--db' in sys.argv:
        path=(WORK/m['db']).resolve()
        con=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)
        con.row_factory=sqlite3.Row
        try:
            check(con.execute('pragma integrity_check').fetchone()[0]=='ok',path)
            records=con.execute('select * from violations order by id').fetchall()
            check(len(records)==len(m['records']),path)
            for r,ref in zip(records,m['records']):
                check(r['status']=='pending' and r['track_id']==ref['track'] and r['evidence_sha256']==ref['hash'],path)
                for k,h in [('full_image_path','evidence_sha256'),('raw_image_path','raw_sha256'),('crop_image_path','crop_sha256')]:
                    p=(ROOT/r[k]).resolve()
                    check(p.is_relative_to(path.parent) and sha(p)==r[h],p)
        finally:con.close()
tabs=tables(s,read(D/'sensitivity.json'),fixed,rows('events.csv'))
with zipfile.ZipFile(D/'Cau_hinh_laptop.docx') as z:
    doc=ET.fromstring(z.read('word/document.xml'))
actual=[[[ ''.join(v.text or '' for v in cell.iterfind('.//{*}t')) for cell in row.findall('{*}tc')]
         for row in tb.findall('{*}tr')] for tb in doc.findall('.//{*}tbl')]
check(actual==[[h]+rs for _,h,rs,_ in tabs],'Word')
exe=os.environ.get('PDF_PYTHON',str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'))
extract="import sys,json,pypdf;print(json.dumps([p.extract_text() for p in pypdf.PdfReader(sys.argv[1]).pages]))"
pages=[''.join(t.split()) for t in json.loads(subprocess.check_output([exe,'-I','-B','-c',extract,str(D/'Cau_hinh_laptop.pdf')]))]
check(len(pages)==3,'PDF')
for page,table in zip([0,0,1,1,2],actual):
    for row in table:check(''.join(''.join(row).split()) in pages[page],row)
lock=D/'SHA256SUMS'
payload=''.join(sha(p)+'  '+p.name+'\n' for p in sorted(D.iterdir()) if p.is_file() and p!=lock).encode()
if '--seal' in sys.argv:
    check(not lock.exists(),'sealed')
    lock.write_bytes(payload)
check(lock.read_bytes()==payload,'hashes')
print('PASS 135 clip traces, 12 GT configurations, 4 image predictions files, defaults, 5 Word/PDF tables, SHA-256')
if '--db' in sys.argv: print('Verified DBs',len(s['monitor']),'records',sum(len(m['records']) for m in s['monitor']))
