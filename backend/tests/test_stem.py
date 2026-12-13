import pytest
from fastapi.testclient import TestClient
from app import main, stem, retrieval, semantic

@pytest.mark.parametrize('subject,q,tool,result',[
    ('Mathematics','Calculate 25% of 80','percentage','=20'),
    ('Mathematics','Solve 2x + 3 = 11','linear_equation','x=4'),
    ('Mathematics','Solve -3x + 1 = 2','linear_equation',r'x=\frac{-1}{3}'),
    ('Mathematics','Profit percentage: cost UGX 200,000; selling UGX 260,000','profit_percentage',r'=30\%'),
    ('Mathematics','Profit percentage: cost 100; selling 80','profit_percentage',r'=20\%'),
    ('Physics','Density: mass 200 g; volume 100 cm³','density','=2'),
    ('Physics','Weight: mass 5 kg; g 10 N/kg','weight','=50'),
])
def test_calculations(subject,q,tool,result):
    actual=stem.solve(q,subject)
    assert actual[0]==tool and result in actual[2]

@pytest.mark.parametrize('question,subject',[
    ('Calculate 25% of 80 and explain inflation','Mathematics'),
    ('Solve 2x^2+3=11','Mathematics'),
    ('Solve __import__("os").system("echo hi")','Mathematics'),
    ('Density: mass 200 kg; volume 100 cm³','Physics'),
    ('Weight: mass 5 kg','Physics'),
    ('Calculate 25% of 80','Physics'),
])
def test_unsupported(question,subject):
    assert stem.solve(question,subject) is None

def test_edge_cases():
    assert 'no solution' in stem.solve('0x+3=2','Mathematics')[2]
    assert 'Every value' in stem.solve('0x+3=3','Mathematics')[2]
    assert 'undefined' in stem.solve('Profit percentage: cost 0; selling 1','Mathematics')[2]
    assert 'zero volume' in stem.solve('Density: mass 2 g; volume 0 cm3','Physics')[2]

def test_tool_bypasses_model_on_both_endpoints(monkeypatch):
    def fail(*args): raise AssertionError('Model or retrieval called unexpectedly')
    monkeypatch.setattr(main,'generate',fail)
    monkeypatch.setattr(main,'retrieve',fail)
    client=TestClient(main.app)
    body={'subject':'Mathematics','question':'Calculate 25% of 80'}
    r=client.post('/ask',json=body).json()
    assert r['status']=='computed_locally' and r['model'] is None and r['sources'][0]['id']=='MAT-01'
    import json
    stream=client.post('/ask/stream',json=body)
    data=json.loads(stream.text.splitlines()[-1])['response']
    assert data['status']=='computed_locally' and data['tool']=='percentage'
    assert not main.LOCK.locked()

def test_guide_test_do_not_route_tool(monkeypatch):
    monkeypatch.setattr(main,'generate',lambda *a: ('Try dividing by 100.', 1))
    for mode in ['guide','test']:
        r=TestClient(main.app).post('/ask',json={'subject':'Mathematics','question':'Calculate 25% of 80','mode':mode}).json()
        assert r['status']=='generated_locally'

@pytest.mark.parametrize('subject,q,expected',[
    ('Physics','Perfume travels through the air','PHY-04'),
    ('Physics','A canoe stays afloat in a lake','PHY-01'),
    ('Physics','Why does a pan handle warm up?','PHY-06'),
    ('Physics','Would my weight change on another planet?','PHY-02'),
    ('Mathematics','A merchant bought and sold some goods','MAT-13'),
    ('Mathematics','What is one fifth of a class?','MAT-01'),
    ('Mathematics','Continue 4, 8, 12, 16','MAT-07'),
])
def test_concept_fallback(subject,q,expected,monkeypatch):
    monkeypatch.setattr(semantic,'rank',lambda *a:([], 'missing'))
    hits, method, state=retrieval.search(q,subject,'S1')
    assert hits[0]['id']==expected and method=='concept'

def test_diagnostics(monkeypatch):
    d=next(d for d in retrieval.lessons() if d['id']=='PHY-04')
    monkeypatch.setattr(semantic,'rank',lambda *a:([(.5,d)],'ready'))
    stats={}
    retrieval.search('Perfume travels through the air','Physics','S1',diagnostics=stats)
    assert stats['semantic_top']==[('PHY-04',.5)] and stats['concept_hint']=='PHY-04'
