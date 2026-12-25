"""26.6.10. Reconcile A/B and measure descriptive sensitivity on locked development labels."""
import argparse, csv, hashlib, io, json, math, subprocess, sys, zipfile
from collections import Counter
from pathlib import Path
import yaml
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
P=D.parent/'muc_26_3'
C,V,H,T,E,A=[D.parent/f'muc_26_6_{n}' for n in range(4,10)]
sys.path.insert(0,str(P))
import decision

def ensure(test,msg):
    if not test: raise ValueError(msg)
def read(path): return json.loads(path.read_bytes())
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def csvdata(data):
    f=io.StringIO()
    writer=csv.DictWriter(f,list(data[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    return f.getvalue().encode('utf-8-sig')
def js(x):return (json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def score(lines):
    c=Counter(z['result'] for z in lines)
    tp,fp,fn,tn=[c[k] for k in ('TP','FP','FN','TN')]
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp),recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn))
def match(a,b,label):
    for key,x in a.items():
        ensure(math.isclose(float(b[key]),x,rel_tol=0,abs_tol=1e-12),(key,label))

def compile_data(archives=None):
    files=read(E/'sources.json')
    for folder in (E,A):
        for line in (folder/'SHA256SUMS').read_text('utf8').splitlines():
            digest,name=line.split('  ')
            files[(folder/name).relative_to(ROOT).as_posix()]=digest
    for path in (P/'protocol.yaml',P/'decision.py',ROOT/'configs/settings.yaml'):
        files.setdefault(path.relative_to(ROOT).as_posix(),sha(path))
    for path,digest in files.items():
        ensure(sha(ROOT/path)==digest,path)
    p=yaml.safe_load((P/'protocol.yaml').read_bytes())
    manifest=read(A/'manifest.json')
    ensure(manifest['protocol']==sha(P/'protocol.yaml') and manifest['dataset']==p['dataset']['sha256'],'lock')
    runs=rows(A/'runs.csv')
    ids=[r['id'] for r in p['runs']]
    keys=[k for k in ids if k.startswith('B_')]
    ensure([r['run'] for r in runs]==ids and len(keys)==4,'order')
    evidence=read(E/'evidence.json')['models']
    time=read(A/'timing_320.json')['models']
    sources={s['run']:s for s in manifest['states']}
    for row in runs:
        k=row['run']
        s=sources[k]
        ensure(row['status']=='VERIFIED' and row['gpu']=='Tesla T4' and int(row['batch'])==8,k)
        ensure(int(row['epoch'])-int(row['best_epoch'])==p['train']['patience'],k)
        ensure(row['onnx_sha256']==s['onnx_sha256']!=sha(ROOT/'models/best.onnx'),k)
        if k in keys:
            train=evidence[k]['train']
            for x,y in [('epochs','epoch'),('best','best_epoch'),('steps','steps'),('best_sha256','best_sha256'),
                        ('metrics_sha256','metrics_sha256'),('onnx_sha256','onnx_sha256')]:
                ensure(train[x]==row[y],(k,x))
        else:
            ensure(s['onnx_sha256']==time[k]['sha256'],k)
        if archives:
            arc=manifest['archives'][k]
            path=archives/arc['file']
            ensure(sha(path)==arc['sha256'],path)
            with zipfile.ZipFile(path) as z:
                raw=z.read(next(n for n in z.namelist() if n.endswith('/run.json')))
                ensure(hashlib.sha256(raw).hexdigest()==s['run_sha256'],k)
                packages=set(json.loads(raw)['environment']['packages'])
                for lib in ('torch','torchvision','ultralytics','onnxruntime'):
                    key=lib if lib!='onnxruntime' else 'onnxruntime_reference'
                    ensure(lib+'=='+p['runtime'][key] in packages,(k,lib))
    data=rows(A/'valid_A.csv')+rows(A/'valid_B.csv')
    pairs={(r['run'],int(r['size']),r['backend']):r for r in data}
    ensure(len(data)==len(pairs)==20,'PT-ONNX')
    images=[]
    for spec in p['runs']:
        k=spec['id']
        for size in spec['eval']:
            pt,onnx=[pairs[k,size,b] for b in ('pt','onnx')]
            local=evidence[k]['images'][str(size)] if k in keys else time[k]['local']
            da,dr=[abs(float(pt[h])-float(onnx[h])) for h in ('ap','small_recall')]
            ensure(da<=p['export']['max_abs_delta_ap'] and dr<=p['export']['max_abs_delta_small_recall'],k)
            for r in [pt,onnx,local]:
                u,v,w=[int(r[j]) for j in ('tp','fp','fn')]
                ensure(u+w==395 and int(r['small_gt'])==89 and int(r['negative_images'])==9,k)
                match(dict(precision=u/(u+v),recall=u/395,f1=2*u/(2*u+v+w),small_recall=int(r['small_tp'])/89),r,k)
            for h in ('tp','fp','fn','small_tp','negative_fp_images'):
                ensure(int(onnx[h])==int(local[h]),(k,size,h))
            diff={h:float(local[h])-float(onnx[h]) for h in ('ap','ap50')}
            ensure(all(round(float(local[h])*100,2)==round(float(onnx[h])*100,2) for h in diff),k)
            images.append(dict(run=k,train_size=spec['size'],size=size,**{h:onnx[h] for h in
                ('ap','ap50','precision','recall','f1','tp','fp','fn','small_tp','small_gt','small_recall','negative_fp_images')},
                abs_pt_onnx_ap=da,abs_pt_onnx_small_recall=dr,cpu_minus_export_ap=diff['ap'],
                cpu_minus_export_ap50=diff['ap50'],onnx_sha256=sources[k]['onnx_sha256']))
    details=rows(V/'objects.csv')
    clips=['video_test','videotesst2','video_test3','videotest4','videotest5','videotest6']
    ensure(set(clips)=={r['video'] for r in details},'clips')
    configurations={}
    alerts=[]
    for k in keys:
        for mode in ['full','crop']:
            sub=[r for r in details if r['model']==k and r['mode']==mode]
            configurations[k,mode]=sub
            scored=score(sub)
            old=evidence[k]['video'][mode]
            match(scored,old,(k,mode))
            ensure(scored['tp']+scored['fn']==43 and scored['tn']==2 and old['unmatched_tn']=='1',k)
            for row in rows(V/'per_clip.csv'):
                if row['model']==k and row['mode']==mode:
                    match(score([s for s in sub if s['video']==row['video']]),row,k)
            alerts.append(dict(run=k,mode=mode,**scored,**{t:old[t] for t in
                ('small_tp','small_n','median_s','max_s','size640','size960')},inside_hit=evidence[k]['regression'][mode]['inside_hit'],
                truck_boxes=evidence[k]['truck'][mode]['truck_boxes'],truck_confirmed=evidence[k]['truck'][mode]['truck_confirmed']))
    signs=[]
    for r in configurations[keys[0],'full']:
        if r['label']!='VIOLATION':continue
        item={x:r[x] for x in ('ref','video','description','short_at640')}
        for (k,mode),sub in configurations.items():
            obs=[v for v in sub if v['ref']==r['ref']]
            ensure(len(obs)==1 and obs[0]['result'] in ('TP','FN') and obs[0]['video']==r['video'],r['ref'])
            item[k+'_'+mode]=obs[0]['result']
        item['misses']=sum(v=='FN' for v in item.values())
        signs.append(item)
    ensure(len(signs)==43 and sum(r['misses'] for r in signs)==55,'signs')
    change=[]
    for k in keys:
        def changed(start,end):
            return ' '.join(sorted(r['ref'] for r in signs if r[k+'_full']==start and r[k+'_crop']==end))
        change.append(dict(run=k,recovered=changed('FN','TP'),lost=changed('TP','FN'),
                           fp_full=' '.join(r['ref'] for r in configurations[k,'full'] if r['result']=='FP'),
                           fp_crop=' '.join(r['ref'] for r in configurations[k,'crop'] if r['result']=='FP')))
    omitted=[]
    for clip in clips:
        scores={k:score([r for r in configurations[k,'full'] if r['video']!=clip]) for k in keys}
        top=max(v['f1'] for v in scores.values())
        for k,v in scores.items():
            omitted.append(dict(omitted=clip,run=k,**v,joint_or_solo_top=v['f1']==top))
    selection=read(A/'selection.json')
    summaries=selection['summaries']
    for k in keys:
        match({'video_f1':score(configurations[k,'full'])['f1']},summaries[k],k)
    ensure(decision.choose(p,summaries)==selection['selected_for_deployment']==None,'selection')
    ensure(all(not decision.eligible(p,s) for s in summaries.values()),'eligible')
    audit=dict(protocol=p['version'],demo_sha256=sha(ROOT/'models/best.onnx'),runs=runs,images=images,
               video=alerts,changes=change,always_missed=[r['ref'] for r in signs if r['misses']==8],
               primary_omissions=omitted,selection=selection['selected_for_deployment'],host_a=time,
               group_a_ci=read(A/'bootstrap_320_onnx.json')['metrics'],group_b_ci=rows(C/'ci95_B.csv'),
               cpu={k:{t:evidence[k][t] for t in ('detector','pipeline','startup_ms')} for k in keys})
    return {'summary.json':js(audit),'sources.json':js(files),'images.csv':csvdata(images),'alerts.csv':csvdata(alerts),
            'signs.csv':csvdata(signs),'roi_changes.csv':csvdata(change),'omit_one_clip.csv':csvdata(omitted)}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--build',action='store_true')
    parser.add_argument('--archives',type=Path)
    args=parser.parse_args()
    out=compile_data(args.archives)
    for name,blob in out.items():
        if args.build:(D/name).write_bytes(blob)
        else:ensure((D/name).read_bytes()==blob,name)
    print('PASS',len(json.loads(out['sources.json'])),'sources, 6 runs, 10 PT/ONNX pairs, 8 configurations, 43 positives, 24 omission scores, deployment=None')
    if args.archives:print('PASS 6 ZIP hashes and declared training versions')
