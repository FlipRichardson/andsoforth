"""Mistral HTTP client (chat completions and OCR) on httpx.

The API key is used only to build the Authorization header. It never
appears in exceptions, logs or return values. Retries with exponential
backoff on 429, 5xx and network errors; Retry-After is honoured.
"""
import base64
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx
from pydantic import SecretStr

API_BASE = "https://api.mistral.ai/v1"
RETRY_STATUS = {429, 500, 502, 503, 504}


class MistralError(RuntimeError):
    """An API call failed. The message holds status and a truncated body, never headers."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class LlmTruncatedError(MistralError):
    """The model stopped because of the token limit; the output is incomplete."""


@dataclass(frozen=True)
class ChatRequest:
    messages: list[dict[str, str]]
    model: str
    temperature: float
    response_format: dict[str, Any] | None = None
    max_tokens: int | None = None
    # Which pipeline step asks; not sent to the API. The fake client uses it.
    step: str = ""


@dataclass(frozen=True)
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(frozen=True)
class ChatResult:
    content: str
    model: str
    usage: Usage
    finish_reason: str | None = None
    duration_s: float = 0.0
    # Non-text content chunks (e.g. reasoning), kept for the log, never parsed.
    other_content: list[Any] = field(default_factory=list, repr=False)
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def usage_raw(self) -> dict[str, Any]:
        return self.raw.get("usage") or {}


class LlmClient(Protocol):
    def chat(self, request: ChatRequest) -> ChatResult: ...

    def ocr(self, pdf: bytes, model: str) -> dict[str, Any]: ...


class MistralClient:
    def __init__(
        self,
        api_key: SecretStr,
        *,
        timeout_s: float = 300,
        max_attempts: int = 6,
        base_url: str = API_BASE,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if api_key is None or not api_key.get_secret_value():
            raise MistralError("MISTRAL_API_KEY is not set (environment or .env).")
        self._key = api_key
        self._max_attempts = max_attempts
        self._sleep = sleep
        self._http = httpx.Client(base_url=base_url, timeout=timeout_s, transport=transport)

    def __repr__(self) -> str:
        return f"MistralClient(base_url={str(self._http.base_url)!r})"

    def close(self) -> None:
        self._http.close()

    # -- public API -------------------------------------------------------

    def chat(self, request: ChatRequest) -> ChatResult:
        body: dict[str, Any] = {
            "model": request.model,
            "messages": request.messages,
            "temperature": request.temperature,
        }
        if request.response_format is not None:
            body["response_format"] = request.response_format
        if request.max_tokens is not None:
            body["max_tokens"] = request.max_tokens

        started = time.monotonic()
        data = self._post("/chat/completions", body)
        duration = time.monotonic() - started

        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise MistralError(f"unexpected chat response shape: {str(data)[:300]}") from exc
        other: list[Any] = []
        if isinstance(content, list):  # content chunks: text, and possibly reasoning
            texts = []
            for part in content:
                if isinstance(part, dict) and part.get("type", "text") == "text":
                    texts.append(part.get("text", ""))
                else:
                    other.append(part)
            content = "".join(texts)
        usage = data.get("usage") or {}
        result = ChatResult(
            content=content or "",
            model=data.get("model", request.model),
            usage=Usage(usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)),
            finish_reason=choice.get("finish_reason"),
            duration_s=duration,
            other_content=other,
            raw=data,
        )
        if result.finish_reason == "length":
            raise LlmTruncatedError(
                f"output hit the token limit ({result.usage.completion_tokens} tokens) in step {request.step!r}"
            )
        return result

    def ocr(self, pdf: bytes, model: str) -> dict[str, Any]:
        """Mistral OCR on a PDF given as bytes. Returns the raw response (pages[].markdown, ...)."""
        data_url = "data:application/pdf;base64," + base64.b64encode(pdf).decode("ascii")
        body = {
            "model": model,
            "document": {"type": "document_url", "document_url": data_url},
            "include_image_base64": False,
        }
        return self._post("/ocr", body)

    # -- transport ----------------------------------------------------------

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._key.get_secret_value()}"}
        for attempt in range(1, self._max_attempts + 1):
            last = attempt == self._max_attempts
            try:
                resp = self._http.post(path, json=body, headers=headers)
            except (httpx.ReadTimeout, httpx.WriteTimeout, httpx.RemoteProtocolError) as exc:
                # The request reached Mistral, which may still be generating (and billing) the answer.
                # Retrying would pay again for the same work: fail instead, so a resume decides.
                # (2026-12-15: a fact check longer than the timeout was retried and paid several times.)
                raise MistralError(f"no complete answer on {path} within {self._http.timeout.read} s "
                                   f"({type(exc).__name__}); not retried, because the request may still be "
                                   f"billed. Raise llm.timeout_s in config/pipeline.yaml if calls are this long.") from None
            except httpx.TransportError as exc:
                if last:
                    raise MistralError(f"network error on {path}: {type(exc).__name__}") from None
                self._sleep(self._backoff(attempt))
                continue

            if resp.status_code < 400:
                try:
                    return resp.json()
                except ValueError:
                    raise MistralError(f"non-JSON response from {path}", resp.status_code) from None

            detail = resp.text[:500]
            if resp.status_code in RETRY_STATUS and not last:
                self._sleep(self._retry_after(resp) or self._backoff(attempt))
                continue
            raise MistralError(f"HTTP {resp.status_code} on {path}: {detail}", resp.status_code)
        raise AssertionError("unreachable")  # pragma: no cover

    @staticmethod
    def _backoff(attempt: int) -> float:
        return min(60.0, 2.0 ** attempt) + random.uniform(0, 1)

    @staticmethod
    def _retry_after(resp: httpx.Response) -> float | None:
        value = resp.headers.get("retry-after")
        try:
            return min(120.0, float(value)) if value else None
        except ValueError:
            return None
