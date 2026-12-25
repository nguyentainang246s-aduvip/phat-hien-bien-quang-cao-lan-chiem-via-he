"""Verify cross-table invariants, archived inputs and links without accessing test data."""
from collections import Counter
from urllib.parse import unquote
from audit18 import D,REF,ROOT,DATA,MODELS,load,records,check,sha,json,GT,INVENTORY,digest

def run():
    s=load(D/'summary.json')
    scenes=records(D/'scenes.csv')
    sample=records(D/'sample.csv')
    boxes=records(D/'boxes.csv')
    check(len(scenes)==1173 and len(sample)==426 and len(boxes)==3640,'totals')
    check(len({r['name'] for r in scenes})==1173,'names')
    index={r['name']:r for r in records(INVENTORY) if r['version']=='v14_final'}
    for split,n,b,small,tiny,dense,extra,challenge in [('train',1030,3200,677,242,243,204,31),
            ('valid',137,395,89,32,29,18,2),('video',6,45,9,2,6,0,4)]:
        group=[r for r in scenes if r['split']==split]
        sig=[r for r in boxes if r['split']==split]
        check(len(group)==n and len(sig)==b and sum(float(r['short640'])<16 for r in sig)==small
              and sum(float(r['short960'])<16 for r in sig)==tiny,split)
        check(sum(r['review']=='dense' for r in group)==extra,split)
        heavy=[r for r in group if int(r['count'])>=5]
        check(len(heavy)==dense and all(r['angle'] for r in heavy),split)
        check(sum(r['angle']=='H' and r['context']=='W' and r['lighting'] in ('T','N') and int(r['nsmall'])>0
                  for r in heavy)==challenge,split)
        counts=Counter(b['name'] for b in sig)
        for j,r in enumerate(group,1):
            check(counts[r['name']]==int(r['count']) and int(r['index'])==j,r['name'])
            if split=='video':
                continue
            p=DATA/split
            rec=index[r['name']]
            check(sha(p/'images'/r['name'])==rec['sha'] and
                  sha(p/'labels'/(r['name'][:-4]+'.txt'))==rec['label'],r['name'])
        if split!='video':
            names=[r['name'] for r in group]
            check(names==sorted(names,key=lambda x:digest(('260618/'+split+'/'+x).encode())),split)
    check(s['train']['visual']['angle']=={'H':107,'M':37,'L':6},'view')
    check(s['valid']['visual']['angle']=={'H':33,'M':11,'L':4},'view')
    check(len(records(D/'lighting.csv'))==1440 and s['clahe']==dict(frames=1440,low=0,sampled=480,activated=0),'light')
    check(len(records(D/'similarity.csv'))==7002 and len(records(D/'local_pairs.csv'))==14004,'screen')
    meta=load(REF/'inputs.json')
    for v,c in meta['cases'].items():
        if c['role']=='gt':
            check(sha(ROOT/c['video'])==c['sha'],v)
    check(sha(GT)==meta['inputs']['configs/ground_truth/v1.1/labels.json'],'GT')
    for k in MODELS:
        check(sha(ROOT/meta['models'][k]['path'])==meta['models'][k]['sha'],k)
    det=records(D/'detector.csv')
    check(len(det)==1760,'detections')
    hits={}
    for r in det:
        frame_ids=list(map(int,r['frames'].split()))
        check(len(set(frame_ids))==int(r['hits'])==len(frame_ids) and
              all(1<=t<=238 and t%3==1 for t in frame_ids),r)
        if r['split']=='video':
            hits[r['ref'],r['model'],r['size']]=int(r['hits'])
    check((hits['V3_OBJ_16','demo','640'],hits['V3_OBJ_16','demo','960'])==(33,80),'video3')
    for r in records(D/'breakdown.csv'):
        if r['group']!='small':
            continue
        sub=[x for x in det if x['model']==r['model'] and x['size']==r['size'] and x['split']==r['split'] and x['small']=='1']
        check(sum(int(x['hits']) for x in sub)==int(r['hits']) and sum(int(x['steps']) for x in sub)==int(r['opportunities']),r)
    clips=records(REF/'clips.csv')
    for r in records(D/'sensitivity.csv'):
        omissions={'all':[], 'exclude_2':['videotesst2'],'exclude_3':['video_test3'],
                   'exclude_2_3':['videotesst2','video_test3']}[r['subset']]
        filtered=[q for q in clips if q['model']==r['model'] and q['video'] not in omissions]
        for k in ('tp','fp','fn','tn'):
            check(int(r[k])==sum(int(q[k]) for q in filtered),r)
    viewer=json.loads((D/'review_data.js').read_text().removeprefix('const audit=').strip().removesuffix(';'))
    check(len(viewer['sample'])==420 and len(viewer['clips'])==6 and len(viewer['signs'])==45,'viewer')
    paths=viewer['sample']+list(viewer['clips'].values())+[r for c in viewer['clips'].values() for r in c['pairs']]
    for item in paths:
        path=(D/unquote(item['url'])).resolve()
        check(path.is_relative_to(ROOT) and path.is_file() and len(item['boxes'])==item['count'],path)
    check(Counter(r['video'] for r in records(D/'review_pairs.csv') if r['flag']=='1')==
          {'videotesst2':2,'video_test3':2},'visual evidence')
    for path in (D/'SHA256SUMS').read_text(encoding='utf-8-sig').splitlines():
        h,name=path.split('  ',1)
        check(sha(D/name)==h,name)
    print('PASS | 1167 images | 6 videos | 3640 boxes | 420 reviewed images | 1920 video inferences |',len(paths),'viewer links')


if __name__=='__main__':
    run()
