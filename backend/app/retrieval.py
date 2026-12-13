"""Curriculum-aware BM25 with optional local semantic retrieval."""
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from . import semantic, concepts

DATA = Path(__file__).resolve().parents[1] / 'data' / 'lessons.json'
STOP = set('what is are the a an of to in on for me explain how does do why can please and with it my this that give another example about tell could would should i you your s1 senior one using use show understand difference between find calculate answer question help work out'.split())

def tokens(text: str):
    return [t for t in re.findall(r'[^\W_]+', text.lower()) if t not in STOP]

@lru_cache(maxsize=1)
def _read_lessons(version):
    return json.loads(DATA.read_text(encoding='utf-8'))

def lessons():
    return _read_lessons((DATA.stat().st_mtime_ns, DATA.stat().st_size))

def lexical(question: str, subject: str, level: str, limit: int = 2):
    docs = [d for d in lessons() if d['subject'] == subject and d['level'] == level]
    query = set(tokens(question))
    if not docs or not query or limit < 1:
        return []
    # Topic/keywords receive extra weight; activities and assessments do not
    # participate in matching, so incidental examples do not dominate retrieval.
    bags = [Counter(tokens((d['topic'] + ' ' + d['keywords'] + ' ') * 2 + d['text'])) for d in docs]
    avg = sum(sum(b.values()) for b in bags) / len(bags) or 1
    scores = []
    for d, bag in zip(docs, bags):
        score = 0.0
        for term in query:
            f = bag[term]
            df = sum(term in b for b in bags)
            if f:
                idf = math.log(1 + (len(bags)-df+0.5)/(df+0.5))
                score += idf * f * 2.2 / (f + 1.2*(0.25+0.75*sum(bag.values())/avg))
        if score > 0:
            scores.append((score, d))
    ranked = sorted(scores, key=lambda pair: pair[0], reverse=True)
    if not ranked:
        return []
    # Avoid injecting weak secondary matches into a 2K-token prompt.
    return [d for score, d in ranked[:limit] if score >= ranked[0][0] * 0.45]


# Initial heuristic, not a calibrated probability. Tune with held-out learner queries.
MIN_SIMILARITY = 0.65
MIN_MARGIN = 0.025


def search(question: str, subject: str, level: str, limit: int = 2, diagnostics=None):
    docs = lessons()
    candidates = [d for d in docs if d['subject'] == subject and d['level'] == level]
    if not candidates or not tokens(question) or limit < 1:
        return [], 'bm25', 'not_needed'
    keyword = lexical(question, subject, level, max(limit, 2))
    ranked, state = semantic.rank(question, docs, candidates)
    topic_hint = concepts.hint(question, subject, level)
    hinted = next((d for d in candidates if d['id'] == topic_hint), None)
    if diagnostics is not None:
        diagnostics.update(semantic_top=[(d['id'], round(score, 4)) for score,d in ranked[:3]],
                           margin=round(ranked[0][0]-ranked[1][0],4) if len(ranked)>1 else None,
                           concept_hint=topic_hint, embedding_state=state)
    if state != 'ready':
        return ([hinted], 'concept', state) if hinted else (keyword[:limit], 'bm25', state)
    semantic_hits = [(score,d) for score,d in ranked if score >= MIN_SIMILARITY]
    if not keyword:
        # Be conservative with semantic-only matches: an embedding is not evidence of correctness.
        if not semantic_hits or (len(ranked)>1 and ranked[0][0]-ranked[1][0] < MIN_MARGIN):
            return ([hinted], 'concept', state) if hinted else ([], 'abstain', state)
        if hinted and semantic_hits[0][1]['id'] != hinted['id']:
            return [hinted], 'concept', state
        return [semantic_hits[0][1]], 'semantic', state
    if hinted and keyword[0]['id'] != hinted['id']:
        return [hinted], 'concept', state
    if not semantic_hits:
        return keyword[:limit], 'bm25', state
    # Weighted reciprocal rank fusion. Keep an explicit lexical match as an anchor.
    scores = {d['id']: 2/(10+i) for i,d in enumerate(keyword,1)}
    for i,(_,d) in enumerate(semantic_hits[:3],1):
        scores[d['id']] = scores.get(d['id'],0) + 1/(10+i)
    ranked_docs = sorted((d for d in candidates if d['id'] in scores), key=lambda d:scores[d['id']], reverse=True)
    return ranked_docs[:limit], 'hybrid', state


def retrieve(question: str, subject: str, level: str, limit: int = 2):
    docs, method, _ = search(question, subject, level, limit)
    return [dict(d, retrieval_method=method) for d in docs]
