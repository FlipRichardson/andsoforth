"""Mistral audio API: TTS with retries. The API key is never printed or logged."""
import base64
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

TTS_URL = "https://api.mistral.ai/v1/audio/speech"
TTS_MODEL = "voxtral-mini-tts-3-0"
RETRY_CODES = (429, 500, 502, 503, 504)

_key_cache = None


class ApiError(RuntimeError):
    def __init__(self, code, detail):
        super().__init__(f"HTTP {code}: {detail}")
        self.code = code
        self.detail = detail


def api_key():
    """MISTRAL_API_KEY from the environment, else from .env (cwd or project root)."""
    global _key_cache
    if _key_cache:
        return _key_cache
    key = os.environ.get("MISTRAL_API_KEY")
    if not key:
        for env in (Path.cwd() / ".env", Path(__file__).resolve().parent.parent / ".env"):
            if env.is_file():
                for line in env.read_text(encoding="utf-8").splitlines():
                    name, sep, value = line.strip().partition("=")
                    if sep and name.strip() == "MISTRAL_API_KEY":
                        key = value.strip().strip('"').strip("'")
                        break
            if key:
                break
    if not key:
        sys.exit("MISTRAL_API_KEY is not set (environment or .env).")
    _key_cache = key
    return key


def post_json(url, body, timeout=180, attempts=7, say=print):
    """POST JSON with exponential backoff on 429/5xx and network errors."""
    data = json.dumps(body).encode()
    for attempt in range(attempts):
        req = urllib.request.Request(url, data=data, method="POST", headers={
            "Authorization": f"Bearer {api_key()}", "Content-Type": "application/json"})
        last = attempt == attempts - 1
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as err:
            detail = err.read().decode(errors="replace")[:500]
            if err.code in RETRY_CODES and not last:
                wait = min(60.0, 2.0 * 2 ** attempt) * random.uniform(0.8, 1.2)
                say(f"    HTTP {err.code}, retry {attempt + 1}/{attempts - 1} in {wait:.0f} s")
                time.sleep(wait)
                continue
            raise ApiError(err.code, detail)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            if not last:
                wait = min(60.0, 2.0 * 2 ** attempt)
                say(f"    network error ({err}), retry in {wait:.0f} s")
                time.sleep(wait)
                continue
            raise ApiError(0, f"network error: {err}")


def tts(text, voice_id, history=None, params=None, say=print):
    """Return WAV bytes. `params` holds optional fields (expressiveness, phoneme_hints)."""
    body = {"model": TTS_MODEL, "input": text, "voice_id": voice_id, "response_format": "wav"}
    if history:
        body["conversation_history"] = history
    body.update(params or {})
    payload = post_json(TTS_URL, body, say=say)
    return base64.b64decode(payload["audio_data"])
