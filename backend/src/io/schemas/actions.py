"""Define what a player asks for. The server checks every one of them."""

from typing import Annotated
from typing import Final
from typing import Literal

import pydantic

from src.config import rules
from src.io.schemas import names
from src.io.schemas import station
from src.io.schemas import wire

PROTOCOL_VERSION: Final = 1

_MAX_ID_CHARS = 36

type ChatText = Annotated[
    str,
    pydantic.StringConstraints(
        strip_whitespace=True, min_length=1, max_length=rules.MAX_CHAT_CHARS
    ),
]


class _Action(wire.WireModel):
    """Hold what every action has.

    Attributes:
        v: Version of the protocol.
        id: Identifier that the browser invents, to ignore repeated actions.
    """

    v: Literal[1] = PROTOCOL_VERSION
    id: Annotated[
        str, pydantic.StringConstraints(min_length=1, max_length=_MAX_ID_CHARS)
    ]


class Move(_Action):
    """Walk to a tile. The server computes the path.

    Attributes:
        type: Fixed value.
        to: Destination.
    """

    type: Literal["move"] = "move"
    to: station.Tile


class Talk(_Action):
    """Speak to the same room, or to everybody in a meeting.

    Attributes:
        type: Fixed value.
        text: Plain text.
    """

    type: Literal["talk"] = "talk"
    text: ChatText


class Repair(_Action):
    """Ask for help to repair the room, or help whoever has asked for it.

    With few players in play, somebody can also repair alone.

    Attributes:
        type: Fixed value.
    """

    type: Literal["repair"] = "repair"


class Sabotage(_Action):
    """Sabotage the room where the impostor is.

    Attributes:
        type: Fixed value.
    """

    type: Literal["sabotage"] = "sabotage"


class Eliminate(_Action):
    """Eliminate the only character in the same room.

    Attributes:
        type: Fixed value.
        target: Identifier of the character.
    """

    type: Literal["eliminate"] = "eliminate"
    target: str


class RequestMeeting(_Action):
    """Ask for the meeting from the hallway.

    Attributes:
        type: Fixed value.
    """

    type: Literal["request_meeting"] = "request_meeting"


class AnswerTopic(_Action):
    """Answer the topic of the round. The last answer before the end counts.

    Attributes:
        type: Fixed value.
        named: Identifier of a character, which may be out of the match.
    """

    type: Literal["answer_topic"] = "answer_topic"
    named: str


class Vote(_Action):
    """Accuse in secret. The last vote before the end counts.

    Attributes:
        type: Fixed value.
        impostor: Character accused of being the impostor, or nobody.
        ai: Character accused of being the AI, or nobody.
    """

    type: Literal["vote"] = "vote"
    impostor: str | None
    ai: str | None


class Predict(_Action):
    """Guess, as a replaced player, whom the group will accuse.

    Attributes:
        type: Fixed value.
        accused: Identifier of the character.
    """

    type: Literal["predict"] = "predict"
    accused: str


class SetLanguage(_Action):
    """Choose the language of this player only. Nobody else is told.

    Attributes:
        type: Fixed value.
        language: The new one.
    """

    type: Literal["set_language"] = "set_language"
    language: names.Language


class Heartbeat(_Action):
    """Tell that the browser is still there.

    Attributes:
        type: Fixed value.
    """

    type: Literal["heartbeat"] = "heartbeat"


class Stay(_Action):
    """Keep a quiet room open, after the notice that it is going to close.

    Attributes:
        type: Fixed value.
    """

    type: Literal["stay"] = "stay"


type ClientAction = Annotated[
    Move
    | Talk
    | Repair
    | Sabotage
    | Eliminate
    | RequestMeeting
    | AnswerTopic
    | Vote
    | Predict
    | SetLanguage
    | Heartbeat
    | Stay,
    pydantic.Field(discriminator="type"),
]
