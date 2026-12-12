from fastapi.testclient import TestClient
from app import main
from app.retrieval import retrieve
import httpx

client = TestClient(main.app)

def test_retrieve():
    assert retrieve('Why does a ship float?', 'Physics','S1')[0]['id']=='PHY-01'
    assert retrieve('What is a fraction?', 'Mathematics','S1')[0]['id']=='MAT-01'
    assert retrieve('dinosaurs', 'Physics','S1')==[]

def test_library_and_density():
    assert len(client.get('/lessons').json())==4
    assert client.post('/tools/density',json={'mass_g':200,'volume_cm3':100}).json()['density_kg_m3']==2000
    assert client.post('/tools/density',json={'mass_g':200,'volume_cm3':0}).status_code==422

def test_no_match():
    assert client.post('/ask',json={'subject':'Physics','question':'dinosaurs'}).json()['status']=='no_match'

def test_generation_contract(monkeypatch):
    monkeypatch.setattr(main,'generate',lambda *args: ('Density is mass divided by volume. [PHY-01]',12.5))
    r=client.post('/ask',json={'subject':'Physics','question':'What is density?'})
    assert r.status_code==200 and r.json()['status']=='generated_locally'
    assert r.json()['sources'][0]['id']=='PHY-01'

def test_model_failure(monkeypatch):
    def fail(*args): raise httpx.ConnectError('offline')
    monkeypatch.setattr(main,'generate',fail)
    assert client.post('/ask',json={'subject':'Physics','question':'What is density?'}).status_code==503

def test_diagnostics():
    assert 'Walimu Edge' in client.get('/').text

def test_translation_requires_consent(monkeypatch):
    monkeypatch.setattr(main.language,'translate',lambda text:'Oli otya?')
    assert client.post('/translate',json={'text':'Hello'}).status_code==400
    r=client.post('/translate',json={'text':'Hello','consent':True})
    assert r.json()['mode']=='connected' and r.json()['text']=='Oli otya?'

def test_translation_no_token(monkeypatch):
    monkeypatch.delenv('SUNBIRD_API_TOKEN',raising=False)
    assert client.post('/translate',json={'text':'Hello','consent':True}).status_code==503
