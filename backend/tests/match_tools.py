"""Play invented matches, and read the events as a browser does."""

from collections.abc import Callable
from collections.abc import Iterator
import dataclasses
import random
from typing import Any
from typing import Final

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import events
from src.io.schemas import names
from src.io.schemas import station
from src.io.schemas import views
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import station_map

START_MS: Final = 1_000_000
STOPS: Final = station_map.STATION.stops
HALLWAY: Final = station.Tile(8, 7)
_COLORS: Final[tuple[names.Color, ...]] = (
    "yellow",
    "pink",
    "blue",
    "green",
    "orange",
    "purple",
    "red",
    "white",
)
_TILES: Final = sorted(
    station_map.WALKABLE_TILES, key=lambda tile: (tile.x, tile.y)
)
# Wait this long to reach any stop from anywhere.
WALK_MS: Final = 10_000


def create_match(
    players: int, ais: int, seed: str = "seed", lives: int | None = None
) -> match_state.Match:
    """Create a match with invented players.

    Args:
        players: How many.
        ais: AIs of the match.
        seed: Origin of the random choices.
        lives: Lives of each player, or nothing for the usual ones.

    Returns:
        The first state.
    """
    return match_engine.create_match(
        [
            match_engine.Player(f"seat-{i}", f"Player {i}", _COLORS[i])
            for i in range(players)
        ],
        lives or rules.get_match_rules(players, ais).default_lives,
        ais,
        seed,
        START_MS,
    )


def get_impostor(match: match_state.Match) -> match_state.Character:
    """Return the impostor.

    Args:
        match: State of a match that has one.

    Returns:
        The character.
    """
    return next(c for c in match.characters if c.is_impostor)


def list_crew(match: match_state.Match) -> list[match_state.Character]:
    """List the characters in play that a real crew member controls.

    Args:
        match: State of the match.

    Returns:
        The characters.
    """
    return [
        c
        for c in match_state.list_in_play(match)
        if not c.is_impostor and not c.is_ai
    ]


def get_controller(
    match: match_state.Match, character_id: str
) -> match_state.Participant:
    """Return who controls a character now.

    Args:
        match: State of the match.
        character_id: The character.

    Returns:
        Its person or its AI.
    """
    character = match_state.get_character(match, character_id)
    return match_state.Participant(character_id, character.is_ai)


def list_participants(
    match: match_state.Match,
) -> list[match_state.Participant]:
    """List everybody who receives a view.

    Args:
        match: State of the match.

    Returns:
        Every person, and the AIs that control a character.
    """
    return [
        match_state.Participant(c.id, is_ai)
        for c in match.characters
        for is_ai in (False, True)
        if c.is_ai or not is_ai
    ]


def act(
    match: match_state.Match,
    character_id: str,
    action: actions.ClientAction,
    delay_ms: int = 0,
) -> match_state.Match:
    """Do an action that the rules must accept.

    Args:
        match: State of the match.
        character_id: Whose controller asks for it.
        action: What they ask for.
        delay_ms: Time to wait before.

    Returns:
        The new state.
    """
    outcome = match_engine.apply(
        match,
        get_controller(match, character_id),
        action,
        match.now_ms + delay_ms,
    )
    assert outcome.rejection is None, outcome.rejection
    return outcome.match


def repair_together(
    match: match_state.Match, one: str, other: str
) -> match_state.Match:
    """Start a repair in pair.

    Args:
        match: State in the map, with both in the same room.
        one: Who asks for help.
        other: Who helps.

    Returns:
        The new state.
    """
    for character_id in (one, other):
        match = act(match, character_id, actions.Repair(id="a"))
    return match


def send(
    match: match_state.Match, places: dict[str, names.Room]
) -> match_state.Match:
    """Send some characters to a room and wait until they arrive.

    Args:
        match: State in the map.
        places: Room of each character.

    Returns:
        The new state.
    """
    for character_id, room in places.items():
        match = act(match, character_id, actions.Move(id="a", to=STOPS[room]))
    return wait(match, WALK_MS)


def wait(match: match_state.Match, delay_ms: int) -> match_state.Match:
    """Let some time pass.

    Args:
        match: State of the match.
        delay_ms: The time.

    Returns:
        The new state.
    """
    return match_engine.advance(match, match.now_ms + delay_ms).match


