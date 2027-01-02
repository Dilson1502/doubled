"""Build the events that take a participant from one state to another.

They come from comparing what the participant sees in both states, so an event
cannot say more than the view.
"""

from collections.abc import Iterator
from collections.abc import Sequence
import itertools
from typing import Final

from src.io.schemas import events
from src.io.schemas import station
from src.io.schemas import views
from src.transforms import match_state
from src.transforms import player_view
from src.transforms import walking

# Write this number until every event of the participant is known.
_UNNUMBERED: Final = 0


def _can_see_path(
    match: match_state.Match,
    participant: match_state.Participant,
    character: match_state.Character,
) -> bool:
    """Tell whether a participant sees where a walk ends.

    Args:
        match: State of the match.
        participant: Who looks.
        character: Who walks.

    Returns:
        Whether it is their own character, or they see the whole station. The
        others only see the path up to the door.
    """
    return character.id == participant.character or player_view.can_see_all(
        match, participant
    )


def _show_walk(
    match: match_state.Match,
    participant: match_state.Participant,
    character: match_state.Character,
) -> events.CharacterWalked:
    """Show a walk, from the current tile to where the participant sees.

    Args:
        match: State of the match.
        participant: Who looks.
        character: A character that they see.

    Returns:
        The event. The path has a single tile when the character stops.
    """
    walk = character.walk
    path: tuple[station.Tile, ...] = (walking.locate(character, match.now_ms),)
    started_at_ms = match.now_ms
    if walk is not None:
        step = walking.count_steps(walk, match.now_ms)
        path = walk.path[step:]
        started_at_ms = walk.started_at_ms + step * walking.STEP_MS
    if not _can_see_path(match, participant, character):
        path = tuple(
            itertools.takewhile(
                lambda tile: walking.get_zone(tile) == character.zone, path
            )
        )
    return events.CharacterWalked(
        gen=_UNNUMBERED,
        n=_UNNUMBERED,
        character=character.id,
        path=path,
        started_at_ms=started_at_ms,
        step_ms=walking.STEP_MS,
    )


def _compare_positions(
    before: match_state.Match,
    after: match_state.Match,
    participant: match_state.Participant,
) -> Iterator[events.ServerEvent]:
    """Tell who came into sight, went out of it or started to walk.

    Args:
        before: Previous state.
        after: New state.
        participant: Who looks.

    Yields:
        The events.
    """
    old = {c.id: c for c in player_view.list_visible(before, participant)}
    new = {c.id: c for c in player_view.list_visible(after, participant)}
    for character_id in old:
        if character_id not in new:
            yield events.CharacterVanished(
                gen=_UNNUMBERED, n=_UNNUMBERED, character=character_id
            )
    for character_id, character in new.items():
        previous = old.get(character_id)
        tile = walking.locate(character, after.now_ms)
        # Show again whoever jumped to the table of the meeting.
        has_appeared = (
            previous is None or walking.locate(previous, after.now_ms) != tile
        )
        if has_appeared:
            yield events.CharacterAppeared(
                gen=_UNNUMBERED,
                n=_UNNUMBERED,
                position=player_view.show_position(after, character),
            )
        is_walking = walking.is_walking(character, after.now_ms)
        was_walking = previous is not None and walking.is_walking(
            previous, after.now_ms
        )
        has_turned = previous is None or previous.walk != character.walk
        # Show the rest of the path to whoever crosses a door at the same time.
        has_crossed = (
            previous is not None
            and previous.zone != character.zone
            and not _can_see_path(after, participant, character)
        )
        if (has_turned or has_crossed) and (
            is_walking or (was_walking and not has_appeared)
        ):
            yield _show_walk(after, participant, character)


def _compare_repairs(
    before: match_state.Match, after: match_state.Match
) -> Iterator[events.RepairsChanged]:
    """Tell about a repair or a sabotage. It is the same for everybody.

    Args:
        before: Previous state.
        after: New state.

    Yields:
        The events.
    """
    clue = player_view.get_clue(after)
    for room in after.current.repaired - before.current.repaired:
        yield events.RepairsChanged(
            gen=_UNNUMBERED,
            n=_UNNUMBERED,
            cause="repair",
            room=room,
            repairs=after.repairs,
            clue=clue,
        )
    sabotaged = after.current.sabotaged
    if sabotaged and sabotaged != before.current.sabotaged:
        yield events.RepairsChanged(
            gen=_UNNUMBERED,
            n=_UNNUMBERED,
            cause="sabotage",
            room=sabotaged,
            repairs=after.repairs,
            clue=clue,
        )


