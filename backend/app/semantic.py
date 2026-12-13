"""Small local vector index for Walimu's original topic notes.

No network except loopback Ollama; no model download at runtime.
"""
import hashlib
import json
import math
from pathlib import Path
from functools import lru_cache
import httpx

MODEL = 'nomic-embed-text:v1.5'
URL = 'http://127.0.0.1:11434/api/embed'
INDEX = Path(__file__).resolve().parents[1] / 'data' / 'private' / 'semantic-v1.json'
SCHEMA = 1


def document_text(doc):
    return ('search_document: ' + doc['subject'] + ' ' + doc['level'] + ' ' + doc['topic'] + '\n'
            + doc['keywords'] + '\n' + doc['text'] + '\n' + doc.get('curriculum', {}).get('learning_goal', ''))


def fingerprint(docs):
    payload = [(d['id'], document_text(d)) for d in docs]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode('utf-8')).hexdigest()


def unit(vector):
    if not isinstance(vector, list) or not vector or len(vector) > 4096:
        raise ValueError('Invalid embedding')
    if any(not isinstance(x, (float, int)) or not math.isfinite(x) for x in vector):
        raise ValueError('Invalid embedding values')
    norm = math.sqrt(sum(x*x for x in vector))
    if not math.isfinite(norm) or norm <= 0:
        raise ValueError('Invalid embedding norm')
    return [x/norm for x in vector]


def embed(texts, timeout=15):
    with httpx.Client(timeout=httpx.Timeout(timeout, connect=2), trust_env=False) as client:
        r = client.post(URL, json={'model': MODEL, 'input': texts, 'keep_alive': 0,
                                   'truncate': False})
        r.raise_for_status()
        vectors = r.json()['embeddings']
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise ValueError('Unexpected embedding count')
    vectors = [unit(v) for v in vectors]
    if len({len(v) for v in vectors}) != 1:
        raise ValueError('Inconsistent embedding dimensions')
    return vectors


def build_index(docs):
    if not docs:
        raise ValueError('No topic notes to index')
    vectors = []
    for start in range(0, len(docs), 8):
        vectors.extend(embed([document_text(d) for d in docs[start:start+8]], timeout=120))
    if len({len(v) for v in vectors}) != 1:
        raise ValueError('Inconsistent embedding dimensions')
    data = {'schema': SCHEMA, 'model': MODEL, 'fingerprint': fingerprint(docs),
            'vectors': {d['id']: v for d, v in zip(docs, vectors)}}
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    temp = INDEX.with_suffix('.tmp')
    temp.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
    temp.replace(INDEX)
    return len(vectors), len(vectors[0])


@lru_cache(maxsize=2)
def _load(path, modified, size, expected, ids):
    data = json.loads(path.read_text(encoding='utf-8'))
    if data['schema'] != SCHEMA or data['model'] != MODEL or data['fingerprint'] != expected:
        raise ValueError('Index stale; rebuild')
    vectors = data['vectors']
    if set(vectors) != set(ids):
        raise ValueError('Index IDs do not match catalog')
    vectors = {k: unit(v) for k, v in vectors.items()}
    if len({len(v) for v in vectors.values()}) != 1:
        raise ValueError('Index dimensions differ')
    return vectors


def index(docs):
    try:
        info = INDEX.stat()
        return _load(INDEX, info.st_mtime_ns, info.st_size, fingerprint(docs), tuple(d['id'] for d in docs)), 'ready'
    except FileNotFoundError:
        return None, 'missing'
    except (OSError, ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return None, 'invalid_or_stale'


def rank(question, docs, candidates):
    vectors, state = index(docs)
    if vectors is None:
        return [], state
    try:
        q = embed(['search_query: ' + question])[0]
        if len(q) != len(next(iter(vectors.values()))):
            raise ValueError('Query dimension differs from index')
        scores = [(sum(a*b for a,b in zip(q, vectors[d['id']])), d) for d in candidates]
        return sorted(scores, key=lambda item: item[0], reverse=True), 'ready'
    except (httpx.HTTPError, ValueError, TypeError, KeyError, OverflowError, AttributeError):
        return [], 'embedding_unavailable'


if __name__ == '__main__':
    from .retrieval import lessons
    try:
        count, dims = build_index(lessons())
    except (httpx.HTTPError, ValueError, OSError, TypeError, KeyError, OverflowError) as exc:
        raise SystemExit(f'Index build failed: {exc}. Check Ollama and pull {MODEL}.') from exc
    print(f'Indexed {count} local topic notes ({dims} dimensions).')
    print(f'Index saved: {INDEX}')
