"""Check what a player asks for, and do it when the rules allow it."""

import dataclasses
from typing import Final

from src.config import rules
from src.io.schemas import actions
from src.io.schemas import names
from src.io.schemas import station
from src.transforms import match_state
from src.transforms import phases
from src.transforms import topics
from src.transforms import voting
from src.transforms import walking

_MS: Final = 1000


class RejectedError(Exception):
    """Report that an action is against the rules.

    Attributes:
        code: Reason, which never reveals a role.
    """

    def __init__(self, code: names.RejectionCode) -> None:
        """Keep the reason.

        Args:
            code: Reason.
        """
        super().__init__(code)
        self.code = code


def _require_phase(match: match_state.Match, *phases_: names.Phase) -> None:
    """Reject an action that comes in another phase.

    Args:
        match: State of the match.
        *phases_: Phases that admit the action.

    Raises:
        RejectedError: If the current one is not among them.
    """
    if match.phase not in phases_:
        raise RejectedError("wrong_phase")


def _require(is_allowed: bool) -> None:
    """Reject an action that the rules do not allow.

    Args:
        is_allowed: Whether they do.

    Raises:
        RejectedError: If they do not.
    """
    if not is_allowed:
        raise RejectedError("not_allowed")


def _change_round(
    match: match_state.Match, current: match_state.RoundFacts
) -> match_state.Match:
    """Change what is known about the current round.

    Args:
        match: State of the match.
        current: The new facts.

    Returns:
        The new state.
    """
    return dataclasses.replace(match, current=current)


def forget_encounters(
    match: match_state.Match, *zones: names.Zone
) -> match_state.Match:
    """Let the characters of some zones start another conversation.

    Args:
        match: State of the match.
        *zones: Zones where somebody has just come or gone.

    Returns:
        The new state.
    """
    encounters = {
        zone: started
        for zone, started in match.current.encounters.items()
        if zone not in zones
    }
    return _change_round(
        match, dataclasses.replace(match.current, encounters=encounters)
    )


def stop_repair(
    match: match_state.Match, character_id: str
) -> match_state.Match:
    """Stop the repair of a character, and of whoever repairs with it.

    Args:
        match: State of the match.
        character_id: Who moves or leaves.

    Returns:
        The new state.
    """
    stopped = {
        character_id,
        match_state.get_character(match, character_id).repair_partner,
    }
    return match_state.replace_characters(
        match,
        [
            dataclasses.replace(
                c,
                is_asking_for_help=False,
                repair_ends_at_ms=None,
                repair_partner=None,
            )
            for c in match.characters
            if c.id in stopped
        ],
    )


def _move(
    match: match_state.Match,
    actor: match_state.Character,
    destination: station.Tile,
) -> match_state.Match:
    """Start to walk, which cancels a repair.

    Args:
        match: State of the match.
        actor: Who asks.
        destination: Last tile.

    Returns:
        The new state.

    Raises:
        RejectedError: If the rules do not allow it.
    """
    _require_phase(match, "map")
    origin = walking.locate(actor, match.now_ms)
    path = walking.find_path(origin, destination)
    if path is None:
        raise RejectedError("unreachable")
    walk = match_state.Walk(path, match.now_ms) if len(path) > 1 else None
    if walk is None and not walking.is_walking(actor, match.now_ms):
        return match
    moved = dataclasses.replace(actor, tile=origin, walk=walk)
    return stop_repair(match_state.replace_characters(match, [moved]), actor.id)


def _talk(
    match: match_state.Match,
    participant: match_state.Participant,
    actor: match_state.Character,
    text: str,
) -> match_state.Match:
    """Say something to the same zone, or to everybody in a meeting.

    Args:
        match: State of the match.
        participant: Who asks, which may be an AI.
        actor: Its character.
        text: What it says.

    Returns:
        The new state.

    Raises:
        RejectedError: If the rules do not allow it.
    """
    _require_phase(match, "map", "meeting")
    if topics.is_quoting(match, actor.id, text):
        raise RejectedError("quotes_topic")
    zone = actor.zone if match.phase == "map" else None
    listeners = match_state.list_in_play(match)
    if zone:
        listeners = match_state.list_in_zone(match, zone)
        _require(len(listeners) > 1)
        started = match.current.encounters.get(zone, match.now_ms)
        _require(match.now_ms < started + rules.ENCOUNTER_S * _MS)
        encounters = {**match.current.encounters, zone: started}
        match = _change_round(
            match, dataclasses.replace(match.current, encounters=encounters)
        )
    line = match_state.Line(
        character=actor.id,
        text=text,
        room=zone,
        said_at_ms=match.now_ms,
        heard_by=frozenset(c.id for c in listeners),
        is_ai=participant.is_ai,
    )
    return dataclasses.replace(match, lines=(*match.lines, line))


