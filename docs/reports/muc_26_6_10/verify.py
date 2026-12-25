"""Verify outputs from locked source files, the Word tables and their PDF text."""
import re, subprocess, sys, zipfile
from xml.etree import ElementTree as ET
from pathlib import Path
from audit import D, read, ensure, compile_data, sha
from tables import build
def verify():
    outputs=compile_data()
    for file,raw in outputs.items():
        ensure((D/file).read_bytes()==raw,file)
    s=read(D/'summary.json')
    ensure(s['always_missed']==['V1_OBJ_6','V4_OBJ_4'],'shared misses')
    winners=[r['run'] for r in s['primary_omissions'] if r['joint_or_solo_top']]
    ensure(winners==['B_12n','B_v8n','B_12n','B_12n','B_12n','B_11n','B_12n','B_26n'],'omissions')
    for r in s['changes']:
        a,b=[v for v in s['video'] if v['run']==r['run']]
        ensure(b['tp']-a['tp']==len(r['recovered'].split())-len(r['lost'].split()),r)
    tabs=build(s)
    with zipfile.ZipFile(D/'Tong_hop_thuc_nghiem.docx') as z:
        doc=ET.fromstring(z.read('word/document.xml'))
    actual=[[[ ''.join(v.text or '' for v in cell.iterfind('.//{*}t')) for cell in row.findall('{*}tc')]
            for row in tb.findall('{*}tr')] for tb in doc.findall('.//{*}tbl')]
    ensure(len(tabs)==12 and actual==[[h]+rs for _,h,rs,_ in tabs],'Word')
    import os, json
    bundled=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    exe=os.environ.get('PDF_PYTHON',str(bundled if bundled.exists() else sys.executable))
    extract="import sys,json,pypdf;print(json.dumps([p.extract_text() for p in pypdf.PdfReader(sys.argv[1]).pages]))"
    raw=subprocess.check_output([exe,'-I','-B','-c',extract,str(D/'Tong_hop_thuc_nghiem.pdf')])
    pages=[''.join(p.split()) for p in json.loads(raw)]
    ensure(len(pages)==5,len(pages))
    cells=0
    for (caption,headers,rows,_),page in zip(tabs,[0,0,1,1,1,2,2,2,3,3,4,4]):
        ensure(''.join(caption.split()) in pages[page],caption)
        for row in [headers]+rows:
            cells+=len(row)
            ensure(''.join(''.join(row).split()) in pages[page],row)
    for link in re.findall(r'\]\(([^)]+)\)',(D/'README.md').read_text('utf8')):
        ensure((D/link).is_file(),link)
    file=D/'SHA256SUMS'
    payload=''.join(sha(p)+'  '+p.name+'\n' for p in sorted(D.iterdir()) if p.is_file() and p!=file)
    if sys.argv[1:]==['--seal']:
        ensure(not file.exists(),'sealed')
        file.write_bytes(payload.encode())
    ensure(file.read_bytes()==payload.encode(),'snapshot')
    print('PASS 12 tables,',cells,'cells in Word and PDF, 5 pages, links, results, SHA256')
if __name__=='__main__':verify()
