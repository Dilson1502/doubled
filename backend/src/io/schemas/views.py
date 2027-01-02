"""Define what a player may see. The AI reads the same view as a person.

The server sends names and data, never sentences: each browser writes them in
the language of its player.
"""

from typing import Annotated

import pydantic

from src.config import rules
from src.io.schemas import names
from src.io.schemas import station
from src.io.schemas import wire


class RoomOptions(wire.WireModel):
    """Hold what the host chooses before the match starts.

    Attributes:
        lives: Lives of each player.
        ais: AIs that will replace somebody.
    """

    lives: Annotated[
        int, pydantic.Field(ge=rules.MIN_LIVES, le=rules.MAX_LIVES)
    ]
    ais: Annotated[int, pydantic.Field(ge=0, le=rules.MAX_AIS)]


class LobbySeat(wire.WireModel):
    """Show a player in the waiting room.

    Attributes:
        name: Name of the player.
        color: Color of the player.
        is_host: Whether the player can start the match.
        is_ready: Whether the player finished the interview, or needs none.
    """

    name: str
    color: names.Color
    is_host: bool
    is_ready: bool


class LobbyView(wire.WireModel):
    """Show the waiting room.

    Attributes:
        code: Short code to join by hand.
        mode: Mode of the match.
        options: What the host chose. Everybody sees it.
        allowed_ais: Amounts of AIs that fit the players in the room.
        seats: Players, in order of arrival.
        own_seat: Position in `seats` of who reads this.
        can_start: Whether there are enough players and all are ready.
    """

    code: str
    mode: names.Mode
    options: RoomOptions
    allowed_ais: tuple[int, ...]
    seats: tuple[LobbySeat, ...]
    own_seat: int
    can_start: bool


class PublicCharacter(wire.WireModel):
    """Show what everybody knows about a character.

    Attributes:
        id: Identifier, new in each match. It says nothing about who controls
            the character.
        name: Name.
        color: Color.
        status: Whether it is still in play.
    """

    id: str
    name: str
    color: names.Color
    status: names.CharacterStatus


class Position(wire.WireModel):
    """Show where a character is.

    Attributes:
        character: Identifier of the character.
        tile: Its tile.
    """

    character: str
    tile: station.Tile


class ChatLine(wire.WireModel):
    """Show something that a character said.

    Attributes:
        character: Identifier of who said it.
        text: Plain text. It is never HTML.
        room: Zone of an encounter, or nothing in a meeting.
        said_at_ms: Time of the server, in milliseconds since 1970.
    """

    character: str
    text: str
    room: names.Zone | None
    said_at_ms: int


class RoomRepair(wire.WireModel):
    """Show the repair of the room where this player is.

    Attributes:
        characters: Who repairs, or who asks for help.
        ends_at_ms: When it ends if they do not move, or nothing while somebody
            waits for help.
    """

    characters: tuple[str, ...]
    ends_at_ms: int | None


class TopicAnswer(wire.WireModel):
    """Show whom a character named, without the topic.

    Attributes:
        character: Identifier of who answered.
        named: Identifier of whom they named, or nothing without an answer.
    """

    character: str
    named: str | None


class BothTopics(wire.WireModel):
    """Show both topics of a round to whoever sees everything.

    Attributes:
        group: Topic of the group.
        impostor: Topic of the impostor, which may be the same, or nothing when
            there is none in play.
    """

    group: str
    impostor: str | None


class Secrets(wire.WireModel):
    """Show what only this player knows.

    Attributes:
        character: Identifier of their character.
        role: Their role. A replaced person keeps the role "crew".
        standing: What they can do now.
        lives: Their own lives. Nobody else knows them, because losing one
            tells whom they voted for.
        can_vote: Whether they can still accuse.
        can_act: Whether the impostor can still act in this round. It is false
            for everybody else.
        impostor: Character of the impostor, when this player knows it.
        ais: Characters that an AI controls, among the ones this player knows.
        topic: Topic of their character in this round, since it is asked.
        has_other_topic: Whether the topic is not the one of the group. Only
            the impostor learns it, and never learns the other topic.
        topic_answer: Whom their character has named in this round.
        both_topics: Both topics of this round, only for whoever is out of the
            match.
    """

    character: str
    role: names.Role
    standing: names.Standing
    lives: int
    can_vote: bool
    can_act: bool
    impostor: str | None
    ais: tuple[str, ...]
    topic: str | None = None
    has_other_topic: bool = False
    topic_answer: str | None = None
    both_topics: BothTopics | None = None


class PlayerView(wire.WireModel):
    """Show the whole match as one player may see it.

    Build it field by field from the state, never by hiding parts of it.

    Attributes:
        mode: Mode of the match.
        phase: Current phase.
        phase_ends_at_ms: Time of the server, in milliseconds since 1970.
        now_ms: Time of the server when this was built, to correct the clock
            of the browser.
        round: Current round, from 1.
        rounds: Rounds of the match.
        repairs: Repairs done.
        repairs_goal: Repairs that give the clue.
        clue: Zone where an AI took its victim or, without AIs, of the last
            elimination. It is empty until the repairs are complete.
        repaired_rooms: Rooms already repaired in this round, which nobody can
            repair again until the next one.
        encounter_ends_at_ms: When the conversation of the zone of this
            character ends, or nothing before its first line and outside of the
            map. After that time nobody there can talk until somebody comes or
            goes.
        room_repair: What is being repaired where this character is, or nothing.
        other_topics: Rounds of the match where the impostor gets another
            topic. Nobody is told which ones.
        answers: Whom each character named in this round, once all of them are
            shown at the same time.
        votes: Enemies that the group still votes for. One leaves the list when
            the group finds it, so a browser that comes back knows what to ask.
        own: What only this player knows.
        characters: Every character of the match.
        positions: The characters that this player can see now.
        chat: What this player has heard and read, in order.
    """

    mode: names.Mode
    phase: names.Phase
    phase_ends_at_ms: int
    now_ms: int
    round: int
    rounds: int
    repairs: int
    repairs_goal: int
    clue: names.Zone | None
    repaired_rooms: tuple[names.Room, ...]
    encounter_ends_at_ms: int | None = None
    room_repair: RoomRepair | None = None
    other_topics: int = 0
    answers: tuple[TopicAnswer, ...] = ()
    votes: tuple[names.EnemyRole, ...]
    own: Secrets
    characters: tuple[PublicCharacter, ...]
    positions: tuple[Position, ...]
    chat: tuple[ChatLine, ...]
