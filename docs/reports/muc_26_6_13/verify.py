"""Independent consistency checks and local evidence integrity, no test inference."""
import re
from urllib.parse import unquote
from scan import D, R, OLD, MID, NEW, BASE, check, sha, rows, read, label, Path


def main():
    for line in (D/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        digest,name=line.split('  ',1)
        check(sha(D/name)==digest,name)
    records=rows(D/'inventory.csv')
    check(len(records)==5873,'inventory')
    for r in records:
        v,s,n=r['version'],r['split'],r['name']
        check(s in ['train','valid'] and sha(BASE/v/s/'images'/n)==r['sha'],n)
        check(sha(label(v,s,n))==r['label'],n)
    for r in rows(D/'split_stats.csv'):
        data=[a for a in records if a['version']==r['version'] and a['split']==r['split']]
        check(len(data)==int(r['images']) and r['repeats']==r['overflow']=='0',r)
        for k in ['boxes','lt16','lt16_at960','multi','negative']:
            check(sum(int(a[k]) for a in data)==int(r[k]),k)
        check(len({a['extended_group'] for a in data})==int(r['extended_group']),r)
    check(sum(int(a['images']) for a in rows(D/'removed.csv') if a['split']=='train' and a['action']!='keep')==1110,'removed')
    for s,expected in [('train',(3175,3200)),('valid',(377,395))]:
        sub=[r for r in rows(D/'label_delta.csv') if r['split']==s]
        for r in sub:
            for k in ['old','new']:
                check(int(r[k])==int(r['same'])+int(r['moved'])+int(r[k+'_unmatched']),r)
        check(tuple(sum(int(a[k]) for a in sub) for k in ('old','new'))==expected,s)
    for v,num in [(OLD,36),(MID,34),(NEW,0)]:
        links=[r for r in rows(D/'links.csv') if r['train']==v]
        check(len(links)==137 and sum(int(a['related'])>0 for a in links)==num and
              all(a['exact']=='0' for a in links),v)
        if v!=MID:
            check(sha(BASE/(v+'.zip'))==read(D/'archives.json')[v]['sha256'],v)
    per=rows(D/'per_image.csv')
    check(len(per)==274,'pairing')
    for r in rows(D/'sensitivity.csv'):
        subset=[x for x in per if x['size']==r['size'] and
                {'strict':x['risk']=='0','prior':x['known']=='0','related':x['risk']=='1','all':True}[r['subset']]]
        check(len(subset)==int(r['images']) and len({a['group'] for a in subset})==int(r['groups']),r)
        for key in ('boxes','small','demo_tp','demo_fp','demo_small','B_tp','B_fp','B_small'):
            check(sum(int(a[key]) for a in subset)==int(r[key]),key)
        for model in ['demo','B']:
            tp,fp=int(r[model+'_tp']),int(r[model+'_fp'])
            check(abs(200*tp/(tp+fp+int(r['boxes']))-float(r[model+'_f1']))<.00051,model)
        if r['subset']=='strict':
            check(float(r['lo_pp'])<0<float(r['delta_pp'])<float(r['hi_pp']),r)
    pairs=rows(D/'cross_pairs.csv')
    check(len(pairs)==6 and len({p['valid'] for p in pairs})==3 and
          all(p['train_kept']=='0' and p['valid_kept']=='1' for p in pairs),'pairs')
    urls=re.findall('<img [^>]*src="([^"]+)"',(D/'pairs.html').read_text(encoding='utf8'))
    check(len(urls)==12 and all((D/unquote(u)).is_file() for u in urls),'local photos')
    for link in re.findall(r'\]\(([^)]+)\)',(D/'README.md').read_text(encoding='utf8')):
        check((D/link).exists(),link)
    for m in read(R/'muc_26_6_11/results.json')['models'].values():
        check(sha(Path(m['path']))==m['sha'],'ONNX')
    print('PASS 5873 image-label pairs, 2 archive hashes, 1167 label comparisons, 8 sensitivity rows, 12 local photo links, ONNX hashes')


if __name__=='__main__':
    main()
