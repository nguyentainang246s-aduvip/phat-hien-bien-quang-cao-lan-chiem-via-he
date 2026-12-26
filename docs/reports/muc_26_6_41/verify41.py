"""Standard library. No inference, writing labels or downloading files."""
import csv
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
R=HERE.parent
DATA=ROOT/'data/datasets/v15_1_final'
GT=ROOT/'configs/ground_truth/v1.1/labels.json'
META=R/'muc_26_6_37/inputs.json'
SCORES=R/'muc_26_6_38/scores.csv'
REF=R/'muc_26_6_39/scores.csv'
FIT=R/'muc_26_6_29/group_b/audit.json'
MANIFEST=R/'muc_26_6_22_2/manifest.csv'
PINS=[META,GT,SCORES,REF,FIT,MANIFEST,R/'muc_26_6_39/inputs.json',
      R/'muc_13_4/anchors.json',R/'muc_13_5/references.json',R/'muc_26_6_22_2/SHA256SUMS']
# Visual review decisions, not automatic thresholds. Keep all group members together.
GROUPS={'video_test':('2445','test'),'videotesst2':('324','train'),'video_test3':('1936','train')}


def check(ok,where):
    if not ok:
        raise ValueError(where)


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(p):
    return json.loads(p.read_text('utf-8-sig'))


