import json
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'lessons.json'
STOP = set('what is are the a an of to in on for me explain how does do why can please and with it my this that'.split())

def tokens(text: str):
    return [t for t in re.findall(r'[^\W_]+', text.lower()) if t not in STOP]

def lessons():
    return json.loads(DATA.read_text(encoding='utf-8'))

def retrieve(question: str, subject: str, level: str, limit: int = 2):
    docs = [d for d in lessons() if d['subject'] == subject and d['level'] == level]
    query = set(tokens(question))
    if not docs or not query:
        return []
    bags = [Counter(tokens(d['topic'] + ' ' + d['keywords'] + ' ' + d['text'])) for d in docs]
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
    return [d for _, d in sorted(scores, key=lambda pair: pair[0], reverse=True)[:limit]]
