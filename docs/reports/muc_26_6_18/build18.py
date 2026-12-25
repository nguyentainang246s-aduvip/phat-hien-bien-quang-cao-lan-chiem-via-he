"""Show possible scene reuse separately from the frozen score."""
from collections import Counter,defaultdict
from pathlib import Path
from urllib.parse import quote
import json
from audit18 import D,REF,REPORT,INVENTORY,MODELS,load,records,write,sha,check

FLAGS={'videotesst2':[937,296], 'video_test3':[640,848]}
WORDS={'videotesst2':'Biển Cơm cháo – Phở – Miến ngan cạnh Hoa tươi, tán cây và thứ tự các biển sát lề tương tự.',
       'video_test3':'Cụm Chăn ga gối đệm, Sofa giá rẻ, Nghỉ trọ và Sông Hồng có nhiều chi tiết tương tự. Góc và bố cục có thay đổi.'}


def sensitivity(videos):
    objs=records(REPORT/'objects.csv')
    out=[]
    for model in MODELS:
        for variant,omit in [('all',()),('exclude_2',('videotesst2',)),('exclude_3',('video_test3',)),('exclude_2_3',tuple(FLAGS))]:
            subset=[r for r in objs if r['model']==model and r['video'] not in omit and r['mode']=='full']
            counts=Counter(r['result'] for r in subset)
            tp,fp,fn=map(counts.__getitem__,('TP','FP','FN'))
            small=[r for r in subset if r['small']=='True' and r['label']=='VIOLATION']
            out.append(dict(model=model,subset=variant,clips=len(videos)-len(omit),tp=tp,fp=fp,fn=fn,tn=counts['TN'],
                            f1=2*tp/(2*tp+fp+fn),small_tp=sum(r['result']=='TP' for r in small),small_gt=len(small)))
    write('sensitivity.csv',out)


def build():
    meta=load(REF/'inputs.json')
    scenes=records(D/'scenes.csv')
    rows={(r['split'],int(r['index'])):r for r in scenes}
    videos=[r['name'] for r in scenes if r['split']=='video']
    sensitivity(videos)
    coords=defaultdict(list)
    for b in records(D/'boxes.csv'):
        coords[b['name']].append([float(b[k]) for k in ('x','y','x2','y2')])
    old={r['name']:r['sha'] for r in records(INVENTORY) if r['split']=='train' and r['version']=='v13_clean'}
    new={r['name']:r['sha'] for r in records(INVENTORY) if r['split']=='train' and r['version']=='v14_final'}
    def model(r):
        name=r['name']
        return dict(index=int(r['index']),split=r['split'],source=r['source'],name=name,
                    url='../../../data/datasets/v14_final/'+r['split']+'/images/'+quote(name),
                    angle=r['angle'],context=r['context'],light=r['lighting'],random=r['review']=='random',
                    count=int(r['count']),small=int(r['nsmall']),luma=float(r['luma']),boxes=coords[name],
                    challenge=bool(r['angle']=='H' and r['context']=='W' and r['lighting'] in ('N','T') and
                                   int(r['count'])>=5 and int(r['nsmall'])))
    sample=[model(r) for r in scenes if r['angle'] and r['split']!='video']
    local=records(D/'local_pairs.csv')
    ncc={(r['video'],r['name']):float(r['ncc']) for r in records(D/'similarity.csv')}
    points=defaultdict(list)
    for pt in records(D/'points.csv'):
        points[pt['video'],pt['split'],int(pt['index']),int(pt['flip'])].append([float(pt[x]) for x in ('vx','vy','u','v')])
    clips={}
    evidence=[]
    for v in videos:
        path='frames/'+v+'/1.jpg'
        check(sha(REF/path)==load(REF/'done.json')[path],path)
        clip=dict(url='../../../artifacts/runs/report_26_6_17/reference/'+path,
                  name=Path(meta['cases'][v]['video']).name,count=len(coords[v]),boxes=coords[v],
                  why=WORDS.get(v,''),pairs=[])
        ranked=sorted((r for r in local if r['video']==v),key=lambda r:(-int(r['inliers']),-float(r['area']),-int(r['matches'])))
        best={}
        for r in ranked:
            best.setdefault((r['split'],int(r['index'])),r)
        shortlist=[('train',j) for j in FLAGS.get(v,[])]
        for s in ('train','valid'):
            shortlist.extend([k for k in best if k[0]==s][:3])
        for key in dict.fromkeys(shortlist):
            s,i=key
            r=rows[key]
            t=best[key]
            flip=int(t['flip'])
            support=int(t['inliers'])
            pts=[[x,y,u*max(1,int(r['height'])/int(r['width'])),z*max(1,int(r['width'])/int(r['height']))]
                 for x,y,u,z in points[v,s,i,flip]]
            check(len(pts)==(support if support>=5 else 0),key)
            flag=s=='train' and i in FLAGS.get(v,[])
            if flag:
                check(old[r['name']]==new[r['name']],key)
            value=ncc[v,r['name']]
            clip['pairs'].append(dict(**model(r),flag=flag,points=pts,support=support,flip=flip,ncc=value))
            evidence.append(dict(video=v,split=s,index=i,name=r['name'],group=r['source'],flag=int(flag),
                                 inliers=support,flip=flip,ncc=value,notes=WORDS[v] if flag else ''))
        clips[v]=clip
    write('review_pairs.csv',evidence)
    det={(r['ref'],r['model'],int(r['size'])):r['hits'] for r in records(D/'detector.csv') if r['split']=='video'}
    diag={(r['ref'],r['model']):r for r in records(D/'diagnostics.csv')}
    signs=[]
    for ref,k in diag:
        if k!=MODELS[0]:
            continue
        values=[]
        for m in MODELS:
            item=diag[ref,m]
            values.extend([det[ref,m,640],det[ref,m,960],item['result']+(' · '+item['gate'] if item['result']=='FN' else '')])
        signs.append(dict(video=item['video'],ref=ref,side=float(item['short640']),values=values))
    out=dict(sample=sample,clips=clips,signs=signs)
    (D/'review_data.js').write_text('const audit='+json.dumps(out,separators=(',',':'))+';\n',encoding='utf8')
    print(len(sample),len(clips),len(signs))


if __name__=='__main__':
    build()
