"""Replay the two 2 Hz cases with a read-only hook into the temporal verifier."""
from contextlib import redirect_stdout
import json
from unittest.mock import patch
from run19 import WORK, p, read, check, inputs
from score19 import table, targets, measure


def replay(meta, scene, model, ref):
    old = read(WORK/f'2/{model}/{scene}.json')['trace']
    target = next(t['box'] for t in targets(scene) if t['key']==ref)
    original = p.TemporalVerifier.process_frame
    samples = []

    def observe(verifier, *args, **kwargs):
        returned = original(verifier, *args, **kwargs)
        f = old[len(samples)]
        ids = [t['id'] for t in f['tracks'] if measure.compute_box_iou(t['b'],target)>=0.30]
        check(len(ids)<=1, ids)
        result = next((a for a in returned if a['track_id'] in ids), {})
        record = verifier.track_records.get(result.get('track_id'))
        scores = [float(c) for _,c in record['viol_confs']] if record else []
        samples.append(dict(model=model,ref=ref,frame=f['f'],time=f['t'],track=result.get('track_id'),
                            coast=result.get('is_coasted'),reason=result.get('suspect_reason',''),
                            count=len(scores),mean=sum(scores)/len(scores) if scores else '',
                            elapsed=record['observed_seconds'] if record else '',
                            ready=bool(scores) and verifier._confirm_threshold_reached(record),
                            alert=bool(result.get('is_new_alert'))))
        return returned

    with patch.object(p.TemporalVerifier,'process_frame',observe):
        x = p.clip(meta['cases'][scene],meta['models'][model]['path'],False,11)
    check(json.loads(json.dumps(x['trace'],default=lambda v:v.item()))==old and len(samples)==20,ref)
    return samples


if __name__=='__main__':
    p.cv2.setNumThreads(1)
    meta=inputs()
    with (WORK/'probe.log').open('w',encoding='utf8') as log, redirect_stdout(log):
        rows=replay(meta,'S01','demo','01.7') + replay(meta,'S03','D_26n','03.1')
    table('gates2hz',rows)
    print('OK, 40 steps matched')
