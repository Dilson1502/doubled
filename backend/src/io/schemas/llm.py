"""Define the conversation with a language model, for any provider."""

import dataclasses
from typing import Any
from typing import Literal
import uuid

type Speaker = Literal["system", "user", "assistant"]
# Order the calls: the lowest number goes first.
type Priority = Literal[1, 2, 3, 4]
type Outcome = Literal[
    "answered", "discarded", "limited", "timed_out", "refused", "invalid"
]


class LlmError(Exception):
    """Report that the model gave no usable answer."""


class LlmRateLimitError(LlmError):
    """Report that the provider refuses more calls for now."""

    def __init__(self, retry_after_s: float | None = None) -> None:
        """Create the error.

        Args:
            retry_after_s: Seconds to wait, when the provider says it.
        """
        super().__init__("rate limited")
        self.retry_after_s = retry_after_s


@dataclasses.dataclass(frozen=True)
class ChatMessage:
    """Hold a message of the conversation.

    Attributes:
        speaker: Who says it.
        content: Text. What players write always goes as "user".
    """

    speaker: Speaker
    content: str


@dataclasses.dataclass(frozen=True)
class ChatRequest:
    """Hold a call to the model.

    Attributes:
        messages: Conversation, in order.
        max_tokens: Limit of the answer.
        temperature: Variety of the answer, from 0.
        timeout_s: Seconds to wait before giving up.
        json_schema: Shape of the answer, or nothing for plain text. Not every
            model obeys it, so the caller must validate the answer.
    """

    messages: tuple[ChatMessage, ...]
    max_tokens: int
    temperature: float
    timeout_s: float
    json_schema: dict[str, Any] | None = None


@dataclasses.dataclass(frozen=True)
class ChatReply:
    """Hold the answer of the model.

    Attributes:
        text: Answer.
        model: Model that answered.
        input_tokens: Tokens read.
        output_tokens: Tokens written.
    """

    text: str
    model: str
    input_tokens: int
    output_tokens: int


@dataclasses.dataclass(frozen=True)
class LlmCall:
    """Hold a call that waits for its turn among the ones of every room.

    Attributes:
        room_id: Room that asks.
        character: Character that the AI controls.
        control: Turn of control when it was asked. The room ignores the result
            if somebody else controls the character by then.
        priority: Order among the calls that wait.
        expires_at_ms: Time after which the answer is useless, in milliseconds
            since 1970.
        request: What to ask.
    """

    room_id: uuid.UUID
    character: str
    control: int
    priority: Priority
    expires_at_ms: int
    request: ChatRequest


@dataclasses.dataclass(frozen=True)
class LlmResult:
    """Hold how a call ended.

    Attributes:
        outcome: Whether there is an answer or why there is none.
        reply: Answer, only when the outcome is "answered".
    """

    outcome: Outcome
    reply: ChatReply | None = None
