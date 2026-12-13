"""Mistral access: HTTP client, structured output, call log and a fake for tests."""
from .client import (
    ChatRequest,
    ChatResult,
    LlmClient,
    LlmTruncatedError,
    MistralClient,
    MistralError,
    Usage,
)
from .fake import FakeMistralClient
from .log import LlmLog, LogTotals
from .structured import LlmValidationError, chat_json, dumps, response_format_for

__all__ = [
    "ChatRequest",
    "ChatResult",
    "FakeMistralClient",
    "LlmClient",
    "LlmLog",
    "LlmTruncatedError",
    "LlmValidationError",
    "LogTotals",
    "MistralClient",
    "MistralError",
    "Usage",
    "chat_json",
    "dumps",
    "response_format_for",
]


def client_from_settings() -> MistralClient:
    """The real client, configured from settings and config/pipeline.yaml."""
    from ..config import get_config
    from ..settings import get_settings

    return MistralClient(
        get_settings().mistral_api_key,
        timeout_s=get_config().pipeline.llm.timeout_s,
    )
