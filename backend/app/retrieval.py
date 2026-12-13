"""Small, offline curriculum-aware BM25 baseline. No embedding service required."""
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'lessons.json'
STOP = set('what is are the a an of to in on for me explain how does do why can please and with it my this that give another example about tell could would should i you your s1 senior one using use show understand difference between find calculate answer question help work out'.split())

def tokens(text: str):
    return [t for t in re.findall(r'[^\W_]+', text.lower()) if t not in STOP]

@lru_cache(maxsize=1)
def _read_lessons(version):
    return json.loads(DATA.read_text(encoding='utf-8'))

def lessons():
    return _read_lessons((DATA.stat().st_mtime_ns, DATA.stat().st_size))

def retrieve(question: str, subject: str, level: str, limit: int = 2):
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