def skip_to(
    match: match_state.Match, phase: names.Phase, round_: int | None = None
) -> match_state.Match:
    """Let the time pass until a phase starts.

    Args:
        match: State of the match.
        phase: The phase.
        round_: Its round, or nothing for the next time.

    Returns:
        The first state of the phase.
    """
    while True:
        match = match_engine.advance(match, match.phase_ends_at_ms).match
        if match.phase == phase and round_ in {None, match.round}:
            return match
        assert match.phase != "reveal", "The match ended before"


def vote(
    match: match_state.Match,
    voters: list[str],
    impostor: str | None = None,
    ai: str | None = None,
) -> match_state.Match:
    """Let some characters vote the same.

    Args:
        match: State in the vote.
        voters: The characters.
        impostor: Whom they accuse of being the impostor.
        ai: Whom they accuse of being the AI.

    Returns:
        The new state.
    """
    for voter in voters:
        match = act(
            match, voter, actions.Vote(id="a", impostor=impostor, ai=ai)
        )
    return match


@dataclasses.dataclass(frozen=True)
class Turn:
    """Hold a step of an invented match.

    Attributes:
        before: State before it.
        outcome: What happened.
    """

    before: match_state.Match
    outcome: match_engine.Outcome


def choose_action(
    chance: random.Random,
    match: match_state.Match,
    participant: match_state.Participant,
) -> actions.ClientAction:
    """Choose something to ask for, which the rules may reject.

    Args:
        chance: Origin of the choices.
        match: State of the match.
        participant: Who asks.

    Returns:
        The action.
    """
    others = [c.id for c in match.characters if c.id != participant.character]
    someone = chance.choice(others)
    options: list[Callable[[], actions.ClientAction]] = [
        lambda: actions.Talk(id="a", text=f"text {chance.random()}"),
        lambda: actions.Predict(id="a", accused=someone),
    ]
    if match.phase == "map":
        options += [
            lambda: actions.Move(
                id="a", to=STOPS[chance.choice(sorted(STOPS))]
            ),
            lambda: actions.Move(id="a", to=chance.choice(_TILES)),
            lambda: actions.Repair(id="a"),
            lambda: actions.Repair(id="a"),
            lambda: actions.Eliminate(id="a", target=someone),
        ]
        if chance.random() < 0.1:
            options = [
                lambda: actions.RequestMeeting(id="a"),
                lambda: actions.Sabotage(id="a"),
            ]
    if match.phase == "topic":
        options = [lambda: actions.AnswerTopic(id="a", named=someone)]
    if match.phase == "vote":
        # Choose the same often, so that some accusations succeed.
        accused = [c.id for c in match_state.list_in_play(match)]
        target = accused[match.round % len(accused)]
        options = [
            lambda: actions.Vote(id="a", impostor=target, ai=None),
            lambda: actions.Vote(id="a", impostor=None, ai=target),
            lambda: actions.Vote(id="a", impostor=target, ai=someone),
        ]
    return chance.choice(options)()


def _take_turn(
    chance: random.Random, match: match_state.Match
) -> match_engine.Outcome:
    """Let something happen in an invented match.

    Args:
        chance: Origin of the choices.
        match: State of the match.

    Returns:
        What happened.
    """
    now_ms = match.now_ms + chance.choice((0, 300, 1_500, 5_000))
    seat = chance.choice(match.characters).seat
    luck = chance.random()
    if luck < 0.01:
        return match_engine.record_presence(match, seat, now_ms, now_ms)
    if luck < 0.02:
        return match_engine.record_presence(match, seat, None, now_ms)
    if luck < 0.022:
        return match_engine.remove_person(match, seat, now_ms)
    impostors = [c for c in match_state.list_in_play(match) if c.is_impostor]
    if impostors and match.phase == "map" and luck < 0.2:
        # Look for victims, which is rare by chance.
        near = match_state.list_in_zone(match, impostors[0].zone)
        target = next((c for c in near if not c.is_impostor), impostors[0])
        return match_engine.apply(
            match,
            match_state.Participant(impostors[0].id),
            actions.Eliminate(id="a", target=target.id),
            now_ms,
        )
    participant = chance.choice(list_participants(match))
    action = choose_action(chance, match, participant)
    return match_engine.apply(match, participant, action, now_ms)


