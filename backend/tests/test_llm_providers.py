"""Test the adapters of the model, without calling anybody."""

import asyncio
from collections.abc import Callable
import dataclasses
import json
import time

import httpx
import pytest

from src.clients.llm import catalog
from src.clients.llm import cloudflare
from src.clients.llm import errors
from src.clients.llm import openrouter
from src.clients.llm import simulated
from src.config import settings
from src.io.schemas import ai
from src.io.schemas import llm

_KEY = "secret-key"
_REQUEST = llm.ChatRequest(
    messages=(
        llm.ChatMessage("system", "Rules"),
        llm.ChatMessage("user", "Private text"),
    ),
    max_tokens=50,
    temperature=0.5,
    timeout_s=2,
    json_schema={"type": "object"},
)
_ANSWER = {
    "model": "some/model",
    "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 3},
}


def _create_settings(provider: str = "openrouter") -> settings.LlmSettings:
    """Create settings of a model.

    Args:
        provider: Name of the adapter.

    Returns:
        The settings.
    """
    return settings.LlmSettings(
        provider, "https://llm.test/api/v1", "some/model", 18, 50, 40, _KEY
    )


def _complete(
    respond: Callable[[httpx.Request], httpx.Response],
) -> llm.ChatReply:
    """Send a request to an invented server.

    Args:
        respond: Gives the answer of the server.

    Returns:
        What the adapter understood.
    """
    provider = openrouter.OpenRouterProvider(
        _create_settings(), httpx.MockTransport(respond)
    )
    return asyncio.run(provider.complete(_REQUEST))


def test_the_request_has_the_format_of_the_provider() -> None:
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        """Keep the request.

        Args:
            request: What was sent.

        Returns:
            A right answer.
        """
        seen.append(request)
        return httpx.Response(200, json=_ANSWER)

    reply = _complete(answer)
    assert reply == llm.ChatReply("{}", "some/model", 12, 3)
    assert str(seen[0].url) == "https://llm.test/api/v1/chat/completions"
    assert seen[0].headers["Authorization"] == f"Bearer {_KEY}"
    body = json.loads(seen[0].content)
    assert body["messages"][1] == {"role": "user", "content": "Private text"}
    assert body["provider"] == {"data_collection": "deny"}
    assert body["reasoning"] == {"enabled": False}
    assert body["response_format"]["json_schema"]["schema"] == {
        "type": "object"
    }


@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (401, {"error": {"code": 401}}, llm.LlmError),
        (429, {"error": {"code": 429}}, llm.LlmRateLimitError),
        (429, {"error": {"metadata": "odd"}}, llm.LlmRateLimitError),
        (408, {}, errors.LlmTimeoutError),
        (500, "not an object", llm.LlmError),
        # Find the errors that come with a successful status too.
        (200, {"error": {"code": 429}}, llm.LlmRateLimitError),
        (200, {"choices": [{"error": {"code": 502}}]}, llm.LlmError),
        (200, {"choices": []}, errors.LlmInvalidAnswerError),
        (200, [], errors.LlmInvalidAnswerError),
        (
            200,
            {"choices": [{"message": {"content": None}}]},
            errors.LlmInvalidAnswerError,
        ),
        (
            200,
            {
                "choices": [
                    {
                        "finish_reason": "content_filter",
                        "message": {"content": "x"},
                    }
                ]
            },
            llm.LlmError,
        ),
    ],
)
def test_each_failure_has_its_error(
    status: int, body: object, expected: type[llm.LlmError]
) -> None:
    with pytest.raises(llm.LlmError) as caught:
        _complete(lambda _: httpx.Response(status, json=body))
    assert type(caught.value) is expected


@pytest.mark.parametrize("place", ["seconds", "header", "body"])
def test_the_wait_is_read_from_the_headers_or_the_body(place: str) -> None:
    reset = {"X-RateLimit-Reset": str(int((time.time() + 60) * 1000))}
    answer = {
        "seconds": httpx.Response(429, headers={"Retry-After": "60"}),
        "header": httpx.Response(429, headers=reset),
        "body": httpx.Response(
            429, json={"error": {"metadata": {"headers": reset}}}
        ),
    }[place]
    with pytest.raises(llm.LlmRateLimitError) as caught:
        _complete(lambda _: answer)
    assert caught.value.retry_after_s == pytest.approx(60, abs=2)


