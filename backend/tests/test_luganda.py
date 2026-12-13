from fastapi.testclient import TestClient
from app import main, luganda
from fastapi import HTTPException
import pytest

client = TestClient(main.app)

@pytest.fixture(autouse=True)
def available(monkeypatch):
    monkeypatch.setattr(luganda, 'ready', lambda: True)

@pytest.mark.parametrize('source,target', [('eng','lug'),('lug','eng')])
def test_local_direction(monkeypatch, source, target):
    def fake(text, a, b):
        assert (a,b)==(source,target)
        return 'Translated text'
    monkeypatch.setattr(luganda,'local_translate',fake)
    r=client.post('/language/translate',json={'text':'Hello','source':source,'target':target})
    assert r.status_code==200 and r.json()['mode']=='offline'
    assert not main.LOCK.locked()

def test_cloud_explicit_consent(monkeypatch):
    monkeypatch.setattr(luganda.language,'translate_between',lambda *a:'Oli otya?')
    body={'text':'Hello','provider':'sunbird'}
    assert client.post('/language/translate',json=body).status_code==400
    assert client.post('/language/translate',json={**body,'consent':True}).json()['mode']=='connected'

def test_no_cloud_fallback(monkeypatch):
    monkeypatch.setattr(luganda,'ready',lambda:False)
    def forbidden(*a): raise AssertionError('cloud called')
    monkeypatch.setattr(luganda.language,'translate_between',forbidden)
    assert client.post('/language/translate',json={'text':'Hello'}).status_code==503
    assert not main.LOCK.locked()

def test_preserve_math(monkeypatch):
    monkeypatch.setattr(luganda,'local_translate',lambda *a:'Translated')
    text='Density is $\\rho=m/V$ [PHY-01].'
    result=luganda.translate(text,'eng','lug','local')
    assert '$\\rho=m/V$' in result and '[PHY-01]' in result

def test_numeric_guard(monkeypatch):
    monkeypatch.setattr(luganda,'local_translate',lambda *a:'Answer 9')
    with pytest.raises(HTTPException) as e:
        luganda.translate('Answer 8','eng','lug','local')
    assert e.value.status_code==422

def test_same_language():
    assert client.post('/language/translate',json={'text':'Hello','source':'eng','target':'eng'}).status_code==400

def test_busy():
    main.LOCK.acquire()
    try:
        assert client.post('/language/translate',json={'text':'Hello'}).status_code==429
    finally:
        main.LOCK.release()


def test_local_http_only(monkeypatch):
    import httpx
    original = httpx.Client
    def handler(request):
        import json
        payload = json.loads(request.content)
        assert str(request.url) == 'http://127.0.0.1:11434/api/chat'
        assert payload['model'] == 'walimu-luganda:latest'
        assert payload['keep_alive'] == 0
        return httpx.Response(200,json={'message':{'content':'Oli otya?'},'done_reason':'stop'})
    monkeypatch.setattr(luganda.httpx,'Client',lambda **kw:original(transport=httpx.MockTransport(handler),**kw))
    assert luganda.local_translate('How are you?','eng','lug')=='Oli otya?'


def test_numeric_masked_retry(monkeypatch):
    calls=[]
    def fake(text, *args):
        calls.append(text)
        if len(calls)==1:
            return 'Mass 20 g and volume 100 cm³.'
        assert '[[WALIMUAA]]' in text and '[[WALIMUAB]]' in text
        return 'Obuzito [[WALIMUAA]], volume [[WALIMUAB]].'
    monkeypatch.setattr(luganda,'local_translate',fake)
    result=luganda.translate('Mass 200 g and volume 100 cm³.','eng','lug','local')
    assert result=='Obuzito 200 g, volume 100 cm³.'
    assert len(calls)==2


@pytest.mark.parametrize('bad', ['[[WALIMUAA]]', '[[WALIMUAB]] [[WALIMUAA]]',
    '[[WALIMUAA]] [[WALIMUAB]] 99', '[[WALIMUAA]] [[WALIMUAB]] [[WALIMUAB]]',
    '[[WALIMUAA]] [[WALIMUAB]] [[WALIMUZZ]]'])
def test_bad_markers_rejected(monkeypatch,bad):
    monkeypatch.setattr(luganda,'local_translate',lambda text,*args:bad if '[[WALIMU' in text else 'Incorrect 9')
    with pytest.raises(HTTPException) as error:
        luganda.translate('Mass 200 g and volume 100 cm³.','eng','lug','local')
    assert error.value.status_code==422


def test_numeric_fidelity():
    assert luganda.numeric_text('−2.5 kg and 100 cm³') != luganda.numeric_text('2.5 kg and 100 cm²')
    assert luganda.numeric_text('2.50 kg') != luganda.numeric_text('250 kg')
    assert luganda.numeric_text('200 g') != luganda.numeric_text('200 kg')


def test_matching_numbers_need_no_retry(monkeypatch):
    calls=[]
    def fake(text,*args):
        calls.append(text)
        return 'Obuzito 200 g.'
    monkeypatch.setattr(luganda,'local_translate',fake)
    assert luganda.translate('Mass 200 g.','eng','lug','local')=='Obuzito 200 g.'
    assert len(calls)==1
