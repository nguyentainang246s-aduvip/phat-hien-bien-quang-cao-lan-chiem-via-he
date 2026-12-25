"""Independent checks of the 26.6.19 snapshot. Python standard library only."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from zipfile import ZipFile
import csv
import json
import sys

D = Path(__file__).resolve().parent
W = D.parents[2]/'artifacts/runs/report_26_6_19'


def check(ok, label):
    if not ok:
        raise ValueError(str(label))


def rows(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main(local):
    for line in (D/'SHA256SUMS').read_text('utf8').splitlines():
        h, file = line.split('  ',1)
        check(digest(D/file)==h, file)
    summaries, clips, signs, alerts = map(rows, ('summary','clips','signs','alerts'))
    check((len(summaries),len(clips),len(signs),len(alerts))==(4,28,116,63),'coverage')
    events = Counter()
    total = 0
    if local:
        js = (W/'data.js').read_text('utf8')
        ui = json.loads(js.removeprefix('const scenes=').strip().removesuffix(';'))
    with ZipFile(D/'traces.zip') as z:
        meta = json.loads(z.read('inputs.json'))
        index = json.loads(z.read('index.json'))
        check(len(index)==28 and len(z.namelist())==30 and z.testzip() is None,'archive')
        check(meta['capture']==digest(D/'run19.py'),'runner')
        if local:
            for m in meta['models'].values():
                check(digest(Path(m['path']))==m['sha'],'model')
            check(digest(Path('configs/settings.yaml'))==meta['settings'],'settings')
            for c in meta['cases'].values():
                check(digest(Path(c['video']))==c['sha'] and digest(Path(c['roi']))==c['roi_sha'],'source')
        for row in summaries:
            hz,model = row['hz'],row['model']
            def same(r):
                return (r['hz'],r['model'])==(hz,model)
            selected = list(filter(same, signs))
            pos = [r for r in selected if r['group']=='inside']
            check(Counter(r['group'] for r in selected)==dict(inside=16,outside=7,moving=1,review=5), row)
            check(len(set(r['ref'] for r in selected))==29,row)
            check(sum(int(r['live']) for r in pos)==int(row['live']), row)
            check(sum(int(r['steps']) for r in pos)==int(row['steps']),row)
            check(sum(int(r['switches']) for r in pos)==int(row['switches'])==0,row)
            missing = [r['ref'] for r in pos if r['alerts']=='0']
            check(missing==json.loads(row['missed']) and 16-len(missing)==int(row['inside_hit']),row)
            check(sum(float(r['short640'])<16 and int(r['alerts'])>0 for r in pos)==int(row['small_hit']),row)
            check(sum(r['first_s']=='3.0' for r in pos)==int(row['at_3s']),row)
            check(max(float(r['first_s'] or 0) for r in pos)==float(row['latest']),row)
            for scene in meta['cases']:
                name=f'{hz}/{model}/{scene}.json'
                blob=z.read(name)
                check(sha256(blob).hexdigest()==index[name],name)
                run=json.loads(blob)
                config=run['result']['configuration']
                check(config['model']==meta['models'][model]['path'] and not config['roi_crop_enabled']
                      and config['frame_skip']==24//int(hz)-1 and config['device']=='cpu',name)
                length=meta['cases'][scene]['frames']
                frames=run['trace']
                total+=len(frames)
                check([r['f'] for r in frames]==list(range(1,length+1,24//int(hz))),name)
                clip,=[r for r in clips if same(r) and r['scene']==scene]
                check(sum(r['size']==960 for r in frames)==int(clip['size960']),name)
                check(sum(r['clahe'] for r in frames)==int(clip['clahe']),name)
                for i,r in enumerate(frames):
                    check(r['t']==(r['f']-1)/24 and r['crop'] is None and r['size'] in (640,960), name)
                    if local:
                        page=ui[scene]['frames'][hz][model][i]
                        check(page=={k:r[k] for k in ('f','t','size','tracks','raw','clahe')},name)
                        if hz=='8' and model=='demo':
                            jpeg=W/'frames'/scene/(str(r['f'])+'.jpg')
                            check(jpeg.read_bytes()[-2:]==b'\xff\xd9',jpeg)
                    for a in r['tracks']:
                        if a['alert']:
                            check(not a['coast'] and a['state']=='CONFIRMED',name)
                            events[hz,model,scene[1:],r['f'],a['id'],tuple(a['b'])]+=1
            for r in selected:
                ev=[e for e in alerts if same(e) and e['ref']==r['ref']]
                check(len(ev)==int(r['alerts'])<=1 and (not ev or ev[0]['time']==r['first_s']),r)
            steps = list(filter(same,rows('truck_steps')))
            car,=filter(same,rows('truck'))
            check(len(steps)==int(hz)*10,car)
            check(sum(int(r['truck_raw']) for r in steps)==int(car['raw_truck_boxes']),car)
            check(sum(int(r['truck_live']) for r in steps)==int(car['live_truck_steps']),car)
            live=[r for r in steps if r['status']=='live']
            before=max(int(r['frame']) for r in live if int(r['frame'])<=85)
            after=min(int(r['frame']) for r in live if int(r['frame'])>121)
            check(before==int(car['last_live']) and after==int(car['first_back']),car)
            check({r['track'] for r in live}=={car['id_pre']}=={car['id_back']},car)
            check([float(r['time']) for r in live if r['alert']=='True']==json.loads(car['alert_s']),car)
    check(events==Counter((e['hz'],e['model'],e['scene'],int(e['frame']),int(e['track']),
                           tuple(json.loads(e['bbox']))) for e in alerts), 'events')
    check(all(e['group']=='inside' and float(e['iou'])>=.30 for e in alerts),'event allocation')
    gates=rows('gates2hz')
    check(len(gates)==40 and max(float(r['mean']) for r in gates if r['model']=='demo' and
          r['ready']=='True')==.39448,'S01')
    check([float(r['time']) for r in gates if r['alert']=='True']==[8.5],'S03')
    check(total==1360,total)
    print('PASS | 28 traces | 1360 inference steps | 116 target rows | 63 alerts | 40 probe steps',
          '| models, inputs, UI and 544 frames verified' if local else '| archive only')


if __name__=='__main__':
    main('--local' in sys.argv)
