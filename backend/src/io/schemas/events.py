"""Define what the server tells a player.

No message says who controls a character: a replacement must not change what the
others receive.
"""

from typing import Annotated
from typing import Literal

import pydantic

from src.io.schemas import actions
from src.io.schemas import names
from src.io.schemas import station
from src.io.schemas import views
from src.io.schemas import wire


class _Event(wire.WireModel):
    """Hold what every event has.

    Attributes:
        v: Version of the protocol.
        gen: Number that changes when another process takes the room. After it
            changes, only a whole view is valid.
        n: Number of the event for this player, without gaps.
    """

    v: Literal[1] = actions.PROTOCOL_VERSION
    gen: int
    n: int


class LobbyChanged(_Event):
    """Replace the waiting room.

    Attributes:
        type: Fixed value.
        lobby: The waiting room.
    """

    type: Literal["lobby"] = "lobby"
    lobby: views.LobbyView


class ViewReplaced(_Event):
    """Replace everything that the browser knows.

    Attributes:
        type: Fixed value.
        view: The match for this player.
    """

    type: Literal["view"] = "view"
    view: views.PlayerView


class PhaseStarted(_Event):
    """Start a phase.

    Attributes:
        type: Fixed value.
        phase: The phase.
        round: Its round, from 1.
        ends_at_ms: Time of the server, in milliseconds since 1970.
    """

    type: Literal["phase"] = "phase"
    phase: names.Phase
    round: int
    ends_at_ms: int


class CharacterWalked(_Event):
    """Move a character that this player can see.

    Attributes:
        type: Fixed value.
        character: Identifier of the character.
        path: Tiles, from the current one. It is cut at the door of what this
            player sees.
        started_at_ms: Time of the server, in milliseconds since 1970.
        step_ms: Time that each tile takes, in milliseconds.
    """

    type: Literal["walked"] = "walked"
    character: str
    path: tuple[station.Tile, ...]
    started_at_ms: int
    step_ms: int


class CharacterAppeared(_Event):
    """Show a character that came into sight.

    Attributes:
        type: Fixed value.
        position: Where it is.
    """

    type: Literal["appeared"] = "appeared"
    position: views.Position


class CharacterVanished(_Event):
    """Hide a character that went out of sight.

    Attributes:
        type: Fixed value.
        character: Identifier of the character.
    """

    type: Literal["vanished"] = "vanished"
    character: str


class CharacterSpoke(_Event):
    """Add a line to the chat.

    Attributes:
        type: Fixed value.
        line: What was said.
    """

    type: Literal["spoke"] = "spoke"
    line: views.ChatLine


class EncounterChanged(_Event):
    """Start the clock of a conversation, or forget it.

    Attributes:
        type: Fixed value.
        ends_at_ms: The same time as in the view.
    """

    type: Literal["encounter"] = "encounter"
    ends_at_ms: int | None


class RepairsChanged(_Event):
    """Update the progress of the repairs.

    Attributes:
        type: Fixed value.
        cause: What changed it.
        room: Room where it happened.
        repairs: Repairs done.
        clue: The same clue as in the view.
    """

    type: Literal["repairs"] = "repairs"
    cause: Literal["repair", "sabotage"]
    room: names.Room
    repairs: int
    clue: names.Zone | None


class RoomRepairChanged(_Event):
    """Tell who repairs or asks for help where this character is.

    Attributes:
        type: Fixed value.
        room_repair: The same as in the view.
    """

    type: Literal["room_repair"] = "room_repair"
    room_repair: views.RoomRepair | None


class AnswersShown(_Event):
    """Show whom each character named, all of them at the same time.

    Attributes:
        type: Fixed value.
        answers: The same as in the view. The next map forgets them.
    """

    type: Literal["answers"] = "answers"
    answers: tuple[views.TopicAnswer, ...]


class StatusChanged(_Event):
    """Announce that a character is not in play anymore.

    Attributes:
        type: Fixed value.
        character: Identifier of the character.
        status: Its new status.
    """

    type: Literal["status"] = "status"
    character: str
    status: names.CharacterStatus


class SecretsChanged(_Event):
    """Update what only this player knows, such as being replaced.

    Attributes:
        type: Fixed value.
        own: The new secrets.
    """

    type: Literal["own"] = "own"
    own: views.Secrets


class Tally(wire.WireModel):
    """Count one of the two votes.

    Attributes:
        votes: Votes that each character received. It never says who voted.
        nobody: Votes for nobody.
        accused: Character that the group accused, or nothing after a tie or
            without enough votes.
        is_right: Whether the accusation was right, or nothing without one.
    """

    votes: dict[str, int]
    nobody: int
    accused: str | None
    is_right: bool | None


class VotesCounted(_Event):
    """Show the result of the votes. The lives go apart, to each player.

    Attributes:
        type: Fixed value.
        impostor: Vote for the impostor, or nothing when it is not asked.
        ai: Vote for the AI, or nothing when it is not asked.
    """

    type: Literal["votes"] = "votes"
    impostor: Tally | None
    ai: Tally | None


class RevealedEnemy(wire.WireModel):
    """Reveal an enemy. Each one wins or loses alone.

    Attributes:
        character: Identifier of the character.
        role: What it was.
        has_won: Whether it was still in play at the end.
        replaced_round: Round when an AI took the character, or nothing for
            the impostor.
        expelled_round: Round when the group expelled it, or nothing.
        lines: What an AI said through the character.
    """

    character: str
    role: names.EnemyRole
    has_won: bool
    replaced_round: int | None
    expelled_round: int | None
    lines: tuple[views.ChatLine, ...]


class RevealedTopic(wire.WireModel):
    """Reveal the topics of a round.

    Attributes:
        round: The round.
        group: Topic of the group.
        impostor: Topic of the impostor, which may be the same, or nothing when
            there was none in play.
        named: Whom the impostor named, or nothing.
    """

    round: int
    group: str
    impostor: str | None
    named: str | None


class MatchEnded(_Event):
    """Reveal who was who.

    Attributes:
        type: Fixed value.
        crew_has_won: Whether the group expelled every enemy.
        enemies: The impostor and the AIs.
        topics: Topics of the rounds that were answered.
    """

    type: Literal["ended"] = "ended"
    crew_has_won: bool
    enemies: tuple[RevealedEnemy, ...]
    topics: tuple[RevealedTopic, ...] = ()


class ClosingChanged(_Event):
    """Warn that a quiet room is going to close, or that it stays open.

    Everybody receives it at once, and it never says who did something.

    Attributes:
        type: Fixed value.
        left_ms: Time until it closes, or nothing when it stays open.
    """

    type: Literal["closing"] = "closing"
    left_ms: int | None


class ActionRejected(_Event):
    """Explain why an action did nothing.

    Attributes:
        type: Fixed value.
        action: Identifier of the action, when it could be read.
        code: Reason. It never reveals a role.
    """

    type: Literal["rejected"] = "rejected"
    action: str | None
    code: names.RejectionCode


type ServerEvent = Annotated[
    LobbyChanged
    | ViewReplaced
    | PhaseStarted
    | CharacterWalked
    | CharacterAppeared
    | CharacterVanished
    | CharacterSpoke
    | EncounterChanged
    | RepairsChanged
    | RoomRepairChanged
    | AnswersShown
    | StatusChanged
    | SecretsChanged
    | VotesCounted
    | MatchEnded
    | ClosingChanged
    | ActionRejected,
    pydantic.Field(discriminator="type"),
]
