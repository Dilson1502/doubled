"""Define the whole state of a match, which never leaves the server.

Nothing here changes in place: each step of the match is another state.
"""

from collections.abc import Iterable
import dataclasses
from typing import Any
from typing import Final

import pydantic

from src.config import rules
from src.io.schemas import names
from src.io.schemas import station


@dataclasses.dataclass(frozen=True)
class Participant:
    """Tell who acts or looks: a person, or the AI that took their character.

    Attributes:
        character: Identifier of the character.
        is_ai: Whether it is the AI.
    """

    character: str
    is_ai: bool = False


@dataclasses.dataclass(frozen=True)
class Walk:
    """Hold a walk that a character has started.

    Attributes:
        path: Tiles, from the one where it started.
        started_at_ms: When it started.
    """

    path: tuple[station.Tile, ...]
    started_at_ms: int


@dataclasses.dataclass(frozen=True)
class Character:
    """Hold a character and who controls it.

    Attributes:
        id: Identifier that everybody sees.
        seat: Seat of its person. It never leaves the server.
        name: Name.
        color: Color.
        is_impostor: Whether its person is the impostor.
        lives: Lives left. They belong to the character, so an AI inherits them.
        tile: Where it stands, or where it started to walk.
        zone: Zone where it is now, also in the middle of a walk.
        walk: Current walk, even if it has already arrived.
        is_asking_for_help: Whether it waits for somebody to repair together.
        repair_ends_at_ms: When it finishes the repair, if nobody moves.
        repair_partner: Who repairs with it, or nothing when it is alone.
        status: Whether it is still in play. The others may learn it later.
        is_ai: Whether an AI controls it now.
        replaced_round: Round when an AI took it, or nothing.
        expelled_round: Round when the group found its enemy, or nothing.
        has_person: Whether its person can still play or come back.
        absent_since_ms: Last sign of its person, when the connection is lost.
    """

    id: str
    seat: str
    name: str = dataclasses.field(repr=False)
    color: names.Color
    is_impostor: bool
    lives: int
    tile: station.Tile
    zone: names.Zone
    walk: Walk | None = None
    is_asking_for_help: bool = False
    repair_ends_at_ms: int | None = None
    repair_partner: str | None = None
    status: names.CharacterStatus = "in_play"
    is_ai: bool = False
    replaced_round: int | None = None
    expelled_round: int | None = None
    has_person: bool = True
    absent_since_ms: int | None = None


@dataclasses.dataclass(frozen=True)
class Ballot:
    """Hold the two accusations of a character.

    Attributes:
        impostor: Character accused of being the impostor, or nobody.
        ai: Character accused of being the AI, or nobody.
    """

    impostor: str | None
    ai: str | None


@dataclasses.dataclass(frozen=True)
class Count:
    """Hold the result of one of the two votes.

    Attributes:
        votes: Votes that each character received.
        nobody: Votes for nobody.
        accused: Character that the group accused, if any.
        is_right: Whether the accusation was right, or nothing without one.
    """

    votes: dict[str, int]
    nobody: int
    accused: str | None
    is_right: bool | None


@dataclasses.dataclass(frozen=True)
class Result:
    """Hold the result of the votes of a round.

    Attributes:
        impostor: Vote for the impostor, or nothing when it was not asked.
        ai: Vote for the AI, or nothing when it was not asked.
    """

    impostor: Count | None
    ai: Count | None


@dataclasses.dataclass(frozen=True)
class Company:
    """Measure how accompanied a character has been in this round.

    Attributes:
        alone_ms: Time alone in each zone.
        shared_ms: Time with others, counted once for each one of them.
    """

    alone_ms: dict[names.Zone, int] = dataclasses.field(default_factory=dict)
    shared_ms: int = 0


@dataclasses.dataclass(frozen=True)
class Line:
    """Hold something that a character said.

    Attributes:
        character: Who said it.
        text: What it said.
        room: Zone of the encounter, or nothing in a meeting.
        said_at_ms: When.
        heard_by: Characters that were present.
        is_ai: Whether an AI wrote it.
    """

    character: str
    text: str = dataclasses.field(repr=False)
    room: names.Zone | None
    said_at_ms: int
    heard_by: frozenset[str]
    is_ai: bool


@dataclasses.dataclass(frozen=True)
class RoundTopics:
    """Hold the topics of a round.

    Attributes:
        group: Topic of the group, also for the AI.
        impostor: Topic of the impostor, which is the same in some rounds.
    """

    group: str
    impostor: str


@dataclasses.dataclass(frozen=True)
class TopicRecord:
    """Hold what the impostor did with the topic of a past round.

    Attributes:
        round: The round.
        had_impostor: Whether the impostor was in play.
        named: Whom the impostor named, or nothing.
    """

    round: int
    had_impostor: bool
    named: str | None