def test_a_failure_of_the_network_says_nothing_private() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        """Fail like a network that is down.

        Args:
            request: What was sent.

        Returns:
            Nothing: it always raises.

        Raises:
            ConnectError: Always.
        """
        raise httpx.ConnectError(f"{_KEY} Private text", request=request)

    with pytest.raises(llm.LlmError) as caught:
        _complete(fail)
    assert _KEY not in str(caught.value)
    assert "Private" not in str(caught.value)


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (
            httpx.Response(
                200,
                json={"data": {"free_model_daily_requests": {"remaining": 7}}},
            ),
            7,
        ),
        (httpx.Response(200, json={"data": {}}), None),
        (httpx.Response(500), None),
    ],
)
def test_the_calls_left_are_unknown_when_nobody_says_them(
    answer: httpx.Response, expected: int | None
) -> None:
    provider = openrouter.OpenRouterProvider(
        _create_settings(), httpx.MockTransport(lambda _: answer)
    )
    assert asyncio.run(provider.count_calls_left()) == expected


@pytest.mark.parametrize(
    ("allows_training", "expected"), [(False, "deny"), (True, "allow")]
)
def test_nobody_trains_without_permission(
    allows_training: bool, expected: str
) -> None:
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        """Keep the request.

        Args:
            request: What was sent.

        Returns:
            A right answer.
        """
        seen.append(request)
        return httpx.Response(200, json=_ANSWER)

    llm_settings = dataclasses.replace(
        _create_settings(), allows_training=allows_training
    )
    provider = openrouter.OpenRouterProvider(
        llm_settings, httpx.MockTransport(answer)
    )
    asyncio.run(provider.complete(_REQUEST))
    body = json.loads(seen[0].content)
    assert body["provider"] == {"data_collection": expected}


def test_cloudflare_answers_fast_or_not_at_all() -> None:
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        """Keep the request.

        Args:
            request: What was sent.

        Returns:
            A right answer.
        """
        seen.append(request)
        return httpx.Response(200, json=_ANSWER)

    provider = cloudflare.CloudflareProvider(
        _create_settings("cloudflare"), httpx.MockTransport(answer)
    )
    assert asyncio.run(provider.complete(_REQUEST)).text == "{}"
    assert seen[0].url == "https://llm.test/api/v1/chat/completions"
    assert seen[0].headers["Authorization"] == f"Bearer {_KEY}"
    body = json.loads(seen[0].content)
    assert body["options"] == {"rejectIfBusy": True}
    assert body["chat_template_kwargs"] == {"enable_thinking": False}
    # Leave out the fields that only OpenRouter knows.
    assert not {"provider", "reasoning"} & body.keys()
    assert asyncio.run(provider.count_calls_left()) is None


@pytest.mark.parametrize(
    ("code", "waits_for_tomorrow"), [(3036, True), (3040, False)]
)
def test_cloudflare_tells_a_spent_day_from_a_busy_moment(
    code: int, waits_for_tomorrow: bool
) -> None:
    body = {"success": False, "errors": [{"code": code, "message": "Private"}]}
    provider = cloudflare.CloudflareProvider(
        _create_settings("cloudflare"),
        httpx.MockTransport(lambda _: httpx.Response(429, json=body)),
    )
    with pytest.raises(llm.LlmRateLimitError) as found:
        asyncio.run(provider.complete(_REQUEST))
    assert "Private" not in str(found.value)
    wait_s = found.value.retry_after_s
    if waits_for_tomorrow:
        assert wait_s is not None
        assert 0 < wait_s <= 24 * 60 * 60
    else:
        assert wait_s is None


def test_the_catalog_chooses_by_name() -> None:
    assert isinstance(
        catalog.create_provider(_create_settings("openrouter")),
        openrouter.OpenRouterProvider,
    )
    assert isinstance(
        catalog.create_provider(_create_settings("simulated")),
        simulated.SimulatedProvider,
    )
    with pytest.raises(ValueError, match="openrouter, simulated"):
        catalog.create_provider(_create_settings("other"))


def test_the_simulated_answers_are_valid_and_repeat() -> None:
    async def ask_all() -> list[str]:
        """Ask more times than there are answers.

        Returns:
            The answers.
        """
        provider = simulated.SimulatedProvider()
        return [(await provider.complete(_REQUEST)).text for _ in range(20)]

    first = asyncio.run(ask_all())
    assert first == asyncio.run(ask_all())
    turns = [ai.AiTurn.model_validate_json(text) for text in first]
    assert {turn.speak for turn in turns} == {True, False}
