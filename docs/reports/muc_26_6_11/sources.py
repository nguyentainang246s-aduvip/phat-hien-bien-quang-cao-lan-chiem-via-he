"""Post-hoc sensitivity on estimated image sources using only v13 train and v14 valid."""
from pathlib import Path
from collections import defaultdict
import csv,json
from images import W,D,sha,read,sc
import yaml
def compute():
    p=yaml.safe_load((D.parent/'muc_26_3/protocol.yaml').read_bytes())
    mf=D.parent/'kiem_toan_v13_7/manifest.csv'
    sc.require(sha(mf)==p['dataset']['manifest_sha256'],'manifest')
    with mf.open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    train={sha(f) for f in Path('data/datasets/v13_clean/train/images').iterdir() if f.is_file()}
    sources=defaultdict(list)
    for r in rows:
        if r['split']=='train' and r['image_sha256'] in train:
            sources[r['source_id']].append(r['image_sha256'])
    valid={r['filename']:r for r in rows if r['split']=='valid' and r['action']=='keep'}
    meta=read(W/'inputs.json')
    gtfile=Path(meta['models']['B_26n']['path']).parent/'valid_gt.json'
    image_data=read(W/'images.json')
    sc.require(sha(gtfile)==image_data['gt_sha256'],'valid_gt')
    gt=read(gtfile)
    sc.require(len(valid)==len(gt['images'])==137 and all(str(im['source_id'])==valid[im['file_name']]['source_id'] for im in gt['images']),'source_id')
    omitted=[im for im in gt['images'] if str(im['source_id']) in sources]
    ignored={im['id'] for im in omitted}
    keep=[im for im in gt['images'] if im['id'] not in ignored]
    labels=[a for a in gt['annotations'] if a['image_id'] not in ignored]
    subset={**gt,'images':keep,'annotations':labels}
    summary=dict(v13_train_unique_sha=len(train),matched_train_rows=sum(map(len,sources.values())),
        exact_valid_hits=sum(r['image_sha256'] in train for r in valid.values()),
        excluded=len(ignored),excluded_groups=len({im['source_id'] for im in omitted}),
        kept=len(keep),groups=len({im['source_id'] for im in keep}),boxes=len(labels),
        small=sum(a['small'] for a in labels),negative=len(keep)-len({a['image_id'] for a in labels}))
    print(summary)
    details=[]
    for r in image_data['results']:
        k,size=r['model'],r['size']
        path=W/f'{k}_{size}.json'
        sc.require(sha(path)==r['predictions_sha256'],'predictions')
        ds=read(path)
        for metric,value in sc.metrics(gt,ds,p['metrics']).items():
            sc.require(value==r[metric],metric)
        new=sc.metrics(subset,[x for x in ds if x['image_id'] not in ignored],p['metrics'])
        print(k,size,new)
        details.append(dict(model=k,size=size,**new))
    return dict(summary=summary,results=details,excluded=[dict(id=im['id'],source_id=im['source_id'],
        train_example_sha=sources[str(im['source_id'])][0]) for im in omitted])
if __name__=='__main__':sc.write(D/'sensitivity.json',compute())