def simulate(seed: int, players: int, ais: int) -> Iterator[Turn]:
    """Play a match by chance until it ends.

    Args:
        seed: Origin of every choice.
        players: How many.
        ais: AIs of the match.

    Yields:
        Each step.
    """
    chance = random.Random(seed)
    match = create_match(
        players, ais, str(seed), chance.randint(1, rules.MAX_LIVES)
    )
    while match.phase != "reveal":
        outcome = _take_turn(chance, match)
        yield Turn(match, outcome)
        match = outcome.match


def list_matches(count: int) -> Iterator[tuple[int, int, int]]:
    """List invented matches of every size.

    Args:
        count: How many.

    Yields:
        Seed, players and AIs of each match.
    """
    sizes = [
        (players, ais)
        for players in range(rules.MIN_PLAYERS, rules.MAX_PLAYERS + 1)
        for ais in rules.list_allowed_ais(players, rules.MAX_AIS)
    ]
    for seed in range(count):
        yield seed, *sizes[seed % len(sizes)]


class Browser:
    """Keep what a player knows, only from the events that they receive."""

    def __init__(self) -> None:
        """Start without knowing anything."""
        self._view: dict[str, Any] = {}
        self._tiles: dict[str, station.Tile] = {}
        self._walks: dict[str, events.CharacterWalked] = {}

    def receive(self, event: events.ServerEvent) -> None:
        """Update what the player knows.

        Args:
            event: What the server sent.
        """
        match event:
            case events.ViewReplaced(view=view):
                self._view = {name: getattr(view, name) for name in _FIELDS}
                self._tiles = {p.character: p.tile for p in view.positions}
                self._walks = {}
            case events.PhaseStarted():
                self._view["phase"] = event.phase
                self._view["round"] = event.round
                if event.phase == "map":
                    self._view["repaired_rooms"] = ()
                    self._view["answers"] = ()
                self._view["phase_ends_at_ms"] = event.ends_at_ms
            case events.CharacterAppeared(position=position):
                self._tiles[position.character] = position.tile
                self._walks.pop(position.character, None)
            case events.CharacterVanished(character=character):
                del self._tiles[character]
                self._walks.pop(character, None)
            case events.CharacterWalked(character=character):
                assert character in self._tiles
                self._tiles[character] = event.path[-1]
                self._walks[character] = event
            case events.CharacterSpoke(line=line):
                self._view["chat"] = (*self._view["chat"], line)
            case events.EncounterChanged():
                self._view["encounter_ends_at_ms"] = event.ends_at_ms
            case events.RoomRepairChanged():
                self._view["room_repair"] = event.room_repair
            case events.AnswersShown():
                self._view["answers"] = event.answers
            case events.RepairsChanged():
                self._view["repairs"] = event.repairs
                self._view["clue"] = event.clue
                if event.cause == "repair":
                    self._view["repaired_rooms"] = tuple(
                        sorted({*self._view["repaired_rooms"], event.room})
                    )
            case events.StatusChanged():
                self._view["characters"] = tuple(
                    c.model_copy(update={"status": event.status})
                    if c.id == event.character
                    else c
                    for c in self._view["characters"]
                )
            case events.SecretsChanged(own=own):
                self._view["own"] = own
            case _:
                pass

    def _locate(self, character: str, now_ms: int) -> station.Tile:
        """Locate a character that may be walking.

        Args:
            character: The character.
            now_ms: Current time.

        Returns:
            Its tile.
        """
        walk = self._walks.get(character)
        if walk is None:
            return self._tiles[character]
        step = (now_ms - walk.started_at_ms) // walk.step_ms
        return walk.path[min(step, len(walk.path) - 1)]

    def build_view(self, now_ms: int) -> views.PlayerView:
        """Build the view that the player has on the screen.

        Args:
            now_ms: Current time.

        Returns:
            The view.
        """
        order = [c.id for c in self._view["characters"]]
        positions = tuple(
            views.Position(character=who, tile=self._locate(who, now_ms))
            for who in sorted(self._tiles, key=order.index)
        )
        return views.PlayerView(**{
            **self._view,
            "positions": positions,
            "now_ms": now_ms,
        })


_FIELDS: Final = tuple(views.PlayerView.model_fields)
