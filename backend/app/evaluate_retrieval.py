"""Run a small authored retrieval smoke benchmark against a real local index."""
import time
from .retrieval import lexical, search, lessons
from .semantic import index

CASES = [
    ('Physics', 'PHY-04', 'Aroma drifting indoors'),
    ('Physics', 'PHY-01', 'Why can a huge vessel stay above the lake?'),
    ('Physics', 'PHY-06', 'Why does a metal spoon get hot in tea?'),
    ('Physics', 'PHY-07', 'Why do bridges have gaps between sections?'),
    ('Physics', 'PHY-02', 'Why would I weigh less on the moon?'),
    ('Physics', 'PHY-08', 'How does a mirror make an image?'),
    ('Mathematics', 'MAT-13', 'A shopkeeper buys goods and sells them for more money'),
    ('Mathematics', 'MAT-01', 'One quarter of eighty pupils'),
    ('Mathematics', 'MAT-07', 'What comes next in 3, 6, 9, 12?'),
    ('Mathematics', 'MAT-02', 'How do I find the unknown in an equation?'),
    ('Physics', None, 'Who won the football match?'),
    ('Mathematics', None, 'How do dinosaurs reproduce?'),
]


def main():
    _, state = index(lessons())
    if state != 'ready':
        raise SystemExit('Build the semantic index first: python -m app.semantic')
    totals = [0, 0]
    for subject, expected, question in CASES:
        start = time.perf_counter()
        base = lexical(question, subject, 'S1')
        diagnostic = {}
        improved, method, status = search(question, subject, 'S1', diagnostics=diagnostic)
        if status == 'embedding_unavailable':
            raise SystemExit('Local embedding request failed; benchmark stopped.')
        a = base[0]['id'] if base else None
        b = improved[0]['id'] if improved else None
        totals[0] += a == expected
        totals[1] += b == expected
        print(f'{question}\n  expected={expected} BM25={a} combined={b} ({method}, {1000*(time.perf_counter()-start):.0f} ms)')
        print(f'  semantic top={diagnostic.get("semantic_top")} margin={diagnostic.get("margin")} concept={diagnostic.get("concept_hint")}')
    print(f'Expected top-1 or abstention: BM25 {totals[0]}/{len(CASES)}, combined {totals[1]}/{len(CASES)}')
    print('Authored smoke cases, not independent evidence of educational accuracy.')


if __name__ == '__main__':
    main()
