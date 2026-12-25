"""Paired GT comparison, fixed settings. Use --capture only to acquire new 2 Hz traces."""
from contextlib import redirect_stdout
from pathlib import Path
import sys
import json
import csv
from zipfile import ZIP_DEFLATED, ZipFile

D = Path(__file__).resolve().parent
R = D.parent
W = D.parents[2]/'artifacts/runs/report_26_6_20'
OLD = W.parent/'report_26_6_17/D_bd6a53f7067b'
sys.path.insert(0,str(R/'muc_26_6_11'))
import paired as p
import score
from paired import check, read, sha

MODELS = ('demo', 'D_26n')


def save(name, rows):
    (D/name).write_bytes(score.text_csv(rows))


def inputs():
    lock = read(OLD/'done.json')
    check(sha(OLD/'inputs.json')==lock['inputs.json'],'prior inputs')
    m = read(OLD/'inputs.json')
    previous = p.inputs()
    for key in ('cases','driver','settings_sha','versions','inputs'):
        check(m[key]==previous[key],key)
    check(sha(score.__file__)==m['locked']['video_scoring'],'video scoring')
    for key in MODELS:
        model=m['models'][key]
        check(sha(model['path'])==model['sha'],key)
    check(m['models']['D_26n']['sha']==read(R/'muc_26_6_17_D/training.json')['onnx_sha256'],'D')
    return m,lock


def acquire(m, cases):
    W.mkdir(exist_ok=True,parents=True)
    p.cv2.setNumThreads(1)
    with (W/'engine.log').open('w',encoding='utf8') as log:
        for v,c in cases.items():
            for model in MODELS:
                with redirect_stdout(log):
                    x=p.clip(c,m['models'][model]['path'],False,11)
                p.save(W/model/(v+'.json'),x)
                print(model,v,len(x['diag']['alerts']),flush=True)
    inputs()


def main():
    meta, lock = inputs()
    cases = {k:c for k,c in meta['cases'].items() if c['role']=='gt'}
    if '--capture' in sys.argv:
        acquire(meta,cases)
    tables = {k:[] for k in ['video','clips','objects']}
    with ZipFile(D/'gt_traces.zip','w',ZIP_DEFLATED) as z:
        for hz,folder in [(8,OLD),(2,W)]:
            for model in MODELS:
                data={}
                for v,c in cases.items():
                    rel=f'{model}/{v}.json'
                    file=folder/rel
                    if hz==8:
                        check(sha(file)==lock[rel],rel)
                    z.write(file,f'{hz}/{rel}')
                    x=read(file)
                    cfg=x['result']['configuration']
                    check(cfg['model']==meta['models'][model]['path'] and not cfg['roi_crop_enabled']
                          and cfg['frame_skip']==24//hz-1 and cfg['device']=='cpu',rel)
                    check(x['result']['roi_sha256']==c['roi_sha'] and x['ort_calls']==10*hz,rel)
                    check([r['f'] for r in x['trace']]==list(range(1,241,24//hz)),rel)
                    x['result']['tracks']={int(k):t for k,t in x['result']['tracks'].items()}
                    data[v]=x
                row,clips,objs=score.gt_metrics(meta,'full',model,data,24//hz-1)
                check(row['tp']+row['fp']==row['alerts'],row)
                if hz==8 or model=='demo':
                    source=R/('muc_26_6_17_D' if hz==8 else 'muc_26_6_11')/'video.csv'
                    with source.open(encoding='utf-8-sig') as f:
                        old,=[r for r in csv.DictReader(f) if r['mode']=='full' and r['model']==model
                              and r.get('profile','skip11')=='skip11']
                    check(all(float(old[k])==row[k] for k in ('tp','fp','fn','tn','small_tp','max_s')),row)
                print(hz,model,row['tp'],row['fp'],row['fn'],row['f1'],row['small_tp'],row['max_s'])
                for name,records in [('video',[row]),('clips',clips),('objects',objs)]:
                    tables[name].extend(dict(hz=hz,**r) for r in records)
    for name,rows in tables.items():
        save(name+'.csv',rows)


if __name__=='__main__':
    main()
