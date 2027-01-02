"""Hold a match in memory, and what each participant already knows about it.

It has no queue and no database: the room calls it one thing at a time.
"""

from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Mapping
import dataclasses
import random
from typing import Any
from typing import Final

import pydantic

from src.io.schemas import actions
from src.io.schemas import ai
from src.io.schemas import names
from src.io.schemas import sessions
from src.io.schemas import views
from src.services import interfaces
from src.services.ai import persona as persona_lib
from src.services.ai import player as players
from src.services.rooms import connection as connections
from src.services.rooms import habits as habits_lib
from src.services.rooms import replacement as replacements
from src.services.rooms import walker as walkers
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import player_events
from src.transforms import player_view

_SEED_BITS: Final = 64
_DEFAULT_LANGUAGE: Final[names.Language] = "es"


@dataclasses.dataclass(frozen=True)
class Saved:
    """Hold what a match needs to go on in another process.

    Attributes:
        match: State of the match.
        personas: Whom each AI imitates, by character. It goes here because the
            person may leave, and take their interview with them.
        calls_used: Calls to the model of each AI, by character.
        habits: How each person has moved, by character.
        plans: What each AI prepared for the topics, by character and round.
    """

    match: match_state.Match
    personas: dict[str, persona_lib.Persona] = dataclasses.field(repr=False)
    calls_used: dict[str, int]
    habits: dict[str, habits_lib.Habits]
    plans: dict[str, dict[int, ai.TopicPlan]] = dataclasses.field(
        default_factory=dict, repr=False
    )


_ADAPTER: Final = pydantic.TypeAdapter(Saved)


@dataclasses.dataclass(frozen=True)
class AiSettings:
    """Hold what the AIs of a room need.

    Attributes:
        gate: Only way to the model.
        max_calls: Calls of each AI in a match.
    """

    gate: interfaces.LlmGate
    max_calls: int


type SubmitForAi = Callable[
    [str, actions.ClientAction], Awaitable[names.RejectionCode | None]
]


def create_saved(match: match_state.Match) -> Saved:
    """Prepare a match that has just been dealt.

    Args:
        match: Its first state.

    Returns:
        What to save.
    """
    return Saved(match, {}, {}, {})


def write_saved(saved: Saved) -> dict[str, Any]:
    """Convert a match into data ready for JSON.

    Args:
        saved: The match and its AIs.

    Returns:
        The data.
    """
    data: dict[str, Any] = _ADAPTER.dump_python(saved, mode="json")
    return data


def read_saved(data: dict[str, Any]) -> Saved:
    """Read what another process saved.

    Args:
        data: What `write_saved` returned.

    Returns:
        The match and its AIs.

    Raises:
        ValueError: If another version of the server wrote it differently.
    """
    return _ADAPTER.validate_python(data)


def _list_facts(match: match_state.Match) -> tuple[object, ...]:
    """List what must be saved before anybody learns it.

    Args:
        match: State of the match.

    Returns:
        Values that change when something cannot be undone: a phase, a
        replacement, an elimination or the result of the votes.
    """
    return (
        match.phase,
        match.round,
        match.found_ais,
        match.current.has_acted,
        tuple((c.status, c.is_ai, c.has_person) for c in match.characters),
    )


