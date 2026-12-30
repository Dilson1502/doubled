"""Talk to OpenRouter, or to any provider with the same format as OpenAI."""

from collections.abc import Mapping
import time
from typing import Any
from typing import Final

import httpx

from src.clients.llm import errors
from src.config import settings
from src.io.schemas import llm

_CHAT_PATH = "/chat/completions"
_KEY_PATH = "/key"
_KEY_TIMEOUT_S = 5.0
_TOO_MANY_REQUESTS: Final = 429
_TIMEOUT_STATUSES = frozenset({408, 504})
_REFUSED = "content_filter"
_SCHEMA_NAME = "answer"
_MS_PER_S = 1000


def _read_wait(headers: Mapping[str, Any]) -> float | None:
    """Read how long the provider asks to wait.

    Args:
        headers: Headers of the answer, or the ones that its body repeats.

    Returns:
        Seconds, or nothing when it does not say it.
    """
    found = httpx.Headers({name: str(value) for name, value in headers.items()})
    try:
        if "Retry-After" in found:
            return max(0.0, float(found["Retry-After"]))
        if "X-RateLimit-Reset" in found:
            reset_s = float(found["X-RateLimit-Reset"]) / _MS_PER_S
            return max(0.0, reset_s - time.time())
    except ValueError:
        return None
    return None


def _build_body(
    model: str, request: llm.ChatRequest, allows_training: bool
) -> dict[str, Any]:
    """Write a request in the format of the provider.

    Args:
        model: Identifier of the model.
        request: Conversation and limits.
        allows_training: Whether the provider may train with the texts.

    Returns:
        The body, ready for JSON.
    """
    body: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": message.speaker, "content": message.content}
            for message in request.messages
        ],
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
        # Turn off the reasoning: it makes the answer slower and longer.
        "reasoning": {"enabled": False},
        # Refuse the providers that train with what the players write, unless
        # the settings accept it. A model without any other answers a 404.
        "provider": {"data_collection": "allow" if allows_training else "deny"},
    }
    if request.json_schema is not None:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": _SCHEMA_NAME,
                "strict": True,
                "schema": request.json_schema,
            },
        }
    return body


def _create_error(
    status: int, error: Mapping[str, Any] | None, headers: httpx.Headers
) -> llm.LlmError:
    """Create the error that matches an answer of the provider.

    Never include its message: it can repeat what the players wrote.

    Args:
        status: Code of the error.
        error: Its details, if there are any.
        headers: Headers of the answer.

    Returns:
        The error.
    """
    if status == _TOO_MANY_REQUESTS:
        wait_s = _read_wait(headers)
        metadata = (error or {}).get("metadata")
        repeated = metadata.get("headers") if isinstance(metadata, dict) else 0
        if wait_s is None and isinstance(repeated, dict):
            wait_s = _read_wait(repeated)
        return llm.LlmRateLimitError(wait_s)
    if status in _TIMEOUT_STATUSES:
        return errors.LlmTimeoutError(f"status {status}")
    return llm.LlmError(f"status {status}")


def _read_reply(
    body: dict[str, Any], headers: httpx.Headers, model: str
) -> llm.ChatReply:
    """Read the answer. An error can also come inside a successful one.

    Args:
        body: Content, already read from JSON.
        headers: Headers of the answer.
        model: Model that was asked for.

    Returns:
        The answer.

    Raises:
        LlmError: If the model failed or refused to answer.
        LlmInvalidAnswerError: If something is missing.
    """
    try:
        choice = {} if body.get("error") else body["choices"][0]
        error = body.get("error") or choice.get("error")
        if error:
            code = error.get("code")
            status = code if isinstance(code, int) else 0
            raise _create_error(status, error, headers)
        if choice.get("finish_reason") == _REFUSED:
            raise llm.LlmError("refused")
        text = choice["message"]["content"]
        usage = body.get("usage") or {}
        reply = llm.ChatReply(
            text=text,
            model=str(body.get("model") or model),
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
        )
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        raise errors.LlmInvalidAnswerError("unknown shape") from None
    if not isinstance(text, str) or not text.strip():
        raise errors.LlmInvalidAnswerError("empty answer")
    return reply


class OpenRouterProvider:
    """Send the conversations to OpenRouter.

    Attributes:
        model: Model that answers.
    """

    def __init__(
        self,
        llm_settings: settings.LlmSettings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Create the provider.

        Args:
            llm_settings: Address, model and key.
            transport: Replacement of the network, for the tests.
        """
        self.model = llm_settings.model
        self._allows_training = llm_settings.allows_training
        self._client = httpx.AsyncClient(
            base_url=llm_settings.base_url,
            headers={"Authorization": f"Bearer {llm_settings.api_key}"},
            transport=transport,
        )

    async def complete(self, request: llm.ChatRequest) -> llm.ChatReply:
        """Ask for the next message of a conversation, only once.

        Args:
            request: Conversation and limits.

        Returns:
            The answer.

        Raises:
            LlmError: If there is no usable answer in time.
            LlmTimeoutError: If the provider took too long.
            LlmInvalidAnswerError: If the answer cannot be read.
        """
        try:
            response = await self._client.post(
                _CHAT_PATH,
                json=_build_body(self.model, request, self._allows_training),
                timeout=request.timeout_s,
            )
        except httpx.TimeoutException:
            raise errors.LlmTimeoutError("no answer in time") from None
        except httpx.HTTPError as error:
            raise llm.LlmError(type(error).__name__) from None
        try:
            found = response.json()
        except ValueError:
            found = None
        body = found if isinstance(found, dict) else {}
        if not response.is_success:
            details = body.get("error")
            raise _create_error(
                response.status_code,
                details if isinstance(details, dict) else None,
                response.headers,
            )
        return _read_reply(body, response.headers, self.model)

    async def count_calls_left(self) -> int | None:
        """Ask how many free calls the account has left today.

        It counts what other programs spent with the same account, and asking
        it spends none.

        Returns:
            The calls, or nothing when the provider does not say it.
        """
        try:
            response = await self._client.get(_KEY_PATH, timeout=_KEY_TIMEOUT_S)
            response.raise_for_status()
            usage = response.json()["data"]["free_model_daily_requests"]
            return max(0, int(usage["remaining"]))
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return None

    async def close(self) -> None:
        """Close the connections."""
        await self._client.aclose()