def can_repair_alone(match: match_state.Match) -> bool:
    """Tell whether few players are left, so that one is enough to repair.

    Args:
        match: State of the match.

    Returns:
        Whether they are few. Count whoever was eliminated in secret: the
        answer would reveal it.
    """
    known = [
        c
        for c in match.characters
        if c.status == "in_play" or c.id in match.unannounced
    ]
    return len(known) <= rules.MAX_PLAYERS_TO_REPAIR_ALONE


def _repair(
    match: match_state.Match, actor: match_state.Character
) -> match_state.Match:
    """Stop, and help to repair the room or ask for help.

    Args:
        match: State of the match.
        actor: Who asks.

    Returns:
        The new state. The repair starts when there are two, or at once when
        few players are left.
    """
    _require_phase(match, "map")
    _require(actor.zone != "hallway")
    _require(actor.zone not in match.current.repaired)
    _require(match.repairs < match.limits.repairs_goal)
    if actor.repair_ends_at_ms is not None:
        return match
    others = [
        c
        for c in match_state.list_in_zone(match, actor.zone)
        if c.id != actor.id
    ]
    _require(not any(c.repair_partner for c in others))
    partner = next(
        (c for c in others if c.is_asking_for_help or c.repair_ends_at_ms), None
    )
    started = dataclasses.replace(
        actor, tile=walking.locate(actor, match.now_ms), walk=None
    )
    if partner is None:
        if can_repair_alone(match):
            ends_at_ms = match.now_ms + rules.REPAIR_ALONE_S * _MS
            started = dataclasses.replace(
                started, is_asking_for_help=False, repair_ends_at_ms=ends_at_ms
            )
        else:
            started = dataclasses.replace(started, is_asking_for_help=True)
        return match_state.replace_characters(match, [started])
    ends_at_ms = match.now_ms + rules.REPAIR_S * _MS
    if partner.repair_ends_at_ms is not None:
        # Help somebody who started alone: never make them wait longer.
        ends_at_ms = min(ends_at_ms, partner.repair_ends_at_ms)
    return match_state.replace_characters(
        match,
        [
            dataclasses.replace(
                one,
                is_asking_for_help=False,
                repair_ends_at_ms=ends_at_ms,
                repair_partner=other.id,
            )
            for one, other in ((started, partner), (partner, started))
        ],
    )


def end_repair(
    match: match_state.Match, actor: match_state.Character
) -> match_state.Match:
    """Count a repair. Nobody needs help in that room anymore.

    Args:
        match: State of the match.
        actor: One of those who finish.

    Returns:
        The new state.
    """
    room = actor.zone
    match = match_state.replace_characters(
        match,
        [
            dataclasses.replace(
                c,
                is_asking_for_help=False,
                repair_ends_at_ms=None,
                repair_partner=None,
            )
            for c in match_state.list_in_zone(match, room)
        ],
    )
    if room == "hallway":
        return match
    # Stop at the goal: other rooms may finish the repairs that they started.
    goal = match.limits.repairs_goal
    repairs = min(match.repairs + 1, goal)
    return dataclasses.replace(
        match,
        repairs=repairs,
        is_clue_open=match.is_clue_open or repairs >= goal,
        current=dataclasses.replace(
            match.current, repaired=match.current.repaired | {room}
        ),
    )


def _sabotage(
    match: match_state.Match, actor: match_state.Character
) -> match_state.Match:
    """Undo some repairs. Everybody learns the room, but not who did it.

    Args:
        match: State of the match.
        actor: Who asks.

    Returns:
        The new state.
    """
    _require_phase(match, "map")
    _require(actor.is_impostor and not match.current.has_acted)
    _require(actor.repair_ends_at_ms is None)
    room = actor.zone
    if room == "hallway":
        raise RejectedError("not_allowed")
    return dataclasses.replace(
        match,
        repairs=max(match.repairs - rules.REPAIRS_LOST_BY_SABOTAGE, 0),
        current=dataclasses.replace(
            match.current, has_acted=True, sabotaged=room
        ),
    )


def _eliminate(
    match: match_state.Match, actor: match_state.Character, target: str
) -> match_state.Match:
    """Eliminate the only other character of the zone.

    Args:
        match: State of the match.
        actor: Who asks.
        target: Identifier of the victim.

    Returns:
        The new state. If the target is an AI, it only reveals it to the
        impostor. Otherwise, the others learn it in the next meeting.
    """
    _require_phase(match, "map")
    _require(actor.is_impostor and not match.current.has_acted)
    _require(match.round >= rules.FIRST_ROUND_WITH_ELIMINATIONS)
    _require(match.eliminations < match.limits.max_eliminations)
    _require(target != actor.id)
    together = {c.id for c in match_state.list_in_zone(match, actor.zone)}
    _require(together == {actor.id, target})
    # Keep whoever repairs safe, and stop the impostor while repairing.
    victim = match_state.get_character(match, target)
    _require(actor.repair_ends_at_ms is None)
    _require(victim.repair_ends_at_ms is None)
    match = _change_round(
        match, dataclasses.replace(match.current, has_acted=True)
    )
    if victim.is_ai:
        return dataclasses.replace(match, found_ais=match.found_ais | {target})
    match = match_state.replace_characters(
        match,
        [
            dataclasses.replace(
                victim,
                status="eliminated",
                walk=None,
                is_asking_for_help=False,
            )
        ],
    )
    match = dataclasses.replace(
        match,
        eliminations=match.eliminations + 1,
        unannounced=match.unannounced | {target},
        current=dataclasses.replace(match.current, eliminated_in=actor.zone),
    )
    return forget_encounters(match, actor.zone)


