"""Build what one participant may see, field by field, from the state.

Everything that leaves the server about a match goes through here: the events
are made of the same parts as the view.
"""

from collections.abc import Iterable
from typing import Final

from src.config import rules
from src.io.schemas import names
from src.io.schemas import views
from src.transforms import match_state
from src.transforms import topics
from src.transforms import walking

_MS: Final = 1000


def can_see_all(
    match: match_state.Match, participant: match_state.Participant
) -> bool:
    """Tell whether a participant sees the whole station.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        Whether they are a person who will not play again in this match. A
        replaced person may come back, so they only see what their character
        sees.
    """
    own = match_state.get_character(match, participant.character)
    return not participant.is_ai and (
        own.status != "in_play" or not own.has_person
    )


def list_visible(
    match: match_state.Match, participant: match_state.Participant
) -> tuple[match_state.Character, ...]:
    """List the characters that a participant sees on the map.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        The ones of the same zone, or all of them for whoever sees all.
    """
    if can_see_all(match, participant):
        return match_state.list_in_play(match)
    own = match_state.get_character(match, participant.character)
    return match_state.list_in_zone(match, own.zone)


def _choose_standing(own: match_state.Character) -> names.Standing:
    """Choose what a person can do now.

    Args:
        own: Their character.

    Returns:
        Their standing. Whoever left is like an eliminated player.
    """
    if own.status == "expelled":
        return "expelled"
    if own.status != "in_play" or not own.has_person:
        return "eliminated"
    return "replaced" if own.is_ai else "playing"


def _list_known_ais(
    match: match_state.Match, participant: match_state.Participant
) -> tuple[str, ...]:
    """List the characters with an AI that a participant knows about.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        Their identifiers.
    """
    own = match_state.get_character(match, participant.character)
    known = {own.id}
    if own.is_impostor:
        known |= match.found_ais
    is_complete = can_see_all(match, participant)
    return tuple(
        c.id
        for c in match_state.list_in_play(match)
        if c.is_ai and (is_complete or c.id in known)
    )


def _find_known_impostor(
    match: match_state.Match, participant: match_state.Participant
) -> str | None:
    """Find the impostor, if a participant knows who it is.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        The character, or nothing.
    """
    is_complete = can_see_all(match, participant)
    return next(
        (
            c.id
            for c in match.characters
            if c.is_impostor and (is_complete or c.id == participant.character)
        ),
        None,
    )


def _show_both_topics(
    match: match_state.Match, participant: match_state.Participant
) -> views.BothTopics | None:
    """Show both topics of the round to whoever is out of the match.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        The topics, or nothing for the others and before they are asked.
    """
    is_asked = match.phase != "map" and bool(match.topics)
    if not is_asked or not can_see_all(match, participant):
        return None
    topic = match.topics[match.round - 1]
    return views.BothTopics(
        group=topic.group,
        impostor=topic.impostor if match_state.has_impostor(match) else None,
    )


def build_secrets(
    match: match_state.Match, participant: match_state.Participant
) -> views.Secrets:
    """Build what only a participant knows.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        Their secrets.

    Raises:
        ValueError: If it is an AI that does not control the character.
    """
    own = match_state.get_character(match, participant.character)
    if participant.is_ai and not own.is_ai:
        raise ValueError("This AI does not control the character")
    role: names.Role = "crew"
    if participant.is_ai:
        role = "ai"
    elif own.is_impostor:
        role = "impostor"
    # Do not tell the last topic to whoever left without hearing it.
    is_out = can_see_all(match, participant)
    topic = None if is_out else topics.get_topic(match, own.id)
    is_playing = own.status == "in_play" and own.is_ai == participant.is_ai
    return views.Secrets(
        character=own.id,
        role=role,
        standing="playing" if participant.is_ai else _choose_standing(own),
        lives=own.lives,
        can_vote=is_playing and own.lives > 0,
        can_act=is_playing and own.is_impostor and not match.current.has_acted,
        impostor=_find_known_impostor(match, participant),
        ais=_list_known_ais(match, participant),
        topic=topic,
        has_other_topic=topic is not None
        and topic != match.topics[match.round - 1].group,
        topic_answer=None if is_out else match.current.named.get(own.id),
        both_topics=_show_both_topics(match, participant),
    )


def list_characters(
    match: match_state.Match, participant: match_state.Participant
) -> tuple[views.PublicCharacter, ...]:
    """List what a participant knows about each character.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        The characters. One that was eliminated looks in play until the next
        meeting announces it.
    """
    is_complete = can_see_all(match, participant)
    return tuple(
        views.PublicCharacter(
            id=c.id,
            name=c.name,
            color=c.color,
            status=c.status
            if is_complete or c.id not in match.unannounced
            else "in_play",
        )
        for c in match.characters
    )


