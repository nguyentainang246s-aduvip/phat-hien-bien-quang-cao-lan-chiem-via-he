"""Summarize the verified 26.6.17 run without changing its artifacts or labels."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / 'muc_26_6_5'))
import summarize

MODELS = ('demo', 'B_26n', 'D_26n')


def check(ok, label):
    if not ok:
        raise ValueError(label)


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (D/name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def video_tables(folder):
    obs, clips = (table(folder/name) for name in ['objects.csv', 'clips.csv'])
    all_rows, by_ref = [], {}
    for model in MODELS:
        objects = [r for r in obs if r['model'] == model]
        groups = [r for r in clips if r['model'] == model]
        check(len(groups) == len({r['video'] for r in groups}) == 6, model)
        for clip in groups:
            counts = Counter(r['result'].lower() for r in objects if r['video'] == clip['video'])
            check(all(counts[k] == int(clip[k]) for k in ['tp','fp','fn','tn']), clip)
        by_ref[model] = {r['ref']: r for r in objects if r['label'] != 'BACKGROUND'}
        check(len(by_ref[model]) == len([r for r in objects if r['label'] != 'BACKGROUND']) == 45, model)
        for subset, exclude in [('all', ()), ('exclude_2', ('videotesst2',)),
                                ('exclude_3', ('video_test3',)), ('exclude_2_3', ('videotesst2','video_test3'))]:
            kept = [r for r in objects if r['video'] not in exclude]
            c = Counter(r['result'] for r in kept)
            tp, fp, fn, tn = [c[k] for k in ('TP','FP','FN','TN')]
            small = [r for r in kept if r['small']=='True' and r['label']=='VIOLATION']
            f1 = 2*tp/(2*tp+fp+fn)
            row = dict(model=model, subset=subset, clips=len({r['video'] for r in kept}),
                       tp=tp, fp=fp, fn=fn, tn=tn, f1=f1,
                       small_tp=sum(r['result']=='TP' for r in small), small_gt=len(small))
            check(row['clips']==6-len(exclude), subset)
            if subset == 'all':
                original = next(r for r in table(folder/'video.csv') if r['model']==model)
                check(abs(f1-float(original['f1'])) < 1e-12 and int(original['small_tp'])==row['small_tp'], row)
            all_rows.append(row)
    for old in table(D.parent/'muc_26_6_18/sensitivity.csv'):
        new = next(r for r in all_rows if r['model']==old['model'] and r['subset']==old['subset'])
        check(all(str(v)==old[k] or (k=='f1' and abs(v-float(old[k]))<1e-12)
                  for k,v in new.items()), old)
    save('sensitivity.csv', all_rows)
    changes = []
    for key, base in by_ref['demo'].items():
        row = {k:base[k] for k in ['video','ref','description','label','small']}
        for model in MODELS:
            obj = by_ref[model][key]
            check(all(obj[k]==base[k] for k in ('video','label','small')), key)
            row[model] = obj['result']
            row[model+'_s'] = obj['alert_s']
        if len({row[m] for m in MODELS})>1 or len({row[m+'_s'] for m in MODELS})>1:
            changes.append(row)
    save('changes.csv', changes)


def scene(folder):
    signs = []
    for model in MODELS:
        trace = json.loads((folder/model/'S03.json').read_bytes())['trace']
        items = list(summarize.measure.targets('03'))
        for t in items:
            t.pop('original', None)
        events, _ = summarize.measure.measure('03', 'full', trace, items)
        check(len(events)==sum(t['alert'] for r in trace for t in r['tracks']), model)
        check(all(e['ref'] in {t['key'] for t in items} for e in events), events)
        for t in items:
            x = t['full']
            signs.append(dict(model=model, ref=t['key'], name=t['name'], steps=x['steps'],
                              raw=x['raw'], live=x['live'], coast=x['coast'], ids=json.dumps(x['ids']),
                              alert_frames=json.dumps(x['alerts'])))
    save('scene03.csv', signs)


def main(folder, archive):
    intake = json.loads((folder/'intake.json').read_bytes())
    with archive.open('rb') as f:
        check(hashlib.file_digest(f, 'sha256').hexdigest()==intake['zip_sha256'] and intake['status']=='PASS', archive)
    with ZipFile(archive) as z:
        run = json.loads(z.read('D_26n/run.json'))
        trained = json.loads(z.read('D_26n/trained.json'))
    check(trained['epochs']==intake['training']['epochs'], 'epochs')
    record = dict(archive=archive.name, bytes=archive.stat().st_size, gpu=run['environment']['gpu'],
                  batch=run['batch'], trained=trained, **intake)
    video_tables(folder)
    scene(folder)
    (D/'training.json').write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n', encoding='utf8')
    for name in ['images.csv', 'video.csv', 'objects.csv', 'clips.csv']:
        shutil.copyfile(folder/name, D/name)
    print('OK', archive.name, record['gpu'], record['batch'])


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
