"""Replay the exact detector output through the installed ByteTrack on full-frame misses."""
from collections import Counter
from types import SimpleNamespace
import csv, json
import numpy as np
import yaml
from ultralytics.utils.ops import clip_boxes
from ultralytics.engine.results import Boxes
from ultralytics.trackers.byte_tracker import BYTETracker, TrackState
from audit import D, P, ZipFile, check, iou, save


class Observer(BYTETracker):
    def _second_association(self, pool, unpaired, *args, **kwargs):
        self.eligible = [pool[i].xyxy.copy() for i in unpaired if pool[i].state == TrackState.Tracked]
        return super()._second_association(pool, unpaired, *args, **kwargs)

    def _init_new_tracks(self, remaining, detections, *args, **kwargs):
        self.new = [detections[i].idx for i in remaining]
        return super()._init_new_tracks(remaining, detections, *args, **kwargs)


def main():
    cfg = SimpleNamespace(**yaml.safe_load(open('configs/bytetrack_custom.yaml',encoding='utf-8-sig')))
    cases = list(csv.DictReader((D/'cases.csv').read_text(encoding='utf-8-sig').splitlines()))
    evidence = []
    with ZipFile(P/'traces.zip') as z:
        for r in cases:
            if r['mode']!='full' or r['result']!='FN':
                continue
            tracker = Observer(cfg)
            trace = json.loads(z.read('skip2/full/{model}/{video}.json'.format(**r)))['trace']
            target = list(map(int,r['box'].split()))
            counts = Counter()
            for t in trace:
                boxes = Boxes(np.array(t['raw'],np.float32).reshape(-1,6), (720,1280))
                out = tracker.update(boxes).reshape(-1,8)
                clip_boxes(out[:,:4],boxes.orig_shape)
                check(np.array_equal(out[:,:7],np.array(t['byte']).reshape(-1,7)),(r['ref'],t['f']))
                indices = [i for i,a in enumerate(t['raw']) if iou(a,target)>=.30]
                peak = max((t['raw'][i][4] for i in indices), default=0)
                overlap = max((float(iou(t['raw'][i],b)) for i in indices for b in tracker.eligible),default=0)
                if any(iou(b,target)>=.30 for b in t['byte']):
                    stage = 'output'
                elif not indices:
                    stage = 'empty'
                elif peak < cfg.track_high_thresh:
                    stage = 'low_no_match' if overlap<.5 else 'low_other'
                elif any(i in tracker.new for i in indices):
                    stage = 'new_no_output'
                else:
                    stage = 'other'
                counts[stage] += 1
                evidence.append(dict(model=r['model'],ref=r['ref'],frame=t['f'],t=t['t'],stage=stage,
                                     score=peak, max_iou_second=overlap, local_boxes=len(indices)))
            print(r['model'],r['ref'],dict(counts))
    save('association.csv',evidence)


if __name__=='__main__':
    main()
