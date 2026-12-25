"""Index-only integration probe. No image dataset, training or GPU. Use the local Ultralytics version."""
from pathlib import Path
import os
import csv
import hashlib
import sys

HERE=Path(__file__).resolve().parent
os.environ.update(YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',
                  YOLO_CONFIG_DIR=str(HERE.parents[2]/'artifacts/runs/report_26_6_21/settings'))


class EpochSampler:
    """Attach the producer epoch to each primary sample before worker prefetch."""
    def __init__(self, start):
        self.next_epoch=start

    def __len__(self):
        return 1030

    def __iter__(self):
        import torch
        epoch=self.next_epoch
        self.next_epoch+=1
        order=torch.randperm(len(self), generator=torch.Generator().manual_seed(4000+epoch))
        return ((epoch,int(i)) for i in order)


class Slots:
    def __init__(self):
        with (HERE/'slots.csv').open(encoding='utf-8-sig') as f:
            self.slots=list(csv.DictReader(f))
        self.epoch=None

    def __len__(self):
        return len(self.slots)

    def __getitem__(self, item):
        epoch, i=item
        if self.epoch!=epoch:
            block=(epoch-1)//2
            ids=[s['a_id'] for s in self.slots if s['b_id']]
            ids.sort(key=lambda x:hashlib.sha256(f'E_26n|42|{block}|{x}'.encode()).digest())
            self.selected=set(ids[:374] if epoch%2 else ids[374:])
            self.epoch=epoch
        key=self.slots[i]['a_id']
        return epoch,int(key),int(key in self.selected)


def test():
    from ultralytics.data.build import InfiniteDataLoader
    import ultralytics
    if ultralytics.__version__!='8.4.152':
        raise ValueError(ultralytics.__version__)
    with (HERE/'budget.csv').open(encoding='utf-8-sig') as f:
        plan=list(csv.DictReader(f))
    data=Slots()
    original={int(r['a_id']) for r in data.slots}
    runs=[]
    for start,end in [(89,92),(91,92)]:
        sampler=EpochSampler(start)
        loader=InfiniteDataLoader(data,batch_size=8,sampler=sampler,num_workers=2,
                                  prefetch_factor=4,drop_last=False)
        try:
            for epoch in range(start,end+1):
                if epoch==91 and start==89:
                    # The previous iterator may already have queued part of epoch 91.
                    sampler.next_epoch=epoch
                    loader.reset()
                batches=list(loader)
                seen=set()
                selected=[]
                for es, keys, variants in batches:
                    if set(es.tolist())!={epoch}:
                        raise ValueError('stale epoch')
                    seen.update(keys.tolist())
                    selected.extend(keys[variants.bool()].tolist())
                digest=hashlib.sha256(','.join(map(str,sorted(selected))).encode()).hexdigest()
                if not (len(batches)==129 and len(batches[-1][0])==6 and seen==original and
                        sum(len(x[0]) for x in batches)==1030 and digest==plan[epoch-1]['b_set_sha256']):
                    raise ValueError((start,epoch))
                runs.append((start,epoch,len(selected)))
        finally:
            loader.close()
    print('PASS: index-only, workers=2, prefetch=4, reset at 91, restart at 91',runs)


if __name__=='__main__':
    test()
