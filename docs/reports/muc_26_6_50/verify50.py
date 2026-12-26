"""Replay the 11 saved traces without the private exports, MP4s or model weights."""
from score50 import BASE, GATES, check, read, rows, verify, tally, score_row, pool


def main():
    folder = BASE/'results'
    verify(read(folder/'checksums.json'))
    previous = BASE.parent/'muc_26_6_43_48/reviewed_6/labels.json'
    verify({k:v for k,v in read(BASE/'lock50.json').items() if k.endswith(('/labels.json','/labels_B.json'))})
    published = rows(folder/'scores.csv')
    batches = {'A':read(previous), 'B':read(BASE/'labels_B.json')}
    check(len(published)==28,'expected 14 rows per rule')
    for gate, threshold in GATES.items():
        scores, totals = [], []
        for batch,gt in batches.items():
            group = []
            for scene,source in gt['video_sources'].items():
                raw = read(folder/'proof'/(scene+'.json'))
                r,events = raw['result'], raw['diag']['alerts']
                check(r['video_path']==source['path'] and r['roi_sha256']==source['roi_sha256'],scene)
                tracks = {int(k):v for k,v in r['tracks'].items()}
                sub = [x for x in gt['ground_truth_items'] if x['video_id']==scene]
                counts = tally(sub,tracks,events,r['inference_times'],scene in gt['metadata']['empty'],threshold)
                group.append(score_row(scene,gate,counts,len(events),r['duration_sec']))
            scores.extend(group)
            totals.append(pool(batch,group))
        check(len(scores)==11,'incomplete batch')
        totals.append(pool('TOTAL',scores))
        for result in scores+totals:
            serialized = {k:'' if v is None else str(v) for k,v in result.items()}
            check(serialized in published, result)
        print(gate,totals[-1])
    print('PASS: all 28 rows agree with reviewed labels and saved traces')


if __name__=='__main__':
    main()
