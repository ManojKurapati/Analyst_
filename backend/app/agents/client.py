import asyncio
import json
import logging
import re
from functools import lru_cache
from typing import Awaitable, Callable, Type, TypeVar

import anthropic
from pydantic import BaseModel

from app.config import get_settings

OPUS_MODEL = "claude-opus-4-7"
HAIKU_MODEL = "claude-haiku-4-5"

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)
R = TypeVar("R")


@lru_cache
def get_anthropic_client() -> anthropic.AsyncAnthropic:
    """Singleton async Anthropic client — never instantiate per-request."""
    settings = get_settings()
    return anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)


async def with_retry(
    coro_fn: Callable[[], Awaitable[R]],
    retries: int = 3,
    base_delay: float = 1.0,
) -> R:
    """Retry on Anthropic rate limits with exponential backoff."""
    for attempt in range(retries):
        try:
            return await coro_fn()
        except anthropic.RateLimitError:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(base_delay * (2 ** attempt))
    raise RuntimeError("with_retry exhausted without returning")


async def safe_agent_call(
    coro: Awaitable[R], fallback: R, agent_name: str
) -> R:
    """Wrap an agent call — log on failure, return fallback instead of crashing."""
    try:
        return await coro
    except Exception as e:
        logger.exception("[%s] failed: %s", agent_name, e)
        return fallback


async def call_agent_for_json(
    system_prompt: str,
    user_message: str,
    response_model: Type[T],
    model: str = HAIKU_MODEL,
    max_tokens: int = 4096,
) -> T:
    """Call Claude and parse the response as a Pydantic model. Retries on bad JSON."""
    client = get_anthropic_client()

    full_system = (
        system_prompt
        + "\n\nCRITICAL: Respond with valid JSON only. "
        "No markdown fences, no preamble, no text outside the JSON."
    )

    last_error: Exception | None = None
    raw = ""

    for attempt in range(3):
        async def _call() -> anthropic.types.Message:
            return await client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=full_system,
                messages=[{"role": "user", "content": user_message}],
            )

        response = await with_retry(_call)

        raw = "".join(
            block.text for block in response.content if block.type == "text"
        )
        raw = re.sub(r"```(?:json)?\n?", "", raw).strip()

        try:
            data = json.loads(raw)
            return response_model.model_validate(data)
        except Exception as e:
            last_error = e
            full_system += (
                f"\n\nYour previous response caused this error: {e}. Fix it."
            )

    raise ValueError(
        f"Agent failed to return valid JSON after 3 attempts: {last_error}\n"
        f"Raw: {raw[:500]}"
    )
