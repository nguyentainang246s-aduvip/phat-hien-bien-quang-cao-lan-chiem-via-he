"""Kiểm tra độc lập bản lưu, bảng tổng hợp và từng cảnh báo."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import os

folder = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def csv_data(name):
    with (folder/name).open(encoding='utf-8-sig',newline='') as file:
        return list(csv.DictReader(file))

q=read(folder/'ket_qua.json')
old=read(Path('docs/reports/muc_13_4/ket_qua.json'))
summary=read(folder/'run_summary.json')
refs={x['key']:x for x in q['targets']}
g=Counter(t['group'] for t in refs.values())
assert g == dict(inside=16,outside=7,review=5,moving=1)
assert len(summary['inputs'])==7 and len(summary['runs'])==14
assert len([x for x in refs.values() if 'original' in x]) == 22
totals=Counter()
matched=0
for c in summary['inputs']:
    for name,col in [('video','sha'),('roi','roi_sha')]:
        assert hashlib.sha256(Path(c[name]).read_bytes()).hexdigest()==c[col]
    for m in 'AB':
        k = f"{c['scene']:02d}_{m}"
        rows=read(folder/'runs'/(k+'.json'))
        hist=old['runs'][k]
        assert [x['f'] for x in rows]==list(range(1,c['frames']+1,3))
        assert len(rows)==hist['matched_steps']==summary['runs'][k]['steps']
        assert all(x['crop']==hist['crop'] for x in rows)
        totals[m]+=len(rows)
        if os.environ.get('REFROI'):
            saved=read(Path(os.environ['REFROI'])/'repeat'/(k+'.json'))['observations']
            assert len(saved)==len(rows)
            for f,other in zip(rows,saved):
                for field in ('f','t','size','clahe','raw','byte','tracks'):
                    assert f[field]==other[field], (k,f['f'],field)
                matched+=1
        reported=[dict(frame=e['frame'], t=e['time'], id=e['track'], box=e['bbox']) for e in q['events']
                   if e['scene']+'_'+e['mode']==k]
        assert reported==hist['events']==summary['runs'][k]['events']
        for t in refs.values():
            if t['key'][:2]!=k[:2] or 'original' not in t:
                continue
            assert hist['anchors'][t['original']]=={name:t[m][name] for name in ('live','switches')}
assert totals==dict(A=544,B=544)
assert Counter(x['mode'] for x in q['events'])==dict(A=15,B=16)
assert len({(x['mode'],x['ref']) for x in q['events']})==31
assert all(refs[e['ref']]['group']=='inside' and e['iou']>=.5 for e in q['events'])
assert [t['key'] for t in refs.values() if t['group']=='inside' and not t['A']['alerts']]==['07.1']
assert len(q['unmatched_live'])==7 and sum(x['steps'] for x in q['unmatched_live'])==38
assert all(not x['alerts'] for x in q['unmatched_live'])
for k,f in [('07_A',79),('01_B',157)]:
    probe=q['probes'][k]
    assert not probe['baseline']['target_alerts']
    assert [e['frame'] for e in probe['simulation']['target_alerts']]==[f]
events=csv_data('canh_bao.csv')
assert events==[{k:str(v) for k,v in row.items()} for row in q['events']]
rows=csv_data('doi_chieu.csv')
assert len(rows)==len({(r['ref'],r['mode']) for r in rows})==58
for row in rows:
    t=refs[row['ref']]
    for k,v in t[row['mode']].items():
        if isinstance(v, (list, dict)):
            assert json.loads(row[k]) == v
        else:
            assert row[k]==('' if v is None else str(v))
md=(folder/'bao_cao.md').read_text(encoding='utf8')
assert all('| '+k+' |' in md for k in refs)
print('7 video / 14 runs /',totals,'/ groups',g)
print(len(rows),'CSV rows /',len(events),'events / 44 comparisons to 13.4 / 2 replay probes')
if matched:
    print(matched,'matching observations (13.3)')