@dataclasses.dataclass(frozen=True)
class RoundFacts:
    """Hold what starts again in each round.

    Attributes:
        repaired: Rooms repaired in this round.
        sabotaged: Room that the impostor sabotaged in this round.
        has_acted: Whether the impostor has already sabotaged or eliminated.
        meeting_requests: Characters that asked for the meeting.
        encounters: When the conversation of each zone started. It is forgotten
            when somebody comes or goes, so that they can talk again.
        eliminated_in: Zone of the elimination of this round.
        company: How accompanied each character has been.
        named: Whom each character has named so far for the topic.
        answers: The same once everybody sees it, with nothing for whoever did
            not answer.
        ballots: Votes so far, by character.
        result: Result of the votes, once they are counted.
    """

    repaired: frozenset[names.Room] = frozenset()
    sabotaged: names.Room | None = None
    has_acted: bool = False
    meeting_requests: frozenset[str] = frozenset()
    encounters: dict[names.Zone, int] = dataclasses.field(default_factory=dict)
    eliminated_in: names.Zone | None = None
    company: dict[str, Company] = dataclasses.field(default_factory=dict)
    named: dict[str, str] = dataclasses.field(default_factory=dict)
    answers: dict[str, str | None] = dataclasses.field(default_factory=dict)
    ballots: dict[str, Ballot] = dataclasses.field(default_factory=dict)
    result: Result | None = None


@dataclasses.dataclass(frozen=True)
class Match:
    """Hold a whole match.

    Attributes:
        seed: Origin of every random choice, to repeat a match. It must be long
            and secret.
        limits: Numbers of this match.
        now_ms: Moment of this state.
        round: Current round, from 1.
        phase: Current phase.
        phase_ends_at_ms: When it ends. The last phase does not end.
        characters: Every character, in the order of the seats.
        ais_to_enter: AIs that have not replaced anybody yet.
        repairs: Repairs done.
        is_clue_open: Whether the repairs have been complete at any moment.
        clue: Zone of the clue, which stays hidden until it is open.
        eliminations: Characters eliminated by the impostor.
        unannounced: Eliminated characters that the others do not know about.
        found_ais: AIs that the impostor discovered.
        lines: Everything that was said.
        topics: Topics of each round. There are none in a match saved by a
            version without them.
        topic_records: What the impostor did in the rounds already answered.
        current: What starts again in each round.
    """

    seed: str = dataclasses.field(repr=False)
    limits: rules.MatchRules
    now_ms: int
    round: int
    phase: names.Phase
    phase_ends_at_ms: int
    characters: tuple[Character, ...]
    ais_to_enter: int
    repairs: int = 0
    is_clue_open: bool = False
    clue: names.Zone | None = None
    eliminations: int = 0
    unannounced: frozenset[str] = frozenset()
    found_ais: frozenset[str] = frozenset()
    lines: tuple[Line, ...] = ()
    topics: tuple[RoundTopics, ...] = ()
    topic_records: tuple[TopicRecord, ...] = ()
    current: RoundFacts = RoundFacts()


_ADAPTER: Final = pydantic.TypeAdapter(Match)


def write_match(match: Match) -> dict[str, Any]:
    """Convert a match into data ready for JSON.

    Args:
        match: State of the match.

    Returns:
        The data.
    """
    data: dict[str, Any] = _ADAPTER.dump_python(match, mode="json")
    return data


def read_match(data: dict[str, Any]) -> Match:
    """Convert the saved data into a match.

    Args:
        data: What `write_match` returned.

    Returns:
        State of the match.
    """
    return _ADAPTER.validate_python(data)


def find_character(match: Match, character_id: str) -> Character | None:
    """Find a character by its identifier.

    Args:
        match: State of the match.
        character_id: Identifier.

    Returns:
        The character, or nothing.
    """
    return next((c for c in match.characters if c.id == character_id), None)


def get_character(match: Match, character_id: str) -> Character:
    """Return a character that must exist.

    Args:
        match: State of the match.
        character_id: Identifier.

    Returns:
        The character.

    Raises:
        KeyError: If the match does not have it.
    """
    character = find_character(match, character_id)
    if character is None:
        raise KeyError(character_id)
    return character


def find_by_seat(match: Match, seat: str) -> Character | None:
    """Find the character that was given to a seat.

    Args:
        match: State of the match.
        seat: Identifier of the seat.

    Returns:
        The character, or nothing.
    """
    return next((c for c in match.characters if c.seat == seat), None)


def list_in_play(match: Match) -> tuple[Character, ...]:
    """List the characters that are still in play.

    Args:
        match: State of the match.

    Returns:
        The characters.
    """
    return tuple(c for c in match.characters if c.status == "in_play")


def list_in_zone(match: Match, zone: names.Zone) -> tuple[Character, ...]:
    """List the characters in play that are in a zone.

    Args:
        match: State of the match.
        zone: Zone.

    Returns:
        The characters.
    """
    return tuple(c for c in list_in_play(match) if c.zone == zone)


def replace_characters(match: Match, changed: Iterable[Character]) -> Match:
    """Put new versions of some characters in a match.

    Args:
        match: State of the match.
        changed: The new versions.

    Returns:
        The new state.
    """
    by_id = {character.id: character for character in changed}
    return dataclasses.replace(
        match,
        characters=tuple(by_id.get(c.id, c) for c in match.characters),
    )


def has_impostor(match: Match) -> bool:
    """Tell whether the impostor is still in play.

    Args:
        match: State of the match.

    Returns:
        Whether it is.
    """
    return any(c.is_impostor for c in list_in_play(match))


def has_ai(match: Match) -> bool:
    """Tell whether an AI is in play, or about to enter.

    Args:
        match: State of the match.

    Returns:
        Whether it is.
    """
    return match.ais_to_enter > 0 or any(c.is_ai for c in list_in_play(match))
