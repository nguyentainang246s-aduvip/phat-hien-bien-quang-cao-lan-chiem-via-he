"""Verify archived tables and update a separate decision snapshot only at first build."""
import sys, csv, json, math, statistics, zipfile
from xml.etree import ElementTree as ET
from audit import D, sha, read, require, review
sys.path.insert(0,str(D.parent/'muc_26_3'))
import decision
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))
def val(x):
    return f'{float(x):.2f}'.replace('.',',')
def pct(x):
    return val(float(x)*100)
def check():
    m=read(D/'manifest.json')
    for name,digest in m['csv'].items():
        require(sha(D/name)==digest,name)
    runs={r['run']:r for r in rows(D/'runs.csv')}
    require(len(runs)==6 and all(r['status']=='VERIFIED' for r in runs.values()),'runs')
    a=rows(D/'valid_A.csv')
    b=rows(D/'valid_B.csv')
    require(len(a)==4 and len(b)==16 and all(r['passed']=='True' for r in a+b),'rows')
    require(b==rows(D.parent/'muc_26_6_3/ket_qua_B_20261222/valid_B.csv'),'original B')
    metrics={r['run']:r for r in a if r['backend']=='onnx'}
    t=read(D/'timing_320.json')
    c=read(D/'bootstrap_320_onnx.json')
    samples=read(D/'bootstrap_samples.json')
    require(c['left']=='A_ssdlite' and c['right']=='A_26n' and len(samples)==2000 and c['groups']==73,'resampling')
    names={'A_26n':'YOLO26n','A_ssdlite':'SSDLite'}
    expected=[[] for _ in range(5)]
    for k,name in names.items():
        r=metrics[k]
        run=runs[k]
        info=t['models'][k]
        require(run['onnx_sha256']==info['sha256'] and len(t['samples_ms'][k])==info['n']==137,k)
        require(all(float(r[h])==v for h,v in info['local'].items()) and all(v==0 for v in info['delta'].values()),'CPU vs export')
        vs=t['samples_ms'][k]
        require(statistics.median(vs)==info['median_ms'] and math.isclose(statistics.quantiles(vs,n=100,method='inclusive')[94],info['p95_ms']),'time')
        tp,fp,fn=[int(r[h]) for h in ('tp','fp','fn')]
        require(tp+fn==395 and math.isclose(2*tp/(2*tp+fp+fn),float(r['f1'])),'F1')
        expected[0].append([name,run['epoch'],run['best_epoch'],run['steps'],'ONNX FP32'])
        expected[1].append([name,*[pct(r[h]) for h in ('ap','ap50','precision','recall','f1')]])
        expected[2].append([name,r['tp'],r['fp'],r['fn'],r['small_tp']+'/89',r['negative_fp_images']+'/9'])
        expected[4].append([name,'137',val(info['median_ms']),val(info['p95_ms']),val(info['bytes']/1048576)])
    for h,label in [('ap','mAP50–95'),('small_recall','Recall biển nhỏ')]:
        ci=c['metrics'][h]
        diff=[row[c['left']][h]-row[c['right']][h] for row in samples]
        q=statistics.quantiles(diff,n=40,method='inclusive')
        left,right=[float(metrics[k][h]) for k in (c['left'],c['right'])]
        require(ci['valid_samples']==2000 and ci['delta']==left-right and
                all(math.isclose(x,y) for x,y in zip([q[0],q[-1]],ci['ci95'])),'CI')
        expected[3].append([label,pct(left),pct(right),pct(left-right),'['+pct(q[0])+' đến '+pct(q[-1])+']'])
    with zipfile.ZipFile(D/'Doi_chung_320.docx') as z:
        doc=ET.fromstring(z.read('word/document.xml'))
    tables=[[[ ''.join(v.text or '' for v in cell.iterfind('.//{*}t')) for cell in row.findall('{*}tc')]
            for row in tb.findall('{*}tr')[1:]] for tb in doc.findall('.//{*}tbl')]
    require(tables==expected,'Word table mismatch')
    import yaml
    protocol=D.parent/'muc_26_3/protocol.yaml'
    require(sha(protocol)==m['protocol'],'protocol')
    p=yaml.safe_load(protocol.read_bytes())
    x=read(D.parent/'muc_26_6_8/selection.json')
    x['scope']='development_snapshot_26.6.9'
    x['control_only']={'A_26n':'Đã đối chứng ảnh ở 320, chỉ dùng trong nhóm A.'}
    x['image_validation_320']={k:t['models'][k]['local'] for k in names}
    x['summaries']['A_ssdlite']=dict(status='unavailable',reason='Đã đo ảnh ở 320. Thiếu tích hợp, đánh giá video và đo Pi 4.',
        split='valid',integrated=False,six_clips_checked=False,valid_ap=float(metrics['A_ssdlite']['ap']),
        valid_small_recall=float(metrics['A_ssdlite']['small_recall']),pi_runs=[])
    x['selected_for_deployment']=decision.choose(p,x['summaries'])
    x['eligible']={k:decision.eligible(p,v) for k,v in x['summaries'].items()}
    require(x['selected_for_deployment'] is None and not any(x['eligible'].values()),'deployment')
    return x

if __name__=='__main__':
    x=check()
    lock=D/'SHA256SUMS'
    if sys.argv[1:]==['--seal'] and not lock.exists():
        (D/'selection.json').write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
        files=sorted(p for p in D.iterdir() if p.is_file())
        lock.write_text(''.join(sha(p)+'  '+p.name+'\n' for p in files),'utf8')
    require(x==read(D/'selection.json'),'decision')
    sums=lock.read_text('utf8').splitlines()
    for row in sums:
        digest,name=row.split('  ')
        require(sha(D/name)==digest,name)
    print('OK',len(sums),'files, 6 runs, 20 rows, B unchanged, 274 CPU predictions by image, 2000 draws, 5 Word tables, deployment=None')