def _show_count(count: match_state.Count | None) -> events.Tally | None:
    """Show the result of one of the two votes.

    Args:
        count: The result, if it was asked.

    Returns:
        Its public part.
    """
    if count is None:
        return None
    return events.Tally(
        votes=count.votes,
        nobody=count.nobody,
        accused=count.accused,
        is_right=count.is_right,
    )


def _show_result(result: match_state.Result) -> events.VotesCounted:
    """Show the result of the votes. It is the same for everybody.

    Args:
        result: The result.

    Returns:
        The event.
    """
    return events.VotesCounted(
        gen=_UNNUMBERED,
        n=_UNNUMBERED,
        impostor=_show_count(result.impostor),
        ai=_show_count(result.ai),
    )


def _reveal_topics(
    match: match_state.Match,
) -> tuple[events.RevealedTopic, ...]:
    """Reveal the topics at the end of a match.

    Args:
        match: Last state.

    Returns:
        The topics of each round that was answered.
    """
    return tuple(
        events.RevealedTopic(
            round=record.round,
            group=match.topics[record.round - 1].group,
            impostor=match.topics[record.round - 1].impostor
            if record.had_impostor
            else None,
            named=record.named,
        )
        for record in match.topic_records
    )


def _reveal_enemies(match: match_state.Match) -> events.MatchEnded:
    """Reveal who was who at the end of a match.

    Args:
        match: Last state.

    Returns:
        The event. The group wins when no enemy is left and it expelled one at
        least: an impostor who leaves is not a victory.
    """
    enemies = []
    for character in match.characters:
        is_in_play = character.status == "in_play"
        if character.is_impostor:
            enemies.append(
                events.RevealedEnemy(
                    character=character.id,
                    role="impostor",
                    has_won=is_in_play,
                    replaced_round=None,
                    expelled_round=character.expelled_round,
                    lines=(),
                )
            )
        if character.replaced_round is not None:
            enemies.append(
                events.RevealedEnemy(
                    character=character.id,
                    role="ai",
                    has_won=is_in_play and character.is_ai,
                    replaced_round=character.replaced_round,
                    expelled_round=character.expelled_round,
                    lines=tuple(
                        player_view.show_line(line)
                        for line in match.lines
                        if line.is_ai and line.character == character.id
                    ),
                )
            )
    has_expelled = any(c.expelled_round is not None for c in match.characters)
    return events.MatchEnded(
        gen=_UNNUMBERED,
        n=_UNNUMBERED,
        crew_has_won=has_expelled
        and not match_state.has_impostor(match)
        and not match_state.has_ai(match),
        enemies=tuple(enemies),
        topics=_reveal_topics(match),
    )


def _show_everything(
    match: match_state.Match, participant: match_state.Participant
) -> Iterator[events.ServerEvent]:
    """Show the whole match, with what is going on now.

    Args:
        match: State of the match.
        participant: Who looks.

    Yields:
        The view, the walks, and the result of the votes or of the match.
    """
    yield events.ViewReplaced(
        gen=_UNNUMBERED,
        n=_UNNUMBERED,
        view=player_view.build_view(match, participant),
    )
    for character in player_view.list_visible(match, participant):
        if walking.is_walking(character, match.now_ms):
            yield _show_walk(match, participant, character)
    if match.phase in {"result", "reveal"} and match.current.result:
        yield _show_result(match.current.result)
    if match.phase == "reveal":
        yield _reveal_enemies(match)


