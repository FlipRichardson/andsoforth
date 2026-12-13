"""Per-episode record of every LLM call: data/episodes/<id>/llm_log/.

One JSON file per attempt, numbered in call order:
    001_brief_a1.json, 002_plan_a1.json, 003_plan_a2.json, ...
Each holds the full prompt, the response, model (requested and used),
temperature, tokens, duration and, if any, the validation error.
"""
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .client import ChatRequest, ChatResult


@dataclass
class LogTotals:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LlmLog:
    def __init__(self, folder: Path):
        self.folder = folder

    def _next_number(self) -> int:
        numbers = [int(m.group(1)) for p in self.folder.glob("*.json") if (m := re.match(r"(\d+)_", p.name))]
        return max(numbers, default=0) + 1

    def write(
        self,
        request: ChatRequest,
        *,
        attempt: int,
        result: ChatResult | None = None,
        error: str | None = None,
        label: str = "",
    ) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        name = request.step or "call"
        if label:
            name += f"_{re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-')}"
        path = self.folder / f"{self._next_number():03d}_{name}_a{attempt}.json"
        entry: dict[str, Any] = {
            "step": request.step,
            "label": label,
            "attempt": attempt,
            "time": datetime.now(UTC).isoformat(timespec="seconds"),
            "model_requested": request.model,
            "model_used": result.model if result else None,
            "temperature": request.temperature,
            "response_format": _schema_name(request.response_format),
            "messages": request.messages,
            "response": result.content if result else None,
            "finish_reason": result.finish_reason if result else None,
            "usage": {
                "prompt_tokens": result.usage.prompt_tokens,
                "completion_tokens": result.usage.completion_tokens,
            } if result else None,
            "usage_raw": result.usage_raw if result else None,
            "other_content": result.other_content if result and result.other_content else None,
            "duration_s": round(result.duration_s, 2) if result else None,
            "error": error,
        }
        path.write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def totals(self) -> LogTotals:
        t = LogTotals()
        for path in sorted(self.folder.glob("*.json")):
            entry = json.loads(path.read_text(encoding="utf-8"))
            t.calls += 1
            usage = entry.get("usage") or {}
            t.prompt_tokens += usage.get("prompt_tokens", 0)
            t.completion_tokens += usage.get("completion_tokens", 0)
        return t


def _schema_name(response_format: dict[str, Any] | None) -> str | None:
    if not response_format:
        return None
    return (response_format.get("json_schema") or {}).get("name") or response_format.get("type")
