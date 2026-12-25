"""Rescore GT v1.1 and the separate stress references. Keep clip IDs and both strides."""
from paired import D, ROOT, WORK, PREV, read, save, sha, check, inputs
from summarize import scores,counts,regression,LABEL_FILE
import csv,io,json,zipfile,hashlib,sys
from collections import Counter
from statistics import median
# Adapted from 26.6.5/summarize.py to accept both strides.
def gt_metrics(meta,mode,model,data,skip):
    clips={k:v["result"] for k,v in data.items()}
    gt={g["object_id"]:g for g in read(LABEL_FILE)["ground_truth_items"]}
    m=scores(clips)
    rows=m.pop("item_evaluations")
    per=[]
    prefix=dict(mode=mode,model=model)
    for name,clip in clips.items():
        cm=scores({name:clip})
        d=data[name]["diag"]
        per.append(dict(**prefix,video=name,**counts(cm),size640=d["tracker_imgsz_counts"].get("640",0),
                        size960=d["tracker_imgsz_counts"].get("960",0),cropped=d["roi_crop_count"],alerts=len(d["alerts"])))
    items=[]
    for r in rows:
        vid=r["video_id"]
        tid=r["matched_track_id"]
        c=meta["cases"][vid]
        d=data[vid]["diag"]
        hit=d["first_confirmed_frame"].get(str(tid))
        seconds=(hit-1)/c["fps"] if hit else None
        alarm=next(((a["frame"]-1)/c["fps"] for a in d["alerts"] if a["track_id"]==tid),None)
        small=side=None
        if r["object_id"] in gt:
            g=gt[r["object_id"]]
            check(g["appearance_time_range_sec"]==[0,10],g["object_id"])
            x,y,u,v=g["approx_box_xyxy"]
            side=min(u-x,v-y)*640/max(c["width"],c["height"])
            small=side<16
        check((hit is not None)==(r["eval_result"] in ("TP","FP")),r)
        items.append(dict(**prefix,video=vid,ref=r["object_id"],label=r["gt_label"],result=r["eval_result"],
                          track=tid,small=small,short_at640=side,confirmed_s=seconds,alert_s=alarm,
                          description=r["description"],status=r["system_status"],seen=r["total_detections"],
                          iou=r["spatial_iou"],confidence=r["avg_conf"],note=r["scoring_note"]))
    positive=[r for r in items if r["label"]=="VIOLATION"]
    small=[r for r in positive if r["small"]]
    times=[r["confirmed_s"] for r in positive if r["result"]=="TP"]
    sizes=Counter(str(t["size"]) for x in data.values() for t in x["trace"])
    check(len(positive)==43 and len(small)==9 and len(clips)==6 and len(gt)==45 and sum(sizes.values())==1440//(skip+1),"GT")
    check(all(sum(x[k] for x in per)==counts(m)[k] for k in ("tp","fp","fn","tn")),"totals")
    row=dict(**prefix,**counts(m),small_tp=sum(r["result"]=="TP" for r in small),small_n=len(small),
             small_matched=sum(r["track"] is not None for r in small),median_s=median(times) if times else None,
             min_s=min(times,default=None),max_s=max(times,default=None),
             size640=sizes["640"],size960=sizes["960"],cropped=sum(x["cropped"] for x in per),
             alerts=sum(x["alerts"] for x in per),unmatched_tn=m["unmatched_tn_count"])
    return row,per,items


def load_run(meta,tag):
    x=read(WORK/(tag+'.json'))
    stride,mode,k,v=tag.split('/')
    skip=11 if stride=='skip11' else 2
    result=x['result']
    result['tracks']={int(i):t for i,t in result['tracks'].items()}
    frames=x['trace']
    check([t['f'] for t in frames]==list(range(1,meta['cases'][v]['frames']+1,skip+1)),tag)
    check(x['ort_calls']==len(frames)==x['diag']['inference_count'],tag)
    check(all(t['size']==max(t['shape'][2:]) and t['shape'][:2]==[1,3] for t in frames),tag)
    check(all(not item['coast'] for t in frames for item in t['tracks'] if item['alert']),tag)
    check([dict(frame=f['f'],track_id=t['id'],box=t['b']) for f in frames for t in f['tracks'] if t['alert']]==x['diag']['alerts'],tag)
    cfg=result['configuration']
    check(x['tag']==tag and cfg['frame_skip']==skip and cfg['model']==meta['models'][k]['path'] and cfg['roi_crop_enabled']==(mode=='crop'),tag)
    return x

def group(meta,stride,mode,k,role):
    return {v:load_run(meta,f'{stride}/{mode}/{k}/{v}') for v,c in meta['cases'].items() if c['role']==role}

def preview():
    meta=read(WORK/'inputs.json')
    for stride in ('skip2','skip11','fixed640'):
        for mode in ('full','crop'):
            for k in meta['models']:
                try:
                    data=group(meta,stride,mode,k,'gt')
                    summary,per,items=gt_metrics(meta,mode,k,data,11 if stride=='skip11' else 2)
                    print(stride,mode,k,summary['tp'],summary['fp'],summary['fn'],summary['f1'],summary['size960'],
                          [r['ref'] for r in items if r['result'] in ('FN','FP')])
                    if stride!='fixed640':print(regression(mode,k,group(meta,stride,mode,k,'regression'))[0])
                except FileNotFoundError:continue
if __name__=='__main__' and '--preview' in sys.argv:preview()

def text_csv(rows):
    f=io.StringIO()
    writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
    writer.writeheader()
    for r in rows:
        writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})
    return f.getvalue().encode('utf-8-sig')

