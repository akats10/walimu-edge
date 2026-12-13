"""Explicit, optional translation routes. Never silently use the network."""
import re
import httpx
from fastapi import HTTPException
from . import language

MODEL = 'walimu-luganda:latest'
OLLAMA = 'http://127.0.0.1:11434'
NAMES = {'eng': 'English', 'lug': 'Luganda'}
# Preserve delimited mathematical expressions and local source IDs verbatim.
PROTECTED = re.compile(r'(\$\$[\s\S]*?\$\$|\$[^$\n]+\$|\[(?:MAT|PHY)-\d+\])')


# Preserve signs, decimal/grouping punctuation, superscripts and common STEM units.
# Exact textual matching is intentionally conservative, not semantic validation.
NUMBER = re.compile(
    r'[+−-]?(?:\d+(?:[.,]\d+)*|[²³¹⁰⁴⁵⁶⁷⁸⁹]+)(?:[²³¹⁰⁴⁵⁶⁷⁸⁹]+)?'
    r'(?:[ \t]*(?:kg/m[³3]|g/cm[³3]|N/kg|m/s[²2]?|cm[²³23]|m[²³23]|'
    r'kg|mg|mm|cm|km|mL|ml|kJ|kW|Hz|Pa|°C|°F|UGX|g|m|s|N|J|W|V|A|K|L|%)(?![\w/]))?'
)
MARKER = re.compile(r'\[\[WALIMU[A-Z]{2}\]\]')


def numeric_text(text):
    return [re.sub(r'[ \t]+', '', m.group()) for m in NUMBER.finditer(text)]


def masked_retry(fn, text, source, target):
    # Do not trust a model to copy placeholders: validate before restoring.
    if '[[WALIMU' in text:
        return None
    mapping = {}
    def mask(match):
        i = len(mapping)
        key = f'[[WALIMU{chr(65 + i // 26)}{chr(65 + i % 26)}]]'
        mapping[key] = match.group()
        return key
    if len(list(NUMBER.finditer(text))) > 40:
        return None
    masked = NUMBER.sub(mask, text)
    if not mapping:
        return None
    result = fn(masked, source, target)
    if MARKER.findall(result) != list(mapping) or numeric_text(result):
        return None
    restored = MARKER.sub(lambda m: mapping[m.group()], result)
    if '[[WALIMU' in MARKER.sub('', result):
        return None
    return restored if numeric_text(restored) == numeric_text(text) else None


def ready():
    try:
        with httpx.Client(timeout=2, trust_env=False) as client:
            r = client.get(OLLAMA + '/api/tags')
            r.raise_for_status()
            return any(m.get('name') == MODEL for m in r.json()['models'])
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return False


def local_translate(text, source, target):
    a, b = NAMES[source], NAMES[target]
    instruction = (f'Act as a professional {a}-to-{b} translator. Preserve meaning, '
                   f'grammar and terminology. Return only the {b} translation. Preserve numeric values and units.')
    if MARKER.search(text):
        instruction += ' Copy every [[WALIMU...]] marker exactly, once and in its original order.'
    payload = {'model': MODEL, 'stream': False, 'think': False, 'keep_alive': 0,
               'options': {'num_ctx': 2048, 'num_predict': 768, 'temperature': 0},
               'messages': [
                   {'role': 'system', 'content': instruction},
                   {'role': 'user', 'content': f'Please translate the following {a} text into {b}: {text}\n\nTranslation:'}]}
    try:
        with httpx.Client(timeout=httpx.Timeout(120, connect=3), trust_env=False) as client:
            r = client.post(OLLAMA + '/api/chat', json=payload)
            r.raise_for_status()
            data = r.json()
            result = data['message']['content'].strip()
            if not result or data.get('done_reason') == 'length':
                raise ValueError('incomplete translation')
            return result
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, 'Local Luganda model unavailable or incomplete. Check Ollama and the walimu-luganda model. No text was sent online.')


def translate(text, source, target, provider):
    if source == target:
        raise HTTPException(400, 'Choose different input and output languages.')
    if provider == 'local' and not ready():
        raise HTTPException(503, 'Install walimu-luganda in Ollama first. No text was sent online.')
    fn = local_translate if provider == 'local' else language.translate_between
    parts = PROTECTED.split(text)
    # Avoid many sequential model calls on a low-memory laptop.
    if sum(bool(p.strip()) for p in parts[::2]) > 8:
        raise HTTPException(422, 'Too many separate text passages. Translate a shorter excerpt.')
    for i in range(0, len(parts), 2):
        p = parts[i]
        if not p.strip() or not any(c.isalpha() for c in p):
            continue
        translated = fn(p.strip(), source, target)
        # A conservative numeric guard, not a guarantee of semantic correctness.
        if numeric_text(p) != numeric_text(translated):
            # One retry, local only: do not increase remote disclosures/costs.
            translated = masked_retry(fn, p.strip(), source, target) if provider == 'local' else None
            if translated is None:
                raise HTTPException(422, 'Could not preserve numbers or units. The English answer is unchanged. Try a shorter passage without complex notation.')
        parts[i] = p[:len(p)-len(p.lstrip())] + translated + p[len(p.rstrip()):]
    return ''.join(parts)
