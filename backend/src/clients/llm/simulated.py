"""Imitate a model without calling anybody, for tests and local matches."""

import asyncio
from collections.abc import Sequence
import itertools
import json
from typing import Final

from src.io.schemas import llm

MODEL: Final = "simulated"

# Mix words that work in both languages with silences.
_TEXTS = ("jaja", "mmm", "ok", "", "jajaja", "??", "", "uff")
_PLAIN_TEXT = "ok"
_DEFAULT_REPLIES = tuple(
    json.dumps({
        "speak": bool(text),
        "text": text,
        "impostor_vote": None,
        "ai_vote": None,
    })
    for text in _TEXTS
)
# Estimate the tokens of a text from its length.
_CHARS_PER_TOKEN = 4


class SimulatedProvider:
    """Give the same answers, in the same order, in every run.

    Attributes:
        model: Fixed name, so that its calls are counted apart.
        requests: What it was asked, for the tests.
    """

    def __init__(
        self,
        replies: Sequence[str | llm.LlmError] = _DEFAULT_REPLIES,
        delay_s: float = 0.0,
    ) -> None:
        """Create the provider.

        Args:
            replies: Answers, or errors to raise. They start again at the end.
            delay_s: Seconds that each answer takes.
        """
        self.model = MODEL
        self.requests: list[llm.ChatRequest] = []
        self._replies = itertools.cycle(replies)
        self._delay_s = delay_s

    async def complete(self, request: llm.ChatRequest) -> llm.ChatReply:
        """Give the next answer.

        Args:
            request: Conversation. Only its size matters.

        Returns:
            The answer.

        Raises:
            LlmError: If the next answer is an error.
        """
        self.requests.append(request)
        reply = next(self._replies)
        await asyncio.sleep(self._delay_s)
        if isinstance(reply, llm.LlmError):
            raise reply
        text = reply if request.json_schema is not None else _PLAIN_TEXT
        read = sum(len(message.content) for message in request.messages)
        return llm.ChatReply(
            text=text,
            model=self.model,
            input_tokens=read // _CHARS_PER_TOKEN,
            output_tokens=len(text) // _CHARS_PER_TOKEN,
        )

    async def count_calls_left(self) -> int | None:
        """Tell that nobody else counts these calls.

        Returns:
            Nothing.
        """
        return None

    async def close(self) -> None:
        """Do nothing: there are no connections."""
