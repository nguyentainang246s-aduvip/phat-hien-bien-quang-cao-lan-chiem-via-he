"""Reproduce three missed signs and the slowest D alert. Run from project root."""
import csv
import json
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / 'muc_26_6_12'))
import audit
import probe


def main(folder):
    probe.p.cv2.setNumThreads(1)
    meta = audit.read(folder / 'inputs.json')
    gt = {v['object_id']: v for v in audit.read(audit.GT)['ground_truth_items']}
    with (folder/'objects.csv').open(encoding='utf-8-sig') as f:
        rows = [r for r in csv.DictReader(f) if r['model'] == 'D_26n']
    slow = max((r for r in rows if r['result'] == 'TP'), key=lambda r: float(r['alert_s']))
    selected = [r for r in rows if r['result'] in ('FP', 'FN') or r == slow]
    briefs, details = [], []
    for video in sorted({r['video'] for r in selected}):
        x, states = probe.instrument(meta['cases'][video], meta['models']['D_26n']['path'], False)
        trace = json.loads(json.dumps(x['trace'], default=lambda v: v.item()))
        audit.check(trace == audit.read(folder/'D_26n'/(video+'.json'))['trace']
                    and len(trace) == len(states) == 80, video)
        for row in selected:
            if row['video'] != video:
                continue
            brief, frames = audit.analyze(row, trace, states, gt)
            print(brief, flush=True)
            briefs.append(brief)
            details.extend(frames)
    for name, data in [('gates', briefs), ('frames', details)]:
        with (D/(name+'.csv')).open('w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
