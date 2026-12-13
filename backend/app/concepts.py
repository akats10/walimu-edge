"""Small, explicit curriculum vocabulary bridge, not an embedding model."""
import re

# Co-occurring terms are required to avoid routing every mention of e.g. water.
RULES = {
    'Physics': [
        ('PHY-04', r'\b(aroma|scent|smell|odou?r|perfume)\b', r'\b(spread\w*|drift\w*|travel\w*|room|indoors|air|house|across)\b'),
        ('PHY-01', r'\b(vessel|ship|boat|canoe)\b', r'\b(float\w*|sink\w*|lake|water|afloat|surface)\b'),
        ('PHY-06', r'\b(spoon|metal|handle|rod|pan|utensil)\b', r'\b(hot|warm\w*|heat\w*|tea|conduct\w*)\b'),
        ('PHY-02', r'\b(weigh\w*|weight|heav\w*|light\w*|gravity)\b', r'\b(moon|planet|gravity)\b'),
        ('PHY-07', r'\b(bridge\w*|rail\w*|metal)\b', r'\b(gaps?|expand\w*|expansion|contract\w*)\b'),
    ],
    'Mathematics': [
        ('MAT-13', r'\b(shopkeeper|trader|merchant|seller|vendor|business)\b', r'\b(buy\w*|bought|sell\w*|sold|profit|loss|revenue)\b'),
        ('MAT-01', r'\b(quarter|half|third|fifth|fraction)\b', r'\bof\b'),
        ('MAT-07', r'\b(next|continue|following|missing)\b', r'\d+\s*,\s*-?\d+\s*,\s*-?\d+'),
    ],
}


def hint(question, subject, level):
    if level != 'S1':
        return None
    found = {topic for topic, a, b in RULES.get(subject, [])
             if re.search(a, question, re.I) and re.search(b, question, re.I)}
    return next(iter(found)) if len(found) == 1 else None