def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def csv_text(data):
    import io
    buf=io.StringIO()
    w=csv.DictWriter(buf,list(data[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    return buf.getvalue()


def audit():
    manifest=rows(MANIFEST)
    cases=read(META)['cases']
    gt=read(GT)
    frames=rows(HERE/'frames.csv')
    files=rows(HERE/'images.csv')
    stills=rows(HERE/'stills.csv')
    detail=rows(HERE/'detail.csv')
    near=rows(HERE/'nearest.csv')
    corners=rows(HERE/'geometry.csv')
    controls=rows(HERE/'controls.csv')
    regions=rows(HERE/'regions.csv')
    still_pairs=rows(HERE/'still_pairs.csv')
    check(len(manifest)==2069 and len(cases)==13 and len(frames)==3072,'coverage')
    check(len(set(t['sha'] for t in cases.values()))==13,'duplicate videos')
    check(len({r['id'] for r in files})==len(files),'duplicate keys')
    check([(r['id'],r['sha'],r['subset']) for r in files[:len(manifest)]]==
          [(r['file'],r['image_sha256'],r['subset']) for r in manifest],'v15 entries')
    db={r['file']:r for r in manifest}
    digests={r['pixels'] for r in files if r['subset']!='candidate'}
    exact=[(r['scene'],r['frame']) for r in frames if r['pixels'] in digests or r['mirror'] in digests]
    check(not exact,('pixel match',exact))
    check(not ({r['sha'] for r in files if r['subset']=='candidate'} &
               {r['image_sha256'] for r in manifest}),'file match')
    check(len(near)==len(files)*13 and {(r['scene'],r['id']) for r in near}==
          {(s,r['id']) for s in cases for r in files},'pair coverage')
    check(len(controls)==39 and all(int(r['inliers'])<=5 if r['control']=='other'
          else int(r['inliers'])>=100 and int(r['flip'])==1 for r in controls),'control failure')
    check(len(regions)==1044 and len(set((r['scene'],r['object']) for r in regions))==87,'region coverage')
    check(len(stills)==14 and {r['scene'] for r in stills}==set(cases),'source coverage')
    check({r['alias'] for r in still_pairs}=={r['alias'] for r in stills},'still vs dataset')
    check(len(corners)==992 and len(detail)==51,'incomplete reviewer files')
    check(all(int(r['filename_match'])==0 for r in still_pairs),'inspect names again')
    check({(r['scene'],r['id']) for r in detail if r['reason']=='group'}==
          {(s,r['file']) for s,(g,split) in GROUPS.items() for r in manifest if r['group']==g
           and r['subset']==split},'linked families')
    check({r['scene'] for r in detail if int(r['inliers'])>=15}==set(GROUPS),'review strongest matches')
    inputs=read(R/'muc_26_6_39/inputs.json')
    check(sha(GT)==inputs[str(GT.relative_to(ROOT).as_posix())],'gt')
    model=read(FIT)['runs']['B_11n']
    check(model['status']=='ok' and model['hashes']['best.onnx']==inputs['models/best.onnx'],'model')
    summary=[]
    for s,c in cases.items():
        check([int(r['frame']) for r in frames if r['scene']==s]==list(range(1,c['frames']+1)),s)
        if c['role']=='gt':
            check(c['sha']==gt['video_sources'][s]['sha256'],s)
        hit=[r for r in near if r['scene']==s and r['id'] in db]
        info=GROUPS.get(s,('',''))
        summary.append(dict(scene=s,video=Path(c['video']).name,role=c['role'],frames=c['frames'],
                            min_dh=min(int(r['min_dh']) for r in hit),min_ph=min(int(r['min_ph']) for r in hit),
                            related_split=info[1],related_group=info[0],
                            risk='related_scene' if s in GROUPS else 'no_clear_match_found'))
    result=[]
    for ref in rows(REF):
        data=[r for r in rows(SCORES) if (r['mode'],r['hz'])==(ref['mode'],ref['hz'])]
        check(len(data)==45 and {r['object_id'] for r in data}=={r['object_id'] for r in gt['ground_truth_items']},'scores')
        for label,skip in [('all',set()),('exclude_train_links',{'videotesst2','video_test3'}),
                           ('exclude_all_links',set(GROUPS))]:
            subset=[r for r in data if r['video_id'] not in skip]
            counts=Counter(r['eval_result'] for r in subset)
            tp,fp,fn,tn=[counts[k] for k in ('TP','FP','FN','TN')]
            if not skip:
                check([tp,fp,fn,tn]==[int(ref[k]) for k in ('true_positives','false_positives',
                                                        'false_negatives','true_negatives')],'reference')
            result.append(dict(mode=ref['mode'],hz=ref['hz'],subset=label,videos=6-len(skip),
                               TP=tp,FP=fp,FN=fn,TN=tn,precision=round(tp/(tp+fp),6),
                               recall=round(tp/(tp+fn),6),f1=round(2*tp/(2*tp+fp+fn),6)))
    return {'scenes.csv':csv_text(summary),'sensitivity.csv':csv_text(result)}


def verify_local():
    manifest=rows(MANIFEST)
    check(sha(ROOT/'models/best.onnx')==read(FIT)['runs']['B_11n']['hashes']['best.onnx'],'ONNX')
    for c in read(META)['cases'].values():
        check(sha(ROOT/c['video'])==c['sha'],c['video'])
    for r in manifest:
        folder=DATA/r['subset']
        for p,key in [(folder/'images'/r['file'],'image_sha256'),
                      (folder/'labels'/Path(r['file']).with_suffix('.txt'),'label_sha256')]:
            check(sha(p)==r[key],p)
    for line in (R/'muc_26_6_22_2/SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        path=DATA.parent/name
        check(sha(path)==digest,name)
        if name.endswith('_fit.zip'):
            check(digest==read(FIT)['fit_sha256'],'training archive')
            with zipfile.ZipFile(path) as z:
                rotation=DATA/'train/rotation.csv'
                check(z.read('v15_1_final/train/rotation.csv')==rotation.read_bytes(),'rotation')
                scheduled={r[k] for r in rows(rotation) for k in ('odd','even')}
                check(scheduled=={r['file'] for r in manifest if r['subset']=='train'},'schedule')
                for r in manifest:
                    if r['subset']=='train':
                        check(hashlib.sha256(z.read('v15_1_final/train/images/'+r['file'])).hexdigest()
                              ==r['image_sha256'],r['file'])
    print('PASS local: 3 archives, train rotation + 1448 train members, 2069 images and labels, 13 videos, ONNX')


def recompute_distances():
    # Independent implementation, Python integers rather than NumPy.
    files={r['id']:(int(r['dhash']),int(r['phash'])) for r in rows(HERE/'images.csv')}
    frames={}
    for r in rows(HERE/'frames.csv'):
        frames.setdefault(r['scene'],[]).extend([(int(r['dhash']),int(r['phash'])),
                                                (int(r['dh_flip']),int(r['ph_flip']))])
    total=0
    for r in rows(HERE/'nearest.csv'):
        d,p=files[r['id']]
        a=frames[r['scene']]
        distances=[((d^x).bit_count(),(p^y).bit_count()) for x,y in a]
        total+=len(a)
        best=min(map(sum,distances))
        check(best==int(r['best']) and
              min(t[0] for t in distances)==int(r['min_dh']) and
              min(t[1] for t in distances)==int(r['min_ph']) and
              distances[2*(int(r['frame'])-1)+int(r['flip'])]==(int(r['dh']),int(r['ph'])) and
              int(r['dh'])+int(r['ph'])==best,(r['scene'],r['id']))
    print('PASS independent hash comparisons:',total)


def ledger():
    paths=PINS+sorted(HERE.glob('*.py'))+sorted(HERE.glob('*.csv'))+[HERE/'README.md']
    return ''.join(f'{sha(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in paths)


if __name__=='__main__':
    flags=set(sys.argv[1:])
    check(flags<={'--local','--build','--distances'},'unknown switch')
    for name,s in audit().items():
        if '--build' in flags:
            (HERE/name).write_text(s,encoding='utf8',newline='')
        check((HERE/name).read_text('utf8')==s,name)
    if '--local' in flags:
        verify_local()
    if '--distances' in flags:
        recompute_distances()
    if '--build' in flags:
        (HERE/'SHA256SUMS').write_text(ledger(),encoding='utf8',newline='')
    check((HERE/'SHA256SUMS').read_text('utf8')==ledger(),'ledger mismatch')
    print('PASS report: 13 videos, 3072 frames, 2069 v15 images, 14 closely related stills, 3 flagged scenes, 12 score rows')