def aggregate():
    meta=read(WORK/'inputs.json')
    check(inputs()==meta,'inputs')
    idx=read(WORK/'index.json')
    fixed=read(WORK/'fixed.json')
    check(fixed['driver']==sha(D/'fixed.py'),'fixed driver')
    files={**idx['files'],**fixed['files']}
    check(len(files)==128,'number of clips')
    for tag,digest in files.items():
        check(sha(WORK/(tag+'.json'))==digest,tag)
    with zipfile.ZipFile(PREV/'traces.zip') as z:
        for tag in files:
            if tag.startswith('skip11/') and '/B_26n/' in tag:
                before=json.loads(z.read(tag.split('/',1)[1]+'.json'))
                current=read(WORK/(tag+'.json'))
                check(before['trace']==current['trace'] and before['diag']['alerts']==current['diag']['alerts'],tag)
    video,per,items,stress,signs,alerts,perf=[],[],[],[],[],[],[]
    for stride in ('skip2','skip11','fixed640'):
        for mode in ('full','crop'):
            for k in meta['models']:
                data=group(meta,stride,mode,k,'gt')
                summary,part,objs=gt_metrics(meta,mode,k,data,11 if stride=='skip11' else 2)
                video.append(dict(profile=stride,**summary))
                per.extend(dict(profile=stride,**r) for r in part)
                items.extend(dict(profile=stride,**r) for r in objs)
                for v,x in data.items():
                    lat=x['result']['latency_stats']
                    perf.append(dict(profile=stride,mode=mode,model=k,video=v,
                        steps=len(x['trace']),p50_ms=lat['inferred_frame_p50_ms'],p95_ms=lat['inferred_frame_p95_ms'],
                        first_ms=lat['warmup_frame_ms'],wall_s=x['diag']['wall_sec']))
                print(stride,mode,k,summary['tp'],summary['fp'],summary['fn'],summary['small_tp'],summary['size960'],flush=True)
                if stride=='fixed640':continue
                r,s,a=regression(mode,k,group(meta,stride,mode,k,'regression'))
                stress.append(dict(profile=stride,**r))
                signs.extend(dict(profile=stride,**v) for v in s)
                alerts.extend(dict(profile=stride,**v) for v in a)
    sessions=read(WORK/'sessions.json')
    check(len(sessions)==4,'monitor')
    for s in sessions:
        a=[v for v in alerts if v['profile']=='skip2' and v['mode']==s['mode'] and v['model']==s['model'] and v['scene']=='03']
        check([v['track'] for v in a]==[c['id'] for c in s['calls']],'monitor')
        check(all(c['ok'] for c in s['calls']) and len(s['records'])==sum(c['saved'] for c in s['calls']),'saved')
        s['anchors']=[v['ref'] for v in a]
    im=read(WORK/'images.json')
    check(im['driver']==sha(D/'images.py'),'images driver')
    for r in im['results']:
        path=WORK/(r['model']+'_'+str(r['size'])+'.json')
        check(r['predictions_sha256']==sha(path),path)
    images=[{h:v for h,v in r.items() if h not in ('samples_ms','predictions_sha256')} for r in im['results']]
    for name,rows in [('video',video),('per_clip',per),('objects',items),('stress',stress),('anchors',signs),
                       ('events',alerts),('timing',perf),('images',images)]:
        (D/(name+'.csv')).write_bytes(text_csv(rows))
    out=dict(models=meta['models'],video=video,stress=stress,images=images,monitor=sessions,
             exact_train_matches=im['exact_train_matches'],old_train_unique_sha=im['old_train_unique_sha'],
             inputs=meta,clips=files,driver_hashes={n:sha(D/n) for n in ('paired.py','fixed.py','monitor.py','images.py','score.py')})
    save(D/'results.json',out)
    with zipfile.ZipFile(D/'traces.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for rel in [key+'.json' for key in files]+['images.json','sessions.json','inputs.json','index.json','fixed.json']+[
                    r['model']+'_'+str(r['size'])+'.json' for r in images]:
            z.write(WORK/rel,rel)
if __name__=='__main__' and '--build' in sys.argv:aggregate()
