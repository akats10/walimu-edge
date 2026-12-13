"""Optional connected translation. Never called by the local tutor."""
import os
import httpx
from fastapi import HTTPException

URL = 'https://api.sunbird.ai/tasks/translate'

def configured():
    return bool(os.getenv('SUNBIRD_API_TOKEN'))

def translate(text: str):
    return translate_between(text, "eng", "lug")

def translate_between(text: str, source: str, target: str):
    token = os.getenv('SUNBIRD_API_TOKEN')
    if not token:
        raise HTTPException(503, 'Sunbird is not configured. English lessons remain available offline.')
    try:
        with httpx.Client(timeout=httpx.Timeout(35,connect=5),trust_env=False) as client:
            response = client.post(URL, headers={'Authorization':f'Bearer {token}'}, json={'source_language':source,'target_language':target,'text':text})
            response.raise_for_status()
            result = response.json()['output']['translated_text']
            if not isinstance(result,str) or not result.strip(): raise ValueError('empty translation')
    except (httpx.HTTPError,ValueError,KeyError,TypeError):
        raise HTTPException(503,'Sunbird translation unavailable. Check the internet connection and API token.')
    return result
