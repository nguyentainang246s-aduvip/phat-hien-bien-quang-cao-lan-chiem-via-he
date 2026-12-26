"""Reproduce reviewed A, score B, then pool by object counts for each matching rule."""
from pathlib import Path
import shutil
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent/'muc_26_6_43_48'))
from holdout import check, metrics, tally, read, rows, save, verify, pin, write, sha
from protocol42 import replay, validate

COUNTS = ('tp','fp','fn','tn')
GATES = {'v3':None, '0.5':0.5}


def score_row(scene, gate, counts, events, seconds):
    return dict(scene=scene, gate=gate, **dict(zip(COUNTS,counts,strict=True)),
                **dict(zip(('precision','recall','f1'),metrics(*counts))), events=events, seconds=seconds)


def pool(name, data):
    check(len({row['gate'] for row in data}) == 1, 'mixed or missing gate')
    check(len({row['scene'] for row in data}) == len(data), 'duplicate scene')
    return score_row(name, data[0]['gate'], [sum(row[k] for row in data) for k in COUNTS],
                     sum(row['events'] for row in data), sum(row['seconds'] for row in data))


def main(out):
    from measure50 import check_inputs, WORK, WORK_A, A
    from evaluation.scoring import compute_metrics_from_ground_truth
    check_inputs()
    for folder in ('new','repeat'):
        verify(read(WORK/folder/'hashes.json'))
    scores, objects, alerts, sources = [], [], [], []
    ref = read(WORK_A/'new/H01.json')['result']['configuration']
    for batch, file, work in [('A',A/'reviewed_6/labels.json',WORK_A),('B',BASE/'labels_B.json',WORK)]:
        gt = read(file)
        for key, src in gt['video_sources'].items():
            trace = read(work/'new'/(key+'.json'))
            r, diag = trace['result'], trace['diag']
            check(r['video_path']==src['path'] and r['roi_sha256']==src['roi_sha256']
                  and r['configuration']==ref and r['total_frames']==src['total_frames']
                  and r['duration_sec']==src['duration_sec'],key)
            if batch=='B':
                repeat = read(work/'repeat'/(key+'.json'))
                check(diag['alerts']==repeat['diag']['alerts'] and all(
                    r[k]==repeat['result'][k] for k in ('configuration','tracks','inference_times')),key)
            items = [x for x in gt['ground_truth_items'] if x['video_id']==key]
            empty = key in gt['metadata']['empty']
            sources.append(dict(scene=key,batch=batch,video=src['path'],sha256=src['sha256'],
                roi_sha256=r['roi_sha256'],empty=empty,labels=len(items),frames=r['total_frames'],
                main_640=diag['tracker_imgsz_counts'].get('640',0),main_960=diag['tracker_imgsz_counts'].get('960',0),
                rechecks=diag['roi_recheck_calls']))
            tracks = r['tracks'] = {int(k):v for k,v in r['tracks'].items()}
            events = diag['alerts']
            if items:
                validate(items,1280,720,10)
                native = compute_metrics_from_ground_truth({key:r},str(file))
                by_id = {row['object_id']:row for row in native['item_evaluations']}
            for gate, threshold in GATES.items():
                counts = tally(items,tracks,events,r['inference_times'],empty,threshold)
                scores.append(score_row(key,gate,counts,len(events),r['duration_sec']))
                if items and threshold is None:
                    check(counts==[native[k] for k in ('true_positives','false_positives',
                        'false_negatives','true_negatives')],key)
                result = replay(items,tracks,r['inference_times'],threshold) if items else {}
                mapped = {}
                for item in items:
                    oid = item['object_id']
                    tid = result['matches'].get(oid)
                    outcome = result['outcomes'][oid]
                    if threshold is None:
                        check(by_id[oid]['eval_result']==outcome and by_id[oid]['matched_track_id']==tid,oid)
                    if tid is not None:
                        check(tid not in mapped, 'non-unique track')
                        mapped[tid] = (oid,outcome)
                    box = item['approx_box_xyxy']
                    objects.append(dict(scene=key,gate=gate,object_id=oid,description=item['description'],
                        label=item['ground_truth_label'],box=box,height_px=box[3]-box[1],track_id=tid,
                        median_iou=result['overlaps'].get(oid),outcome=outcome,
                        status_v3=by_id[oid]['system_status'] if threshold is None else None))
                for event in events:
                    oid, outcome = mapped.get(event['track_id'], ('','FP'))
                    alerts.append(dict(scene=key,gate=gate,**event,object_id=oid,outcome=outcome))
    check(len({r['sha256'] for r in sources})==len(sources)==11,'duplicate or missing clip')
    for gate in GATES:
        group = [row for row in scores if row['gate']==gate]
        for name in ('A','B','TOTAL'):
            keys = {s['scene'] for s in sources if name=='TOTAL' or s['batch']==name}
            scores.append(pool(name,[r for r in group if r['scene'] in keys]))
    for old in rows(A/'reviewed_6/scores.csv'):
        key = 'A' if old['scene']=='TOTAL' else old['scene']
        row = next(x for x in scores if x['scene']==key and x['gate']==old['gate'])
        check(all(old[k]==('' if v is None else str(v)) for k,v in row.items() if k!='scene'),key)
    out.mkdir(parents=True,exist_ok=False)
    for name, data in [('scores',scores),('objects',objects),('alerts',alerts),('sources',sources)]:
        save(out/(name+'.csv'),data)
    proof = out/'proof'
    proof.mkdir()
    for folder in (WORK_A/'new',WORK/'new'):
        for src in folder.glob('H??.json'):
            shutil.copyfile(src,proof/src.name)
    shutil.copyfile(WORK/'new/versions.json',proof/'versions.json')
    shutil.copyfile(WORK/'repeat/runs.csv',out/'repeat_B.csv')
    shutil.copyfile(WORK/'new/runs.csv',out/'runs_B.csv')
    write(out/'checksums.json',pin(p for p in out.rglob('*') if p.is_file()))
    print(*scores[-6:],sep='\n')


if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else BASE/'results')