class Game:
    """Run a match: its state, its AIs and what each browser has received.

    Attributes:
        gen: Number of the process that has the room.
        match: Last state.
    """

    def __init__(
        self,
        saved: Saved,
        lease: sessions.Lease,
        interviews: Mapping[str, sessions.Interview],
        ai_settings: AiSettings,
        submit: SubmitForAi,
        read_clock: Callable[[], int],
    ) -> None:
        """Take a match, without starting its AIs yet.

        Args:
            saved: The match and its AIs.
            lease: Permission to write in the room.
            interviews: What each player answered, by seat.
            ai_settings: What the AIs need.
            submit: Puts an action of the AI of a character in the queue of the
                room.
            read_clock: Returns the current time, in milliseconds since 1970.
        """
        self.gen = lease.epoch
        self.match = saved.match
        self._room_id = lease.room_id
        self._personas = dict(saved.personas)
        self._calls_used = dict(saved.calls_used)
        self._habits = dict(saved.habits)
        self._plans = dict(saved.plans)
        self._interviews = dict(interviews)
        self._languages: dict[str, names.Language] = {}
        self._ai_settings = ai_settings
        self._submit = submit
        self._read_clock = read_clock
        # Keep what the browsers know, and the states that came after it.
        self._known = saved.match
        self._steps: list[match_state.Match] = []
        self._replacements: dict[str, replacements.Replacement] = {}

    def write(self) -> dict[str, Any]:
        """Convert the match into data ready for JSON.

        Returns:
            The data.
        """
        for character, replacement in self._replacements.items():
            self._keep_memory(character, replacement)
        return write_saved(
            Saved(
                self.match,
                self._personas,
                self._calls_used,
                self._habits,
                self._plans,
            )
        )

    def has_new_facts(self) -> bool:
        """Tell whether something that cannot be undone waits to be told.

        Returns:
            Whether the match must be saved first.
        """
        return _list_facts(self._known) != _list_facts(self.match)

    def find_next_change(self) -> int | None:
        """Find when to call `advance` if nobody does anything.

        Returns:
            The time, or nothing when the match has ended.
        """
        return match_engine.find_next_change(self.match)

    def advance(self) -> None:
        """Let the time pass until now."""
        self._take(match_engine.advance(self.match, self._read_clock()))

    def act(
        self, participant: match_state.Participant, action: actions.ClientAction
    ) -> names.RejectionCode | None:
        """Do what a participant asks for.

        Args:
            participant: A person, or the AI that took their character.
            action: What they ask for.

        Returns:
            Why it did nothing, if so.
        """
        outcome = match_engine.apply(
            self.match, participant, action, self._read_clock()
        )
        self._take(outcome)
        if outcome.rejection is None and not participant.is_ai:
            own = participant.character
            self._habits[own] = habits_lib.learn_action(
                self._habits.get(own, habits_lib.Habits()),
                outcome.match,
                own,
                action,
            )
        return outcome.rejection

    def find_participant(self, seat: str) -> match_state.Participant | None:
        """Find who a person is in the match.

        Args:
            seat: Their seat.

        Returns:
            The participant, or nothing when the seat has no character.
        """
        character = match_state.find_by_seat(self.match, seat)
        return match_state.Participant(character.id) if character else None

    def record_presence(self, seat: str, absent_since_ms: int | None) -> None:
        """Record that a person lost the connection, or that they came back.

        Args:
            seat: Their seat.
            absent_since_ms: Their last sign, or nothing when they are here.
        """
        self._take(
            match_engine.record_presence(
                self.match, seat, absent_since_ms, self._read_clock()
            )
        )

    def record_language(self, seat: str, language: names.Language) -> None:
        """Remember the language of a screen, the last resort of an AI.

        Args:
            seat: Seat of the player.
            language: Their language.
        """
        self._languages[seat] = language

    def remove_person(self, seat: str) -> None:
        """Take out a person who decided to leave, and forget their interview.

        Args:
            seat: Their seat.
        """
        self._take(
            match_engine.remove_person(self.match, seat, self._read_clock())
        )
        self._interviews.pop(seat, None)

    def add_pause(self, pause_ms: int) -> None:
        """Continue as if some time had not passed.

        Everybody needs a whole view afterwards.

        Args:
            pause_ms: The time.
        """
        self.match = match_engine.add_pause(self.match, pause_ms)
        self._known = self.match
        self._steps = []

    def publish(self, found: Iterable[connections.Connection]) -> None:
        """Tell each browser what is new for its player, and wake the AIs.

        Args:
            found: Connections of the players.
        """
        steps, before = self._steps, self._known
        self._steps, self._known = [], self.match
        for connection in found:
            participant = self.find_participant(str(connection.seat.id))
            if participant is None:
                connection.close(connections.NO_SEAT)
            elif connection.needs_all:
                connection.needs_all = False
                connection.send(
                    player_events.build_snapshot(
                        self.match, participant, self.gen, connection.next_n
                    )
                )
            elif steps:
                connection.send(
                    player_events.build_events(
                        before, steps, participant, self.gen, connection.next_n
                    )
                )
        self._change_replacements()
        if steps:
            for replacement in tuple(self._replacements.values()):
                replacement.notice()

    def stop(self) -> None:
        """Stop the AIs."""
        for replacement in self._replacements.values():
            replacement.stop()
        self._replacements = {}

    def _take(self, outcome: match_engine.Outcome) -> None:
        """Keep what happened until it is published.

        Args:
            outcome: What happened.
        """
        before = self.match
        for step in outcome.steps:
            for character in step.characters:
                if character.is_ai and character.id not in self._personas:
                    self._describe_person(before, step, character)
            before = step
        self._steps.extend(outcome.steps)
        self.match = outcome.match

    def _describe_person(
        self,
        before: match_state.Match,
        after: match_state.Match,
        character: match_state.Character,
    ) -> None:
        """Describe a person who has just been replaced.

        Args:
            before: Last state with the person.
            after: First state with the AI.
            character: Their character.
        """
        view = player_view.build_view(
            after, match_state.Participant(character.id, is_ai=True)
        )
        self._personas[character.id] = persona_lib.create_persona(
            view,
            self._interviews.get(character.seat),
            self._languages.get(character.seat, _DEFAULT_LANGUAGE),
        )
        self._habits[character.id] = habits_lib.learn_ending(
            self._habits.get(character.id, habits_lib.Habits()), before
        )

    def _change_replacements(self) -> None:
        """Start the AIs that have just taken a character, and stop others."""
        playing = {
            c.id: c
            for c in match_state.list_in_play(self.match)
            if c.is_ai and self.match.phase != "reveal"
        }
        for character_id in self._replacements.keys() - playing.keys():
            replacement = self._replacements.pop(character_id)
            self._keep_memory(character_id, replacement)
            replacement.stop()
        for character_id in playing.keys() - self._replacements.keys():
            replacement = self._create_replacement(playing[character_id])
            self._replacements[character_id] = replacement
            replacement.start()

    def _keep_memory(
        self, character: str, replacement: replacements.Replacement
    ) -> None:
        """Keep what an AI needs to go on in another process.

        Args:
            character: Its character.
            replacement: The AI.
        """
        self._calls_used[character] = replacement.calls_used
        if replacement.plans is not None:
            self._plans[character] = replacement.plans

    def _create_replacement(
        self, character: match_state.Character
    ) -> replacements.Replacement:
        """Create the AI of a character.

        Args:
            character: The character.

        Returns:
            The AI, which has not started.
        """
        own = character.id
        chance = random.Random(f"{self.match.seed}:ai:{own}")
        player = players.AiPlayer(
            self._ai_settings.gate,
            self._personas[own],
            room_id=self._room_id,
            control=character.replaced_round or 0,
            max_calls=self._ai_settings.max_calls,
            seed=chance.getrandbits(_SEED_BITS),
            calls_used=self._calls_used.get(own, 0),
            topics={
                number: topic.group
                for number, topic in enumerate(self.match.topics, 1)
            },
            plans=self._plans.get(own),
        )
        walker = walkers.Walker(
            self._habits.get(own, habits_lib.Habits()),
            random.Random(chance.getrandbits(_SEED_BITS)),
        )
        participant = match_state.Participant(own, is_ai=True)
        return replacements.Replacement(
            player,
            walker,
            look=lambda: self._look(participant),
            act=lambda action: self._submit(own, action),
            chance=random.Random(chance.getrandbits(_SEED_BITS)),
        )

    def _look(
        self, participant: match_state.Participant
    ) -> views.PlayerView | None:
        """Look at the match through the character of an AI.

        Args:
            participant: The AI.

        Returns:
            What it sees now, or nothing when it has lost the character.
        """
        now = match_engine.advance(self.match, self._read_clock()).match
        own = match_state.get_character(now, participant.character)
        if not own.is_ai or own.status != "in_play" or now.phase == "reveal":
            return None
        return player_view.build_view(now, participant)
