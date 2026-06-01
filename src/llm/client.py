"""Thin wrapper around the Anthropic Python SDK.

Deliberately avoids LangChain abstractions. The raw SDK gives full control
over message formatting, token counting, and error handling — exactly what
interviewers want to see.
"""

import anthropic
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import settings

logger = structlog.get_logger(__name__)

_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    """Return a module-level Anthropic client (lazy singleton)."""
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


@retry(
    retry=retry_if_exception_type(
        (anthropic.RateLimitError, anthropic.APIConnectionError)
    ),
    wait=wait_exponential(multiplier=1, min=1, max=30),
    stop=stop_after_attempt(3),
    before_sleep=lambda info: logger.warning(
        "retrying_llm_call",
        attempt=info.idle_for,
        exception=str(info.outcome.exception()),
    ),
)
def call_llm(
    system_prompt: str,
    user_message: str,
    *,
    max_tokens: int = 1024,
    temperature: float = 0.0,
    model: str | None = None,
) -> str:
    """Send a single-turn message to Claude and return the text response.

    Args:
        system_prompt: The system-level instruction.
        user_message: The user turn content.
        max_tokens: Maximum tokens in the response.
        temperature: Sampling temperature (0 = deterministic).
        model: Override the default model from settings.

    Returns:
        The assistant's text reply.

    Raises:
        anthropic.APIError: On non-retryable API failures.
    """
    client = get_client()
    model = model or settings.anthropic_model

    logger.debug(
        "llm_call_start",
        model=model,
        system_len=len(system_prompt),
        user_len=len(user_message),
        max_tokens=max_tokens,
    )

    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )

    text = response.content[0].text
    usage = response.usage

    logger.debug(
        "llm_call_end",
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        stop_reason=response.stop_reason,
    )

    return text
