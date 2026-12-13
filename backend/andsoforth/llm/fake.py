"""Fake Mistral client for tests and dry runs: no network, no cost.

Responses are queued per pipeline step. A response can be a string (sent
as the model's content), a dict/list or Pydantic model (serialised to
JSON), or a callable `(request) -> any of those`.
"""
import json
from collections import defaultdict, deque
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from .client import ChatRequest, ChatResult, MistralError, Usage

Response = str | dict | list | BaseModel | Callable[[ChatRequest], Any]


class FakeMistralClient:
    def __init__(
        self,
        responses: dict[str, list[Response]] | None = None,
        *,
        ocr_response: dict[str, Any] | None = None,
        model_used: str = "fake-large",
    ):
        self._queues: dict[str, deque[Response]] = defaultdict(deque)
        for step, items in (responses or {}).items():
            self._queues[step].extend(items)
        self._ocr = ocr_response
        self._model_used = model_used
        self.requests: list[ChatRequest] = []
        self.ocr_calls: list[tuple[int, str]] = []

    def add(self, step: str, *items: Response) -> None:
        self._queues[step].extend(items)

    def chat(self, request: ChatRequest) -> ChatResult:
        self.requests.append(request)
        queue = self._queues.get(request.step)
        if not queue:
            raise MistralError(f"FakeMistralClient: no response queued for step {request.step!r}")
        item = queue.popleft()
        if callable(item) and not isinstance(item, BaseModel):
            item = item(request)
        if isinstance(item, BaseModel):
            content = item.model_dump_json()
        elif isinstance(item, (dict, list)):
            content = json.dumps(item, ensure_ascii=False)
        else:
            content = str(item)
        prompt_chars = sum(len(m.get("content", "")) for m in request.messages)
        return ChatResult(
            content=content,
            model=self._model_used,
            usage=Usage(prompt_tokens=prompt_chars // 4, completion_tokens=len(content) // 4),
            finish_reason="stop",
        )

    def ocr(self, pdf: bytes, model: str) -> dict[str, Any]:
        self.ocr_calls.append((len(pdf), model))
        if self._ocr is None:
            raise MistralError("FakeMistralClient: no OCR response configured")
        return self._ocr

    def requests_for(self, step: str) -> list[ChatRequest]:
        return [r for r in self.requests if r.step == step]
