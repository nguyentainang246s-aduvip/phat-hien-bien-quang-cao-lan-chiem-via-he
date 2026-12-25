"""Reproduce the laptop runs and record verifier state without changing any decisions."""
from pathlib import Path
import json, sys, zipfile
from contextlib import redirect_stdout
from unittest.mock import patch

D = Path(__file__).resolve().parent
P = D.parent / 'muc_26_6_11'
W = D.parents[2] / 'artifacts/runs/report_26_6_12'
sys.path.insert(0, str(P))
import paired as p


def instrument(case, model, crop):
    original = p.TemporalVerifier.process_frame
    states = []

    def observe(self, *a, **kw):
        out = original(self, *a, **kw)
        data = {}
        for item in out:
            tid = item['track_id']
            r = self.track_records.get(tid)
            if r is None:
                continue
            p.check(self.min_avg_confidence == .4 and self.observation_window == 25,
                    (self.min_avg_confidence, self.observation_window))
            conf = [float(c) for _, c in r['viol_confs']]
            data[str(tid)] = dict(count=r['count'], seconds=r['observed_seconds'],
                density=len(r['valid_steps']), mean=sum(conf)/len(conf) if conf else None,
                added=r['last_viol_frame'] == self.current_frame_index and bool(conf),
                reason=item.get('suspect_reason', ''), ready=bool(conf) and self._confirm_threshold_reached(r))
        states.append(data)
        return out

    with patch.object(p.TemporalVerifier, 'process_frame', observe):
        x = p.clip(case, model, crop, 2)
    return x, states


def main():
    p.cv2.setNumThreads(1)
    meta = p.inputs()
    W.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(P/'traces.zip') as z, (W/'replay.log').open('w', encoding='utf8') as log:
        for mode in ['full', 'crop']:
            for video in ['video_test', 'video_test3', 'videotest4', 'videotest6', 'videotest5', 'videotesst2']:
                for key, model in meta['models'].items():
                    name = f'skip2/{mode}/{key}/{video}.json'
                    old = json.loads(z.read(name))
                    with redirect_stdout(log):
                        x, states = instrument(meta['cases'][video], model['path'], mode == 'crop')
                    trace = json.loads(json.dumps(x['trace'], default=lambda v: v.item()))
                    p.check(trace == old['trace'] and len(trace) == len(states), name)
                    path = W/name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(states, default=lambda v: v.item()), encoding='utf8')
                    print('Matched', name, len(states), flush=True)


if __name__ == '__main__':
    main()
