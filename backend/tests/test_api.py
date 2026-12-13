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
    assert len(client.get('/lessons').json())==22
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


def test_greeting():
    r = client.post('/ask', json={'subject':'Physics','question':'hey'})
    assert r.status_code == 200 and r.json()['status'] == 'greeting'
    assert r.json()['model'] is None

def test_followup_uses_recent_context(monkeypatch):
    received = {}
    def fake(question, subject, mode, sources, history):
        received.update(question=question, sources=sources, history=history)
        return 'Here is another example. [PHY-01]', 10
    monkeypatch.setattr(main, 'generate', fake)
    r = client.post('/ask', json={'subject':'Physics','question':'Give me another example',
        'history':[{'question':'What is density?', 'answer':'Mass divided by volume.'}]})
    assert r.status_code == 200 and r.json()['status'] == 'generated_locally'
    assert received['sources'][0]['id'] == 'PHY-01'
    assert received['history'][0].question == 'What is density?'

def test_history_is_bounded():
    turn = {'question':'What is density?', 'answer':'Mass divided by volume.'}
    r = client.post('/ask', json={'subject':'Physics','question':'What is density?', 'history':[turn]*5})
    assert r.status_code == 422

def test_unrelated_question_still_has_no_match():
    r = client.post('/ask', json={'subject':'Physics','question':'dinosaurs',
        'history':[{'question':'What is density?', 'answer':'Mass divided by volume.'}]})
    assert r.json()['status'] == 'no_match'


def stream_events(response):
    import json
    return [json.loads(line) for line in response.text.splitlines()]


def test_stream_generation(monkeypatch):
    async def fake(payload):
        assert payload['stream'] is True
        assert payload['model'] == main.MODEL
        yield {'message':{'content':'Density '}, 'done':False}
        yield {'message':{'content':'is mass / volume.'}, 'done':False}
        yield {'done':True, 'eval_duration':2_000_000_000, 'eval_count':20}
    monkeypatch.setattr(main,'ollama_chunks',fake)
    r=client.post('/ask/stream',json={'subject':'Physics','question':'What is density?'})
    events=stream_events(r)
    assert r.status_code==200 and 'application/x-ndjson' in r.headers['content-type']
    assert [e['type'] for e in events]==['start','delta','delta','done']
    final=events[-1]['response']
    assert final['answer']=='Density is mass / volume.' and final['tokens_per_second']==10
    assert final['sources'][0]['id']=='PHY-01' and not main.LOCK.locked()


def test_stream_greeting_and_no_match():
    for question,status in [('hey','greeting'),('dinosaurs','no_match')]:
        r=client.post('/ask/stream',json={'subject':'Physics','question':question})
        assert stream_events(r)[0]['response']['status']==status


def test_stream_incomplete(monkeypatch):
    async def fake(payload):
        yield {'message':{'content':'Partial'},'done':False}
    monkeypatch.setattr(main,'ollama_chunks',fake)
    events=stream_events(client.post('/ask/stream',json={'subject':'Physics','question':'What is density?'}))
    assert events[-1]['type']=='error' and not main.LOCK.locked()


def test_stream_busy():
    assert main.LOCK.acquire(blocking=False)
    try:
        events=stream_events(client.post('/ask/stream',json={'subject':'Physics','question':'What is density?'}))
        assert events[0]['type']=='error' and main.LOCK.locked()
    finally:
        main.LOCK.release()


def test_stream_close_releases_lock(monkeypatch):
    import asyncio
    closed=[]
    async def fake(payload):
        try:
            yield {'message':{'content':'Partial'},'done':False}
        finally:
            closed.append(True)
    monkeypatch.setattr(main,'ollama_chunks',fake)
    async def scenario():
        gen=main.answer_frames(main.Ask(subject='Physics',question='What is density?'))
        await anext(gen)
        await anext(gen)
        assert main.LOCK.locked()
        await gen.aclose()
        assert not main.LOCK.locked() and closed
    asyncio.run(scenario())


def test_markdown_math_prompt():
    payload = main.generation_payload('What is density?', 'Physics', 'teach', [], stream=True)
    system = payload['messages'][0]['content']
    assert 'Markdown' in system and '$...$' in system and '$$' in system
    assert payload['stream'] is True
    assert payload['options']['num_ctx'] == 2048
