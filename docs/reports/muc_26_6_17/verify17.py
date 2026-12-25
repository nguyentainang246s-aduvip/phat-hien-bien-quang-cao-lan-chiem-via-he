"""Read-only post-run checks against local data and previous per-object decisions."""
from pathlib import Path
import argparse
import csv
import json
from compare17 import DEST, HERE, PREV, freeze, sha, read, sc, subset, check
from intake import package


def rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def verify(out):
    locked=read(out/'done.json')
    for name,digest in locked.items():
        path=out/name
        check(path.resolve().is_relative_to(out.resolve()) and sha(path)==digest,name)
    meta,gt,paths,strict,metrics=freeze()
    from intake import yaml
    files=package()
    p=yaml.safe_load(files['protocol.yaml'])
    cfg=json.loads(files['inputs.json'])
    check(p['metrics']==metrics,'metric settings')
    check(sc.truth(Path('data/datasets/v14_final'),cfg['sources'],p)==gt,'D/valid GT')
    recorded=read(out/'inputs.json')
    if 'D_26n' in recorded['models']:
        archive=read(out/'intake.json')
        model=recorded['models']['D_26n']
        check(archive['status']=='PASS' and sha(model['path'])==archive['onnx_sha256']==model['sha'],'D model')
        meta['models']['D_26n']=model
    check(meta==recorded,'input drift')
    content=json.loads((out/'data.js').read_text(encoding='utf8').removeprefix('const bench=').strip().removesuffix(';'))
    result=read(out/'results.json')
    check(content['result']==result and sha(out/'index.html')==sha(HERE/'viewer.html'),'viewer data')
    check(len(content['images'])==137 and len(content['clips'])==7,'viewer')
    for im in content['images']:
        check((out/content['path']/im['name']).resolve()==Path(paths[im['name']]).resolve(),'viewer path')
    for key in result:
        table=rows(out/(key+'.csv'))
        check(len(table)==len(result[key]),key)
        for r,s in zip(table,result[key]):
            check(r=={k:'' if v is None else str(v) for k,v in s.items()},key)
    old=rows(PREV/'objects.csv')
    for k in meta['models']:
        for size in (640,960):
            pred=read(out/f'{k}_{size}.json')
            check(len(read(out/f'times_{size}.json')[k])==137,'latency')
            for group,(g,t) in [('strict101',subset(gt,pred,strict)),('valid137',(gt,pred))]:
                actual=sc.metrics(g,t,metrics)
                ref=next(x for x in result['images'] if x['model']==k and x['size']==size and x['group']==group)
                check(all(abs(ref[h]-v)<1e-9 for h,v in actual.items()),(k,size,group))
        for v,c in content['clips'].items():
            trace=read(out/k/(v+'.json'))['trace']
            check(trace==c['traces'][k] and [f['f'] for f in trace]==list(range(1,241,3)),v)
            for f in trace:
                check(f"frames/{v}/{f['f']}.jpg" in locked,v)
        items=[r for r in result['objects'] if r['model']==k]
        check(len({r['ref'] for r in items if r['label']=='VIOLATION'})==43,k)
        if k!='D_26n':
            before={(r['video'],r['ref'],r['result'],r['track']) for r in old
                    if r['model']==k and r['profile']=='skip2' and r['mode']=='full'}
            now={(r['video'],r['ref'],r['result'],str(r['track']) if r['track'] is not None else '') for r in items}
            check(before==now,(k,before^now))
    print('OK',list(meta['models']),len(locked),'hashes, 137/101 valid, 6 GT clips + S03, 560 frames, individual decisions')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path,nargs='?',default=DEST/'reference')
    verify(parser.parse_args().folder.resolve())
