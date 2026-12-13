"""Structured output: Mistral with a JSON schema, validated by Pydantic.

On a validation failure the exact error goes back to the model with its
previous answer, up to `max_retries` times (SPEC 5). Every attempt is logged.
"""
import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from .client import ChatRequest, LlmClient, MistralError
from .log import LlmLog

T = TypeVar("T", bound=BaseModel)


class LlmValidationError(MistralError):
    """The model's output still did not validate after all retries."""


def response_format_for(schema: type[BaseModel]) -> dict:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": schema.__name__,
            "schema": schema.model_json_schema(),
            "strict": True,
        },
    }


def _feedback(error: str) -> str:
    return (
        "Your previous answer did not match the required JSON schema.\n"
        f"<validation_error>\n{error}\n</validation_error>\n"
        "Return the complete corrected JSON object only, with no text around it."
    )


def chat_json(
    client: LlmClient,
    schema: type[T],
    messages: list[dict[str, str]],
    *,
    step: str,
    model: str,
    temperature: float,
    log: LlmLog | None = None,
    label: str = "",
    max_retries: int = 2,
    context: dict | None = None,
) -> T:
    """`context` is passed to Pydantic validators (info.context), e.g. the
    episode's arc or the brief's fact IDs; their errors go back to the model."""
    conversation = list(messages)
    last_error = ""
    for attempt in range(1, max_retries + 2):
        request = ChatRequest(
            messages=list(conversation),
            model=model,
            temperature=temperature,
            response_format=response_format_for(schema),
            step=step,
        )
        try:
            result = client.chat(request)
        except MistralError as exc:
            if log:
                log.write(request, attempt=attempt, error=str(exc), label=label)
            raise

        try:
            parsed = schema.model_validate_json(result.content, context=context)
        except ValidationError as exc:
            last_error = _readable(exc)
            if log:
                log.write(request, attempt=attempt, result=result, error=last_error, label=label)
            conversation += [
                {"role": "assistant", "content": result.content},
                {"role": "user", "content": _feedback(last_error)},
            ]
            continue

        if log:
            log.write(request, attempt=attempt, result=result, label=label)
        return parsed

    raise LlmValidationError(
        f"step {step!r}: output did not validate after {max_retries + 1} attempts:\n{last_error}"
    )


def _readable(exc: ValidationError) -> str:
    """Compact, model-friendly error list (location: message)."""
    lines = []
    for err in exc.errors(include_url=False):
        loc = ".".join(str(p) for p in err["loc"]) or "(root)"
        lines.append(f"- {loc}: {err['msg']}")
    if not lines:
        return str(exc)
    if any(e["type"] == "json_invalid" for e in exc.errors()):
        lines.append("- The answer must be a single valid JSON object.")
    return "\n".join(lines[:30])


def dumps(obj: BaseModel | dict | list) -> str:
    """JSON for prompts and files: readable, UTF-8, stable."""
    if isinstance(obj, BaseModel):
        obj = obj.model_dump(mode="json")
    return json.dumps(obj, ensure_ascii=False, indent=2)
