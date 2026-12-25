"""Check the frozen diagnostic package and repeat the key calculations."""
from base64 import b64decode
from collections import Counter
import csv, re
from pathlib import Path
from audit import D, P, GT, ZipFile, check, read, sha256
from json import loads


def table(file):
    return list(csv.DictReader(file.read_text(encoding='utf-8-sig').splitlines()))


def main():
    for line in (D/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        digest, file = line.split('  ',1)
        check(sha256((D/file).read_bytes()).hexdigest()==digest, file)
    meta = read(P/'results.json')['inputs']
    for path in (GT, 'configs/bytetrack_custom.yaml','src/tracking/verifier.py',
                 'src/tracking/tracker.py','src/violation/checker.py'):
        check(sha256(Path(path).read_bytes()).hexdigest()==meta['inputs'][str(path).replace(chr(92),'/')],path)
    check(sha256(Path('configs/settings.yaml').read_bytes()).hexdigest()==meta['settings_sha'],'settings')
    for m in meta['models'].values():
        check(sha256(Path(m['path']).read_bytes()).hexdigest()==m['sha'],m['path'])
    cases, frames, byte = [table(D/name) for name in ('cases.csv','frames.csv','association.csv')]
    check([len(cases),len(frames),len(byte)]==[39,3120,880],'row counts')
    old = table(P/'objects.csv')
    for mode,model,expected in [('full','demo',[40,1,3,2]),('full','B_26n',[35,0,8,2]),
                                ('crop','demo',[40,1,3,2]),('crop','B_26n',[38,1,5,2])]:
        counts = Counter(r['result'] for r in old if (r['profile'],r['mode'],r['model'])==('skip2',mode,model))
        check([counts[x] for x in ['TP','FP','FN','TN']]==expected, counts)
    gates = Counter()
    with ZipFile(D/'states.zip') as archive, ZipFile(P/'traces.zip') as traces:
        check(len(archive.namelist())==24 and archive.testzip() is None,'states')
        for name in archive.namelist():
            states = loads(archive.read(name))
            tr = loads(traces.read(name))['trace']
            check(len(states)==len(tr)==80,name)
            for i,t in enumerate(tr):
                check(t['f']==1+3*i and t['t']==i/8,name)
                for a in t['tracks']:
                    if not a['coast']:
                        q = states[i][str(a['id'])]
                        check(round(q['seconds'],2)==a['sec'],name)
        for r in cases:
            if r['mode']!='full':
                continue
            steps = [v for v in frames if all(r[k]==v[k] for k in ['mode','model','ref'])]
            check(len(steps)==80,r)
            if r['result']=='FP':
                a, = [v for v in steps if v['alert']=='1']
                check(a['frame']=='73' and a['density']=='25' and a['ratio']=='0.748' and
                      a['mean']=='0.541748' and float(r['max_gt_iou'])==0,r)
            if r['result']!='FN':
                continue
            gates[r['model'],r['gate']]+=1
            assoc = Counter(v['stage'] for v in byte if v['model']==r['model'] and v['ref']==r['ref'])
            check(assoc['output']==int(r['byte']) and assoc['empty']==80-int(r['raw']),r)
            check(r['seen']==r['spatial']==r['added'] and r['moving']=='0',r)
            check(all(sum(float(v['raw_iou'])>=x for v in steps)==int(r['raw']) for x in (.2,.3,.5)),r)
            if r['gate']=='CONF':
                check(float(r['peak_ready_mean'])<.4 and int(r['ready'])>0,r)
            elif r['gate']=='DENSITY':
                check(r['best_density_after_3s']=='11' and float(r['seconds'])==3.625,r)
            else:
                check(float(r['seconds'])<3,r)
    check(gates=={('demo','TIME'):2,('demo','DENSITY'):1,('B_26n','TIME'):3,('B_26n','CONF'):3,
                  ('B_26n','NO_BOX_AT_030'):1,('B_26n','NO_ACCEPTED_SAMPLE'):1},gates)
    pairs = table(D/'valid_objects.csv')
    check(len({(r['size'],r['annotation']) for r in pairs})==len(pairs)==790,'pairs')
    for row in table(D/'paired_valid.csv'):
        c = Counter((v['demo'],v['B_26n']) for v in pairs if v['size']==row['size'] and v['small']==row['small'])
        check([c[x] for x in [('1','1'),('1','0'),('0','1'),('0','0')]]==
              [int(row[k]) for k in ('both','demo_only','B_only','neither')],c)
    page = (D/'doi_chieu.html').read_text(encoding='utf8')
    pictures = re.findall('data:image/png;base64,([^"]+)',page)
    check(len(pictures)==9 and page.count('<article ')==9 and page.count('<i title=')==33*4*80,'HTML')
    for s in pictures:
        png = b64decode(s,validate=True)
        check(png[:4]==bytes([137,80,78,71]) and int.from_bytes(png[16:20],'big')==246,'PNG')
    print('PASS 24 runs / 1920 steps, 11 FN, 1 full-frame FP, 790 paired labels, 9 HTML panels, hashes')


if __name__=='__main__':
    main()