def _compare_facts(
    before: match_state.Match,
    after: match_state.Match,
    participant: match_state.Participant,
) -> Iterator[events.ServerEvent]:
    """Tell what changed apart from the positions and the chat.

    Args:
        before: Previous state.
        after: New state.
        participant: Who looks.

    Yields:
        The events.
    """
    if (before.phase, before.round) != (after.phase, after.round):
        yield events.PhaseStarted(
            gen=_UNNUMBERED,
            n=_UNNUMBERED,
            phase=after.phase,
            round=after.round,
            ends_at_ms=after.phase_ends_at_ms,
        )
    result = after.current.result
    if result and result != before.current.result:
        yield _show_result(result)
    yield from _compare_repairs(before, after)
    encounter_end = player_view.find_encounter_end(after, participant)
    if encounter_end != player_view.find_encounter_end(before, participant):
        yield events.EncounterChanged(
            gen=_UNNUMBERED, n=_UNNUMBERED, ends_at_ms=encounter_end
        )
    room_repair = player_view.show_room_repair(after, participant)
    if room_repair != player_view.show_room_repair(before, participant):
        yield events.RoomRepairChanged(
            gen=_UNNUMBERED, n=_UNNUMBERED, room_repair=room_repair
        )
    answers = player_view.list_answers(after)
    if answers and answers != player_view.list_answers(before):
        yield events.AnswersShown(
            gen=_UNNUMBERED, n=_UNNUMBERED, answers=answers
        )
    known: tuple[views.PublicCharacter, ...] = player_view.list_characters(
        before, participant
    )
    for old, new in zip(
        known, player_view.list_characters(after, participant), strict=True
    ):
        if old.status != new.status:
            yield events.StatusChanged(
                gen=_UNNUMBERED,
                n=_UNNUMBERED,
                character=new.id,
                status=new.status,
            )
    own = player_view.build_secrets(after, participant)
    if own != player_view.build_secrets(before, participant):
        yield events.SecretsChanged(gen=_UNNUMBERED, n=_UNNUMBERED, own=own)


def _is_explained(before: match_state.Match, after: match_state.Match) -> bool:
    """Tell whether the events say why the clue and the votes changed.

    Args:
        before: Previous state.
        after: New state.

    Returns:
        Whether they do. A repair brings the clue, but nothing tells that it is
        about another elimination, or that a vote will not be asked anymore.
    """
    has_repair = before.current.repaired != after.current.repaired
    has_same_clue = player_view.get_clue(before) == player_view.get_clue(after)
    has_same_votes = player_view.list_votes(before) == player_view.list_votes(
        after
    )
    return has_same_votes and (has_repair or has_same_clue)


def _compare_states(
    before: match_state.Match,
    after: match_state.Match,
    participant: match_state.Participant,
) -> Iterator[events.ServerEvent]:
    """Tell a participant what changed for them.

    Args:
        before: Previous state.
        after: New state.
        participant: Who looks.

    Yields:
        The events. There is a whole view when no other event can explain the
        change, such as when they start to see everything.
    """
    has_opened_eyes = player_view.can_see_all(
        after, participant
    ) and not player_view.can_see_all(before, participant)
    if has_opened_eyes or not _is_explained(before, after):
        yield from _show_everything(after, participant)
        return
    yield from _compare_facts(before, after, participant)
    yield from _compare_positions(before, after, participant)
    said = after.lines[len(before.lines) :]
    for line in player_view.show_lines(after, participant, said):
        yield events.CharacterSpoke(gen=_UNNUMBERED, n=_UNNUMBERED, line=line)
    if after.phase == "reveal" and before.phase != "reveal":
        yield _reveal_enemies(after)


def _number(
    found: Iterator[events.ServerEvent], gen: int, first_n: int
) -> tuple[events.ServerEvent, ...]:
    """Number the events of a participant.

    Args:
        found: The events, in order.
        gen: Number of the process that has the room.
        first_n: Number of the first one.

    Returns:
        The events, without gaps.
    """
    return tuple(
        event.model_copy(update={"gen": gen, "n": n})
        for n, event in enumerate(found, first_n)
    )


def build_events(
    before: match_state.Match,
    steps: Sequence[match_state.Match],
    participant: match_state.Participant,
    gen: int,
    first_n: int,
) -> tuple[events.ServerEvent, ...]:
    """Build what a participant receives after something happens.

    Args:
        before: State that they already know.
        steps: States that came after it, in order.
        participant: Who looks. An AI only receives what happens while it has
            the character, so start with a state where it already has it.
        gen: Number of the process that has the room.
        first_n: Number of the next event of this participant.

    Returns:
        The events, which may be none.
    """
    found = itertools.chain.from_iterable(
        _compare_states(old, new, participant)
        for old, new in itertools.pairwise((before, *steps))
    )
    return _number(found, gen, first_n)


def build_snapshot(
    match: match_state.Match,
    participant: match_state.Participant,
    gen: int,
    first_n: int,
) -> tuple[events.ServerEvent, ...]:
    """Build what a participant receives when they connect.

    Args:
        match: State of the match, at the current time.
        participant: Who looks.
        gen: Number of the process that has the room.
        first_n: Number of the next event of this participant.

    Returns:
        The whole view, and what is going on now.
    """
    return _number(_show_everything(match, participant), gen, first_n)
