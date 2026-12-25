"""Audit seven stress scenes independently of GT v1.1. Use the 13.5 frozen matching rule."""
from collections import Counter
from pathlib import Path
import csv
import json
from zipfile import ZipFile, ZIP_DEFLATED
from run19 import HERE, WORK, SCENES, MODELS, RATES, check, read, sha, measure, inputs


def table(name, rows):
    with (HERE/(name+'.csv')).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
                             for k,v in row.items()})


def targets(scene):
    items = list(measure.targets(scene[1:]))
    for t in items:
        t.pop('original', None)
    return items


def truck_region(f, box):
    # Manually inspected S03 only. Never extrapolate these gates to new vehicles.
    x, y, right, bottom = box[:4]
    if 1 <= f <= 52 and 630 < x < 670 and 475 < y < 520 and 740 < right < 780 and 580 < bottom < 630:
        return 'truck'
    if f == 169 and 1150 < x < 1180 and 480 < y < 520 and right >= 1270 and bottom > 640:
        return 'truck'
    if 94 <= f <= 133 and 850 < x < 880 and 465 < y < 485 and 925 < right < 950 and 490 < bottom < 520:
        return 'fragment'
    raise ValueError(('Review unassigned S03 box', f, box))


def truck(head, trace, items):
    boxes = {t['key']: t['box'] for t in items}
    rows, candidates = [], []
    for frame in trace:
        f = frame['f']
        layers = Counter()
        sign = []
        for layer in ('raw','byte','tracks'):
            for item in frame[layer]:
                tr = layer == 'tracks'
                b = item['b'] if tr else item[:4]
                key, iou = measure.allocate(b, boxes)
                if key is None:
                    kind = truck_region(f, b)
                    level = ('held' if item['coast'] else 'live') if tr else layer
                    layers[kind+'_'+level] += 1
                    candidates.append(dict(**head, frame=f, time=frame['t'], region=kind, layer=level,
                                           box=b, score=item['c'] if tr else item[4 if layer=='raw' else 5],
                                           track=item['id'] if tr else int(item[4]) if layer=='byte' else '',
                                           spatial=item['spatial'] if tr else '', state=item['state'] if tr else '',
                                           alert=item['alert'] if tr else '', max_iou=round(iou,4)))
                elif tr and key == '03.1':
                    sign.append(item)
        check(len(sign)<=1,(head,f))
        t=sign[0] if sign else {}
        rows.append(dict(**head, frame=f, time=frame['t'], size=frame['size'],
                         status=('held' if t.get('coast') else 'live') if t else 'absent',
                         track=t.get('id'), state=t.get('state'), seconds=t.get('sec'), alert=t.get('alert',False),
                         **{kind+'_'+level:layers[kind+'_'+level] for kind in ('truck','fragment')
                            for level in ('raw','byte','live','held')}))
    live = [r for r in rows if r['status']=='live']
    before = max((r for r in live if r['frame']<=85),key=lambda r:r['frame'])
    back = min((r for r in live if r['frame']>121),key=lambda r:r['frame'])
    gap = [r for r in rows if before['frame']<r['frame']<back['frame']]
    check(not any(r['status']=='live' for r in gap), head)
    confirmed = [r for r in live if r['frame']>=back['frame'] and r['state']=='CONFIRMED']
    summary = dict(**head, raw_truck_boxes=sum(r['truck_raw'] for r in rows),
                   raw_truck_frames=[r['frame'] for r in rows if r['truck_raw']],
                   byte_truck_steps=sum(bool(r['truck_byte']) for r in rows),
                   live_truck_steps=sum(bool(r['truck_live']) for r in rows),
                   held_truck_steps=sum(bool(r['truck_held']) for r in rows),
                   truck_alerts=sum(bool(r['alert']) for r in candidates if r['region']=='truck'),
                   fragment_live_steps=sum(bool(r['fragment_live']) for r in rows),
                   last_live=before['frame'], first_back=back['frame'], id_pre=before['track'], id_back=back['track'],
                   between_live_s=back['time']-before['time'], since_frame121_s=back['time']-5,
                   held=sum(r['status']=='held' for r in gap), absent=sum(r['status']=='absent' for r in gap),
                   state_back=back['state'], confirmed_after_s=confirmed[0]['time'] if confirmed else '',
                   alert_s=[r['time'] for r in rows if r['alert']])
    return summary, rows, candidates