def show_position(
    match: match_state.Match, character: match_state.Character
) -> views.Position:
    """Show where a character is.

    Args:
        match: State of the match.
        character: A character that the participant sees.

    Returns:
        Its position.
    """
    return views.Position(
        character=character.id, tile=walking.locate(character, match.now_ms)
    )


def show_lines(
    match: match_state.Match,
    participant: match_state.Participant,
    lines: Iterable[match_state.Line],
) -> tuple[views.ChatLine, ...]:
    """Show the lines that a participant has heard or read.

    Args:
        match: State of the match.
        participant: Who looks.
        lines: Some lines of the match.

    Returns:
        The lines that they may see, without saying who controlled whom.
    """
    is_complete = can_see_all(match, participant)
    return tuple(
        show_line(line)
        for line in lines
        if is_complete or participant.character in line.heard_by
    )


def show_line(line: match_state.Line) -> views.ChatLine:
    """Show a line without saying who wrote it or heard it.

    Args:
        line: The line.

    Returns:
        Its public part.
    """
    return views.ChatLine(
        character=line.character,
        text=line.text,
        room=line.room,
        said_at_ms=line.said_at_ms,
    )


def get_clue(match: match_state.Match) -> names.Zone | None:
    """Return the clue, if the repairs have given it.

    Args:
        match: State of the match.

    Returns:
        The zone, or nothing. A later sabotage does not hide it again.
    """
    return match.clue if match.is_clue_open else None


def find_encounter_end(
    match: match_state.Match, participant: match_state.Participant
) -> int | None:
    """Find when the conversation of the zone of a character ends.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        The time, which may have passed, or nothing when nobody has talked
        there or the participant cannot talk again in this match.
    """
    if match.phase != "map" or can_see_all(match, participant):
        return None
    own = match_state.get_character(match, participant.character)
    started = match.current.encounters.get(own.zone)
    return None if started is None else started + rules.ENCOUNTER_S * _MS


def show_room_repair(
    match: match_state.Match, participant: match_state.Participant
) -> views.RoomRepair | None:
    """Show who repairs or asks for help in the zone of a character.

    Args:
        match: State of the match.
        participant: Who looks.

    Returns:
        The repair. Nobody in another zone learns who did it.
    """
    if match.phase != "map" or can_see_all(match, participant):
        return None
    own = match_state.get_character(match, participant.character)
    here = match_state.list_in_zone(match, own.zone)
    # Show a repair that goes on before somebody who still waits for help.
    repairing = [c for c in here if c.repair_ends_at_ms is not None]
    found = repairing or [c for c in here if c.is_asking_for_help]
    if not found:
        return None
    return views.RoomRepair(
        characters=tuple(c.id for c in found),
        ends_at_ms=found[0].repair_ends_at_ms,
    )


def list_answers(match: match_state.Match) -> tuple[views.TopicAnswer, ...]:
    """List whom each character named. It is the same for everybody.

    Args:
        match: State of the match.

    Returns:
        The answers, or none until the time to answer ends.
    """
    return tuple(
        views.TopicAnswer(character=character, named=named)
        for character, named in match.current.answers.items()
    )


def list_votes(match: match_state.Match) -> tuple[names.EnemyRole, ...]:
    """List the enemies that the group still votes for.

    Args:
        match: State of the match.

    Returns:
        Their roles. It is the same for everybody, and it says "ai" from the
        start: who has been replaced, and when, stays hidden.
    """
    votes: list[names.EnemyRole] = []
    if match_state.has_impostor(match):
        votes.append("impostor")
    if match_state.has_ai(match):
        votes.append("ai")
    return tuple(votes)


def build_view(
    match: match_state.Match, participant: match_state.Participant
) -> views.PlayerView:
    """Build the whole match as a participant may see it.

    Args:
        match: State of the match, at the current time.
        participant: Who looks: a person, or the AI that took their character.

    Returns:
        The view.
    """
    return views.PlayerView(
        # Change it when the solo mode, which is on hold, has its own rules.
        mode="group",
        phase=match.phase,
        phase_ends_at_ms=match.phase_ends_at_ms,
        now_ms=match.now_ms,
        round=match.round,
        rounds=match.limits.rounds,
        repairs=match.repairs,
        repairs_goal=match.limits.repairs_goal,
        clue=get_clue(match),
        # Sort them: the order of a set changes from one process to another.
        repaired_rooms=tuple(sorted(match.current.repaired)),
        encounter_ends_at_ms=find_encounter_end(match, participant),
        room_repair=show_room_repair(match, participant),
        other_topics=match.limits.other_topics if match.topics else 0,
        answers=list_answers(match),
        votes=list_votes(match),
        own=build_secrets(match, participant),
        characters=list_characters(match, participant),
        positions=tuple(
            show_position(match, c) for c in list_visible(match, participant)
        ),
        chat=show_lines(match, participant, match.lines),
    )