def _request_meeting(
    match: match_state.Match, actor: match_state.Character
) -> match_state.Match:
    """Ask for the meeting, which starts when half of the players want it.

    Args:
        match: State of the match.
        actor: Who asks.

    Returns:
        The new state.
    """
    _require_phase(match, "map")
    _require(actor.zone == "hallway")
    requests = match.current.meeting_requests | {actor.id}
    match = _change_round(
        match, dataclasses.replace(match.current, meeting_requests=requests)
    )
    living = {c.id for c in match_state.list_in_play(match)}
    if voting.has_majority(len(requests & living), len(living)):
        return phases.end_phase(match)
    return match


def _answer_topic(
    match: match_state.Match, actor: match_state.Character, named: str
) -> match_state.Match:
    """Save whom a character names for the topic, or replace it.

    Args:
        match: State of the match.
        actor: Who asks.
        named: Any other character, even if it is out of the match.

    Returns:
        The new state.
    """
    _require_phase(match, "topic")
    _require(named in {c.id for c in match.characters} - {actor.id})
    answers = {**match.current.named, actor.id: named}
    return _change_round(
        match, dataclasses.replace(match.current, named=answers)
    )


def _vote(
    match: match_state.Match,
    actor: match_state.Character,
    ballot: match_state.Ballot,
) -> match_state.Match:
    """Save the accusations of a character, or replace them.

    Args:
        match: State of the match.
        actor: Who asks.
        ballot: Its accusations.

    Returns:
        The new state.
    """
    _require_phase(match, "vote")
    _require(actor.lives > 0)
    _require(ballot.impostor is None or match_state.has_impostor(match))
    _require(ballot.ai is None or match_state.has_ai(match))
    accused = [who for who in (ballot.impostor, ballot.ai) if who is not None]
    _require(len(accused) == len(set(accused)))
    options = {c.id for c in match_state.list_in_play(match)} - {actor.id}
    _require(options.issuperset(accused))
    ballots = {**match.current.ballots, actor.id: ballot}
    return _change_round(
        match, dataclasses.replace(match.current, ballots=ballots)
    )


def _check_prediction(
    match: match_state.Match,
    participant: match_state.Participant,
    accused: str,
) -> None:
    """Check a guess of somebody who is not playing. It changes nothing.

    Args:
        match: State of the match.
        participant: Who asks.
        accused: Whom they think that the group will accuse.
    """
    _require_phase(match, "map", "topic", "meeting", "vote")
    own = match_state.get_character(match, participant.character)
    _require(not participant.is_ai)
    _require(own.is_ai or own.status != "in_play")
    # Accept somebody whose elimination is not known yet: the rejection would
    # reveal it.
    options = {c.id for c in match_state.list_in_play(match)}
    _require(accused in options | match.unannounced)


def _is_in_control(
    character: match_state.Character, participant: match_state.Participant
) -> bool:
    """Tell whether somebody can still act through a character.

    It discards the late actions of a replaced person and of an expelled AI.

    Args:
        character: The character.
        participant: Who asks.

    Returns:
        Whether they can.
    """
    return (
        character.status == "in_play" and character.is_ai == participant.is_ai
    )


def apply_action(
    match: match_state.Match,
    participant: match_state.Participant,
    action: actions.ClientAction,
) -> match_state.Match:
    """Do what a participant asks for, at the moment of the state.

    Args:
        match: State of the match.
        participant: Who asks.
        action: What they ask for.

    Returns:
        The new state.

    Raises:
        RejectedError: If the rules do not allow it.
    """
    if isinstance(
        action, actions.SetLanguage | actions.Heartbeat | actions.Stay
    ):
        return match
    if isinstance(action, actions.Predict):
        _check_prediction(match, participant, action.accused)
        return match
    actor = match_state.get_character(match, participant.character)
    _require(_is_in_control(actor, participant))
    match action:
        case actions.Move():
            changed = _move(match, actor, action.to)
        case actions.Talk():
            changed = _talk(match, participant, actor, action.text)
        case actions.Repair():
            changed = _repair(match, actor)
        case actions.Sabotage():
            changed = _sabotage(match, actor)
        case actions.Eliminate():
            changed = _eliminate(match, actor, action.target)
        case actions.RequestMeeting():
            changed = _request_meeting(match, actor)
        case actions.AnswerTopic():
            changed = _answer_topic(match, actor, action.named)
        case actions.Vote():
            ballot = match_state.Ballot(action.impostor, action.ai)
            changed = _vote(match, actor, ballot)
    return changed
