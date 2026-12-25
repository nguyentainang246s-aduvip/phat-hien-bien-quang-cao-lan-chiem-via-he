"""Audit stored observations. Run from repository root after probe.py or with states.zip."""
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
import csv, json, sys

D = Path(__file__).resolve().parent
P = D.parent / 'muc_26_6_11'
W = D.parents[2] / 'artifacts/runs/report_26_6_12'
GT = Path('configs/ground_truth/v1.1/labels.json')


def check(ok, info):
    if not ok:
        raise ValueError(info)


def read(path):
    return json.loads(path.read_bytes())


def save(name, rows):
    with (D/name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def iou(a, b):
    x = max(0, min(a[2], b[2])-max(a[0], b[0]))
    y = max(0, min(a[3], b[3])-max(a[1], b[1]))
    return x*y / ((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x*y)


def xyxy(row):
    x, y, w, h = row['bbox']
    return x, y, x+w, y+h


def paired_images(z, meta):
    # Same greedy per-image assignment as 26.4/scoring26.py, retaining matched IDs.
    src = Path(meta['models']['B_26n']['path']).parent/'valid_gt.json'
    ref = next(r for r in read(D.parent/'muc_26_6_9/manifest.json')['states'] if r['run']=='B_26n')
    check(sha256(src.read_bytes()).hexdigest()==ref['prediction_hashes']['valid_gt.json'], src)
    images = read(src)
    by_image = defaultdict(list)
    for a in images['annotations']:
        by_image[a['image_id']].append(a)
    results = []
    matches = []
    for size in (640, 960):
        found = {}
        for model in ('demo', 'B_26n'):
            matched = set()
            pred = defaultdict(list)
            for d in json.loads(z.read(f'{model}_{size}.json')):
                if d['score'] >= .25:
                    pred[d['image_id']].append(d)
            fp = 0
            for im in images['images']:
                pool = by_image[im['id']][:]
                for d in sorted(pred[im['id']], key=lambda x: -x['score'])[:300]:
                    overlap = [iou(xyxy(d), xyxy(a)) for a in pool]
                    if overlap and max(overlap) >= .50:
                        matched.add(pool.pop(overlap.index(max(overlap)))['id'])
                    else:
                        fp += 1
            found[model] = matched
            old = next(r for r in csv.DictReader((P/'images.csv').read_text(encoding='utf-8-sig').splitlines())
                       if r['model']==model and int(r['size'])==size)
            check(len(matched)==int(old['tp']) and fp==int(old['fp']), old)
        for small in (True, False):
            ids = set()
            for a in images['annotations']:
                if a['small']==small:
                    k = a['id']
                    ids.add(k)
                    matches.append(dict(size=size, image=a['image_id'], annotation=k, small=small,
                                        demo=int(k in found['demo']), B_26n=int(k in found['B_26n'])))
            a, b = (ids & v for v in found.values())
            results.append(dict(size=size, small=small, total=len(ids), both=len(a & b),
                                demo_only=len(a-b), B_only=len(b-a), neither=len(ids-a-b)))
    save('paired_valid.csv', results)
    save('valid_objects.csv', matches)


def analyze(row, trace, states, gt):
    tid = row['track']
    anchors = [o['approx_box_xyxy'] for o in gt.values() if o['video_id']==row['video']]
    extra = row['result']=='FP'
    if extra:
        box, = [a['b'] for t in trace for a in t['tracks'] if str(a['id'])==tid and a['alert']]
    else:
        box = gt[row['ref']]['approx_box_xyxy']
    key = {k:row[k] for k in ('mode','model','video','ref','result','track')}
    lines = []
    for t, state in zip(trace, states, strict=True):
        raw = [a[4] for a in t['raw'] if iou(a,box)>=.30]
        byte = [a[5] for a in t['byte'] if iou(a,box)>=.30]
        a = next((x for x in t['tracks'] if str(x['id'])==tid), None)
        q = state.get(tid, {})
        seen = bool(a and not a['coast'])
        added = seen and q['added']
        if added:
            check(q['ready']==(q['seconds']+1e-9>=3 and q['density']>=19), (row,t['f']))
        lines.append(dict(**key, frame=t['f'], t=t['t'], size=t['size'],
              raw_max=max(raw,default=''), byte_max=max(byte,default=''),
              raw_iou=max((iou(b,box) for b in t['raw']),default=0),
              seen=int(seen), coast=int(bool(a and a['coast'])),
              spatial=int(seen and a['spatial']), moving=int(seen and a['moving']),
              added=int(added), seconds=round(q['seconds'],6) if added else '',
              density=q['density'] if added else '', mean=q['mean'] if added else '',
              ready=int(added and q['ready']), reason=q.get('reason','') if seen else '',
              alert=int(bool(a and a['alert'])), ratio=a['ratio'] if seen else ''))
    real = [v for v in lines if v['added']]
    long = [v for v in real if v['seconds']>=3]
    ready = [v for v in long if v['ready']]
    alert = [v for v in lines if v['alert']]
    raw = [v['raw_max'] for v in lines if v['raw_max']!='']
    check(bool(alert)==(row['result'] in ('TP','FP')), key)
    if alert:
        check(len(alert)==1 and alert[0]['t']==float(row['alert_s']), key)
        cause = 'EXTRA' if extra else 'OK'
    elif not real:
        cause = 'NO_BOX_AT_030' if not raw else 'NO_ACCEPTED_SAMPLE'
    elif not long:
        cause = 'TIME'
    elif not ready:
        cause = 'DENSITY'
    elif all(v['reason'].startswith('CONF ') and v['mean']<.4 for v in ready):
        cause = 'CONF'
    else:
        raise ValueError(key)
    brief = dict(**key, gate=cause, raw=len(raw), raw_ge20=sum(c>=.2 for c in raw),
        raw_peak=round(max(raw),5) if raw else '', raw_best_iou=round(max(v['raw_iou'] for v in lines),4),
        byte=sum(v['byte_max']!='' for v in lines), seen=sum(v['seen'] for v in lines),
        spatial=sum(v['spatial'] for v in lines), moving=sum(v['moving'] for v in lines),
        added=len(real), seconds=max((v['seconds'] for v in real),default=0),
        best_density_after_3s=max((v['density'] for v in long),default=''), ready=len(ready),
        peak_ready_mean=round(max(v['mean'] for v in ready),6) if ready else '',
        alert_s=row['alert_s'], box=' '.join(map(str,box)),
        max_gt_iou=max(iou(box,b) for b in anchors) if extra else '')
    return brief, lines


def main():
    hashes = dict(line.split('  ',1)[::-1] for line in (P/'SHA256SUMS').read_text().splitlines())
    for file in ('traces.zip','objects.csv','images.csv','results.json','paired.py'):
        check(sha256((P/file).read_bytes()).hexdigest()==hashes[file], file)
    meta = read(P/'results.json')
    gt = {o['object_id']:o for o in read(GT)['ground_truth_items']}
    rows = [r for r in csv.DictReader((P/'objects.csv').read_text(encoding='utf-8-sig').splitlines())
            if r['profile']=='skip2']
    targets = {r['ref'] for r in rows if r['result']=='FN'}
    groups = sorted({'skip2/{mode}/{model}/{video}.json'.format(**r) for r in rows})
    check(len(groups)==24 and len(gt)==45, 'inputs')
    if '--pack' in sys.argv:
        with ZipFile(D/'states.zip','w',ZIP_DEFLATED) as out:
            for name in groups:
                out.writestr(name,(W/name).read_bytes())
    summary, frames = [], []
    with ZipFile(P/'traces.zip') as z, ZipFile(D/'states.zip') as archive:
        paired_images(z, meta)
        for name in groups:
            trace = json.loads(z.read(name))['trace']
            states = json.loads(archive.read(name))
            check(len(trace)==len(states)==80, name)
            for t, s in zip(trace, states):
                for a in t['tracks']:
                    if not a['coast']:
                        v = s[str(a['id'])]
                        check(round(v['seconds'],2)==a['sec'], (name,t['f'],a))
            for r in rows:
                if name=='skip2/{mode}/{model}/{video}.json'.format(**r) and (
                        r['ref'] in targets or r['result']=='FP'):
                    item, lines = analyze(r,trace,states,gt)
                    summary.append(item)
                    frames.extend(lines)
    check(len(summary)==39 and len(frames)==3120, len(summary))
    save('cases.csv', summary)
    save('frames.csv', frames)
    print('Verified 24 traces, 1920 steps, 39 comparisons, 790 paired image observations')


if __name__=='__main__':
    main()
