from pathlib import Path
import pytest

@pytest.fixture
def batch(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'docs/reports/muc_26_6_49'))
    import batch49
    return batch49

def test_batch_identity(batch):
    old={'H01':{'sha256':'old'}}
    assert batch.identify(old,{'z':'new2','a':'old','c':'new1'})=={'H07':'c','H08':'z'}
    with pytest.raises(ValueError):
        batch.identify(old,{'z':'new2','a':'old','b':'old'})
    with pytest.raises(ValueError):
        batch.identify(old,{'a':'new1'})

def test_blind_review(batch):
    draft={'metadata':{'approved':[], 'human_reviewed':False},'video_sources':{'H07':{},'H08':{}},'ground_truth_items':[]}
    reviewed=dict(draft,metadata=dict(status='REVIEWED',approved=['H07','H08'],human_reviewed=True,
                      empty=['H07','H08'],reviewer='mock',source_draft='v15-review-B-abc'))
    batch.validate_review(draft,reviewed,'abc')
    for field,value in [('empty',['H07']),('approved',['H07']),('source_draft','v15-review-OLD'),
                        ('human_reviewed',False),('reviewer','  ')]:
        with pytest.raises(ValueError):
            batch.validate_review(draft,dict(reviewed,metadata=dict(reviewed['metadata'],**{field:value})),'abc')
    with pytest.raises(ValueError):
        batch.validate_review(draft,dict(reviewed,video_sources={'H07':{},'H08':{'path':'modified'}}),'abc')
