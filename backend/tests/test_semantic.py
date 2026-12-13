import json
import httpx
import pytest
from app import semantic, retrieval, main
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def isolate_index(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic, 'INDEX', tmp_path / 'semantic.json')


def test_missing_index_preserves_bm25():
    hits, method, state = retrieval.search('What is density?', 'Physics', 'S1')
    assert hits[0]['id'] == 'PHY-01'
    assert (method, state) == ('bm25', 'missing')


def test_index_build_and_invalidation(monkeypatch):
    docs = retrieval.lessons()
    calls = []
    def fake(texts, timeout=15):
        calls.extend(texts)
        return [[1., 0.] for _ in texts]
    monkeypatch.setattr(semantic, 'embed', fake)
    assert semantic.build_index(docs) == (22, 2)
    assert len(calls) == 22 and all(x.startswith('search_document: ') for x in calls)
    assert semantic.index(docs)[1] == 'ready'
    changed = [dict(docs[0], text='Changed content'), *docs[1:]]
    assert semantic.index(changed)[1] == 'invalid_or_stale'


def test_semantic_only_and_subject_filter(monkeypatch):
    docs = retrieval.lessons()
    data = {'schema': semantic.SCHEMA, 'model': semantic.MODEL,
            'fingerprint': semantic.fingerprint(docs),
            'vectors': {d['id']: ([1.,0.] if d['id'] in {'PHY-04','MAT-01'} else [0.,1.]) for d in docs}}
    semantic.INDEX.write_text(json.dumps(data))
    def fake(texts):
        assert texts == ['search_query: Aroma drifting indoors']
        return [[1.,0.]]
    monkeypatch.setattr(semantic, 'embed', fake)
    assert not retrieval.lexical('Aroma drifting indoors', 'Physics', 'S1')
    hits, method, state = retrieval.search('Aroma drifting indoors', 'Physics','S1')
    assert [d['id'] for d in hits] == ['PHY-04']
    assert (method,state) == ('semantic','ready')


def test_hybrid_ranking(monkeypatch):
    docs = retrieval.lessons()
    target = next(d for d in docs if d['id']=='PHY-01')
    other = next(d for d in docs if d['id']=='PHY-02')
    monkeypatch.setattr(semantic,'rank',lambda *a: ([(.89,target),(.69,other)],'ready'))
    hits,method,state = retrieval.search('What is density?', 'Physics','S1')
    assert hits[0]['id']=='PHY-01' and method=='hybrid' and state=='ready'
    assert retrieval.retrieve('What is density?', 'Physics','S1')[0]['retrieval_method']=='hybrid'
    assert 'retrieval_method' not in target


def test_low_similarity_and_ambiguous_semantic_rejected(monkeypatch):
    candidates = [d for d in retrieval.lessons() if d['subject']=='Physics']
    for values in [(.4,.3),(.8,.79)]:
        monkeypatch.setattr(semantic,'rank',lambda *a: (list(zip(values,candidates[:2])),'ready'))
        assert retrieval.search('dinosaurs', 'Physics','S1')[0] == []


def test_embedding_failure_returns_lexical(monkeypatch):
    docs = retrieval.lessons()
    monkeypatch.setattr(semantic,'index',lambda d: ({x['id']:[1.,0.] for x in docs},'ready'))
    def fail(*a): raise httpx.ConnectError('local service unavailable')
    monkeypatch.setattr(semantic,'embed',fail)
    hits,method,state = retrieval.search('density','Physics','S1')
    assert hits[0]['id']=='PHY-01' and (method,state)==('bm25','embedding_unavailable')


def test_bad_index_does_not_break_tutor():
    semantic.INDEX.write_text('not json')
    assert retrieval.search('density','Physics','S1')[2]=='invalid_or_stale'


def test_search_endpoint():
    r = TestClient(main.app).post('/retrieval/search',json={'question':'density','subject':'Physics'})
    assert r.status_code==200 and r.json()['sources'][0]['id']=='PHY-01'
    assert r.json()['method']=='bm25' and not main.LOCK.locked()


def test_unit_validation():
    for v in [[], [0,0], [float('nan')], ['bad']]:
        with pytest.raises(ValueError): semantic.unit(v)
