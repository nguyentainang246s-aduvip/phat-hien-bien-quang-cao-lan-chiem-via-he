"""Round B. Asset identities are hashes, never indices in a combined directory."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'muc_26_6_43_48'))
from holdout import B as A, W as WORK_A, ROOT, sha, verify, check, read, write, save, rows, closest, pin
from protocol42 import validate

WORK = WORK_A.parent/'holdout_26_6_49'

def identify(old, files):
    seen = {v['sha256'] for v in old.values()}
    check(len(files)==len(set(files.values())), 'duplicate video')
    check(seen<=set(files.values()), 'source A missing or changed')
    return {f'H{i:02}':path for i,path in enumerate(sorted(p for p,h in files.items() if h not in seen),7)}

def validate_review(draft,data,digest):
    ids=set(draft['video_sources'])
    meta=data['metadata']
    check(meta.get('source_draft')=='v15-review-B-'+digest,'wrong review version')
    check(meta.get('status')=='REVIEWED' and meta.get('human_reviewed') is True and
          isinstance(meta.get('reviewer'),str) and meta['reviewer'].strip(),'unreviewed')
    check(data['video_sources']==draft['video_sources'] and len(meta['approved'])==len(ids)
          and set(meta['approved'])==ids,'incomplete or modified inventory')
    items=data['ground_truth_items']
    check(len({r['object_id'] for r in items})==len(items),'duplicate IDs')
    check(all(r['video_id'] in ids and r['object_id'].startswith(r['video_id']+'_')
              and r['appearance_time_range_sec']==[0,10] for r in items),'invalid object')
    empty=ids-{r['video_id'] for r in items}
    check(set(meta['empty'])==empty and len(meta['empty'])==len(empty),'empty review')
    for s in ids-empty:
        validate([r for r in items if r['video_id']==s],1280,720,10)

if __name__=='__main__':
    verify(read(HERE/'lock49.json'))
    verify(read(A/'lock43.json'))
    validate_review(read(HERE/'draft.json'),read(Path(sys.argv[1])),sha(HERE/'draft.json'))
    print('PASS reviewed B')