def main():
    meta=read(WORK/'inputs.json')
    check(meta==inputs(),'input change')
    index=read(WORK/'index.json')
    check(len(index)==28,'trace files')
    signs, alerts, clips, vehicle, timeline, candidates, totals = [], [], [], [], [], [], []
    for hz, skip in RATES.items():
        for model in MODELS:
            head=dict(hz=hz,model=model)
            subset=[]
            for s in SCENES:
                name=f'{hz}/{model}/{s}.json'
                check(sha(WORK/name)==index[name],name)
                data=read(WORK/name)
                c=meta['cases'][s]
                frames=data['trace']
                check([f['f'] for f in frames]==list(range(1,c['frames']+1,skip+1)),name)
                items=targets(s)
                events, other=measure.measure(s[1:],'full',frames,items)
                groups={t['key']:t['group'] for t in items}
                check(sum(a['alert'] for f in frames for a in f['tracks'])==len(events),name)
                hits=Counter(e['ref'] for e in events)
                for e in events:
                    alerts.append(dict(**head,group=groups.get(e['ref'],'unmatched'),**e))
                for t in items:
                    x=t['full']
                    short=''
                    if 'box' in t:
                        left,top,right,bottom=t['box']
                        short=round(min(right-left,bottom-top)*640/c['width'],3)
                    row=dict(**head,scene=s,ref=t['key'],name=t['name'],group=t['group'],short640=short,
                             small=short!='' and short<16,**{k:x[k] for k in
                             ('steps','raw','byte','live','live50','coast','ids','switches','moving','spatial','max_sec')},
                             alerts=hits[t['key']],first_s=(x['alerts'][0]-1)/24 if x['alerts'] else '')
                    signs.append(row)
                    subset.append(row)
                clips.append(dict(**head,scene=s,video=c['video'],steps=len(frames),
                                  clahe=sum(bool(f['clahe']) for f in frames),
                                  size640=sum(f['size']==640 for f in frames),size960=sum(f['size']==960 for f in frames),
                                  inside=sum(g=='inside' for g in groups.values()),
                                  hit=sum(g=='inside' and hits[k]>0 for k,g in groups.items()),
                                  alerts=len(events),unmatched_alerts=hits['UNMATCHED'],unmatched_live_ids=len(other)))
                if s=='S03':
                    v, steps, boxes=truck(head,frames,items)
                    vehicle.append(v)
                    timeline.extend(steps)
                    candidates.extend(boxes)
            check(Counter(r['group'] for r in subset)==dict(inside=16,outside=7,review=5,moving=1),head)
            pos=[r for r in subset if r['group']=='inside']
            small=[r for r in pos if r['small']]
            ev=[r for r in alerts if r['hz']==hz and r['model']==model]
            totals.append(dict(**head,inside_hit=sum(bool(r['alerts']) for r in pos),
                               missed=[r['ref'] for r in pos if not r['alerts']],
                               small_hit=sum(bool(r['alerts']) for r in small),small_n=len(small),
                               live=sum(r['live'] for r in pos),steps=sum(r['steps'] for r in pos),
                               switches=sum(r['switches'] for r in pos),at_3s=sum(r['first_s']==3 for r in pos),
                               latest=max(r['first_s'] for r in pos if r['alerts']),
                               extras=sum(r['group']!='inside' for r in ev),
                               duplicates=sum(max(0,r['alerts']-1) for r in pos),alerts=len(ev)))
    for key, rows in dict(summary=totals,clips=clips,signs=signs,alerts=alerts,truck=vehicle,
                          truck_steps=timeline,truck_boxes=candidates).items():
        table(key, rows)
    with ZipFile(HERE/'traces.zip','w',compression=ZIP_DEFLATED) as z:
        for file in ['inputs.json','index.json',*index]:
            z.write(WORK/file,file)
    print('Verified 28 runs and',len(signs),'sign rows.')


if __name__=='__main__':
    main()
