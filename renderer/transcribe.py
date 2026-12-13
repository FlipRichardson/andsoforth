"""Back-transcription with Voxtral Transcribe and word error rate against the script."""
import json
import re
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from . import api
from .store import sha256

STT_URL = "https://api.mistral.ai/v1/audio/transcriptions"
# The docs name the model inconsistently; the first one the API accepts is used.
STT_MODELS = ["voxtral-mini-transcribe-3", "voxtral-mini-transcribe-3-0", "voxtral-mini-latest"]

NUMBER_WORDS = set(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy "
    "eighty ninety hundred thousand million billion trillion point".split())
INTERJECTIONS = set("ha hah haha heh huh hm hmm mm mhm mmhm uh um oh ah eh".split())
EXPAND = {"gonna": "going to", "wanna": "want to", "gotta": "got to", "kinda": "kind of"}


class Transcriber:
    def __init__(self, cache_root, log=print):
        self.dir = Path(cache_root) / "stt"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.log = log
        self.model = None
        self.audio_seconds = 0.0

    def _post(self, wav, model, terms=()):
        boundary = uuid.uuid4().hex
        parts = []
        fields = [("model", model), ("language", "en")] + [("context_bias", t) for t in terms]
        for name, value in fields:
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
                         f'\r\n\r\n{value}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                     f'filename="take.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
        body = b"".join(parts) + wav + f"\r\n--{boundary}--\r\n".encode()
        for attempt in range(5):
            req = urllib.request.Request(STT_URL, data=body, method="POST", headers={
                "Authorization": f"Bearer {api.api_key()}",
                "Content-Type": f"multipart/form-data; boundary={boundary}"})
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    return json.loads(resp.read())
            except urllib.error.HTTPError as err:
                detail = err.read().decode(errors="replace")[:300]
                if err.code in api.RETRY_CODES and attempt < 4:
                    import time
                    time.sleep(2 * 2 ** attempt)
                    continue
                raise api.ApiError(err.code, detail)

    def text(self, wav, terms=()):
        """Transcript of WAV bytes (cached by audio hash and bias terms)."""
        h = sha256(wav + "|".join(terms).encode()) if terms else sha256(wav)
        path = self.dir / f"{h}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))["text"]
        models = [self.model] if self.model else STT_MODELS
        last = None
        for model in models:
            try:
                res = self._post(wav, model, terms)
            except api.ApiError as err:
                last = err
                if err.code in (400, 404, 422) and "model" in err.detail.lower():
                    self.log(f"    transcription model {model} not accepted, trying next")
                    continue
                raise
            if self.model != model:
                self.model = model
                self.log(f"    transcription model: {model}")
            secs = (res.get("usage") or {}).get("prompt_audio_seconds") or 0
            self.audio_seconds += secs
            path.write_text(json.dumps({"model": model, "text": res.get("text", ""),
                                        "usage": res.get("usage")}, ensure_ascii=False),
                            encoding="utf-8")
            return res.get("text", "")
        raise last


def _tokens(text):
    text = re.sub(r"\[[^\]]*\]", " ", text.lower())
    text = re.sub(r"(\d)[.,](\d)", r"\1\2", text)          # 1.4 -> 14 (one number token)
    text = text.replace("%", " percent")
    words = re.findall(r"[a-z0-9']+", text.replace("-", " "))
    words = " ".join(EXPAND.get(w.strip("'"), w.strip("'")) for w in words).split()
    out = []
    for w in words:
        if w in INTERJECTIONS:
            continue
        is_num = w.isdigit() or w in NUMBER_WORDS
        if is_num:
            if not (out and out[-1] == "<num>"):
                out.append("<num>")
        elif w:
            out.append(w)
    return out


def word_errors(script_text, transcript):
    """(WER, missing words, extra words) with number runs collapsed to one token."""
    ref, hyp = _tokens(script_text), _tokens(transcript)
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1,
                          d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]))
    i, j, missing, extra = n, m, [], []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            if ref[i - 1] != hyp[j - 1]:
                missing.append(ref[i - 1])
                extra.append(hyp[j - 1])
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            missing.append(ref[i - 1])
            i -= 1
        else:
            extra.append(hyp[j - 1])
            j -= 1
    return d[n][m] / max(1, n), missing[::-1], extra[::-1]
