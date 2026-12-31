"""Define the bodies of the HTTP requests and responses."""

from typing import Annotated
from typing import Literal

import pydantic

from src.config import rules
from src.io.schemas import names
from src.io.schemas import views
from src.io.schemas import wire

type PlayerName = Annotated[
    str,
    pydantic.StringConstraints(
        strip_whitespace=True, min_length=1, max_length=rules.MAX_NAME_CHARS
    ),
]
type Answer = Annotated[
    str,
    pydantic.StringConstraints(
        strip_whitespace=True, min_length=1, max_length=rules.MAX_ANSWER_CHARS
    ),
]


class Health(wire.WireModel):
    """Tell that the process is alive.

    Attributes:
        status: Fixed value.
    """

    status: Literal["ok"]


class ModelProvider(wire.WireModel):
    """Tell who receives the texts, so that the players know it before playing.

    Attributes:
        name: Provider, as in the settings.
        model: Model that plays as the AI.
        may_train: Whether the provider may train with the texts.
    """

    name: str
    model: str
    may_train: bool


class QuotaProblem(wire.WireModel):
    """Tell why there are not enough calls to the model for a match.

    Attributes:
        reason: Which limit it is: the one of the day or the one of the minute.
        max_ais: AIs that would fit now.
        retry_at_ms: When there will be more calls, in milliseconds since 1970.
    """

    reason: Literal["day", "pace"]
    max_ais: int
    retry_at_ms: int


class Problem(wire.WireModel):
    """Explain an error. Each browser writes it in the language of its player.

    Attributes:
        code: What happened.
        quota: Details of "ai_quota", and nothing for the other codes.
    """

    code: names.ProblemCode
    quota: QuotaProblem | None = None


class CreateRoomRequest(wire.WireModel):
    """Ask for a new room.

    Attributes:
        name: Name of the host.
        language: Language of the host.
        mode: Mode of the match.
        options: Lives and AIs.
    """

    name: PlayerName
    language: names.Language
    mode: names.Mode
    options: views.RoomOptions


class JoinRoomRequest(wire.WireModel):
    """Ask for a seat in a room.

    Attributes:
        name: Name of the player.
        language: Language of the player.
        key: Short code of the room, or the long token of its link.
    """

    name: PlayerName
    language: names.Language
    key: str


class InterviewRequest(wire.WireModel):
    """Send the answers of the interview.

    Attributes:
        answers: One per question, in order.
        accepts_notice: Whether the player accepted the privacy notice. Only
            true is valid.
    """

    answers: Annotated[
        tuple[Answer, ...],
        pydantic.Field(
            min_length=rules.INTERVIEW_QUESTIONS,
            max_length=rules.INTERVIEW_QUESTIONS,
        ),
    ]
    accepts_notice: Literal[True]


class RoomResponse(wire.WireModel):
    """Answer who created or joined a room.

    Attributes:
        invite_token: Long token for the link of the room.
        lobby: The waiting room.
    """

    invite_token: str
    lobby: views.LobbyView
