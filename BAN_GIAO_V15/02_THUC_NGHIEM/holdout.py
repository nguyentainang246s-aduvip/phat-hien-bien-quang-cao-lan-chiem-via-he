"""Chấm lại 11 vết suy luận đã khóa. Có thể kiểm cả SHA-256 của video riêng."""
from video import E, C, Path, verify, read, sha, save, compute_metrics_from_ground_truth, csv, sys
from shapely.geometry import Polygon,box
from shapely.ops import unary_union

def main(out,videos=None):
    verify()
    g=E/'nguon/gt'
    ref=read(g/'summary.json')
    assert sha(C/'src/evaluation/scoring.py')==ref['scorer_sha256']
    def rows(file):
        with (g/file).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    scores={a['scene']:a for a in rows('scores.csv')}
    results=[]; geom=[]; seen=set()
    for source in rows('sources.csv'):
        code=source['scene']
        if videos:
            assert sha(videos/Path(source['video']).name)==source['sha256']
        assert source['sha256'] not in seen
        seen.add(source['sha256'])
        label=g/f"labels_{source['batch']}.json"
        path=g/f'{code}.json';roi=g/'roi'/path.name
        for f in (path,label):assert sha(f) in ref['inputs'].values(),f
        r=read(path)['result']; c=r['configuration']
        assert sha(roi)==source['roi_sha256']==r['roi_sha256']
        assert c['imgsz']==640 and c['frame_skip']==11 and c['enable_multiscale_confirm'] and c['roi_recheck_enabled'] and not c['roi_crop_enabled']
        assert c['confirm_seconds']==3 and c['overlap_threshold']==.30
        s=compute_metrics_from_ground_truth({code:r},str(label))
        d=dict(tp=s['true_positives'],fp=s['false_positives'],fn=s['false_negatives'],tn=s['true_negatives'])
        assert all(int(scores[code][k])==v for k,v in d.items())
        assert d['tp']+d['fp']==r['confirmed_count']
        raw=read(roi);polys=[Polygon(p) for p in raw['polygons']]
        mid=raw['resolution']['width']/2
        loc='multi' if len(polys)>1 else ('left' if polys[0].centroid.x < mid else 'right')
        results.append(dict(scene=code,batch=source['batch'],seconds=r['duration_sec'],roi_group=loc,**d))
        items={a['object_id']:a for a in read(label)['ground_truth_items'] if a['video_id']==code}
        for entry in s['item_evaluations']:
            if entry['row_type']!='ground_truth':continue
            it=items[entry['object_id']]
            if it['ground_truth_label']!='VIOLATION':continue
            b=box(*it['approx_box_xyxy'])
            coverage=max(p.intersection(b).area/b.area for p in polys)
            geom.append(dict(scene=code,id=entry['object_id'],fraction=coverage,group=sum(coverage>=x for x in [.3,.5,.8]),found=int(entry['eval_result']=='TP')))
    assert len(results)==11 and len(geom)==51 and sum(x['found'] for x in geom)==39
    bins=[]
    for i in range(4):
        samples=[x for x in geom if x['group']==i]
        bins.append(dict(group=i,gt=len(samples),tp=sum(x['found'] for x in samples)))
    out.mkdir(exist_ok=False,parents=True)
    save(out/'holdout.csv',results);save(out/'muc_do.csv',bins);save(out/'giao_gt.csv',geom)
    print('OK',len(seen),'videos',len(geom),'positive',bins)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None)