"""Take cache and character budget. Both are written to disk immediately."""
import datetime
import hashlib
import json
from pathlib import Path


def sha256(data):
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


class TakeCache:
    """One file per paid take. Key = hash of model, voice, text, params, history, take no."""

    def __init__(self, root):
        self.dir = Path(root) / "tts"
        self.dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def key(payload):
        return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False))

    def get(self, key):
        path = self.dir / f"{key}.wav"
        return path.read_bytes() if path.exists() else None

    def put(self, key, raw, meta):
        (self.dir / f"{key}.wav").write_bytes(raw)
        (self.dir / f"{key}.json").write_text(
            json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")


class BudgetExceeded(RuntimeError):
    pass


class Budget:
    """Ledger of TTS input characters per session and run (budget.json)."""

    def __init__(self, path, session, run, limit=50000, allow_over=False):
        self.path, self.session, self.run = Path(path), session, run
        self.limit, self.allow_over = limit, allow_over
        self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.data.setdefault("sessions", {}).setdefault(session, {}).setdefault(run, 0)

    @property
    def run_chars(self):
        return self.data["sessions"][self.session][self.run]

    @property
    def session_chars(self):
        return sum(self.data["sessions"][self.session].values())

    def check(self, n):
        if not self.allow_over and self.session_chars + n > self.limit:
            raise BudgetExceeded(
                f"budget: {self.session_chars} + {n} > {self.limit} characters this session")

    def add(self, n):
        self.data["sessions"][self.session][self.run] += n
        self.data["updated"] = datetime.datetime.now().isoformat(timespec="seconds")
        self.path.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
