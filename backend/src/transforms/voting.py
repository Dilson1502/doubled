"""Count the votes and apply what the group decided."""

import collections
import dataclasses

from src.transforms import match_state


def has_majority(votes: int, living: int) -> bool:
    """Tell whether at least half of the characters in play agree.

    Args:
        votes: Characters that agree.
        living: Characters in play.

    Returns:
        Whether they are enough.
    """
    return votes > 0 and votes * 2 >= living


def _find_accused(votes: dict[str, int], living: int) -> str | None:
    """Find whom the group accuses.

    Args:
        votes: Votes that each character received.
        living: Characters in play.

    Returns:
        The character with most votes, or nothing after a tie or without half
        of the characters in play. With half of them, "nobody" cannot win.
    """
    top = max(votes.values(), default=0)
    leaders = [name for name, count in votes.items() if count == top]
    has_accused = len(leaders) == 1 and has_majority(top, living)
    return leaders[0] if has_accused else None


def _count_votes(
    match: match_state.Match,
    choices: dict[str, str | None],
    enemies: frozenset[str],
) -> match_state.Count:
    """Count one of the two votes.

    Args:
        match: State of the match.
        choices: Whom each voter accuses, or nobody.
        enemies: Characters that make the accusation right.

    Returns:
        The result.
    """
    living = {c.id for c in match_state.list_in_play(match)}
    votes = collections.Counter(
        accused for accused in choices.values() if accused in living
    )
    # Keep the order of the characters: the order of arrival would tell who
    # voted first.
    ordered = {c.id: votes[c.id] for c in match.characters if votes[c.id]}
    nobody = len(choices) - votes.total()
    accused = _find_accused(ordered, len(living))
    is_right = None if accused is None else accused in enemies
    return match_state.Count(ordered, nobody, accused, is_right)


def _list_wrong_voters(
    count: match_state.Count | None, choices: dict[str, str | None]
) -> list[str]:
    """List who loses a life because of a vote.

    Args:
        count: Result of the vote, if it was asked.
        choices: Whom each voter accused.

    Returns:
        The voters that accused whom the group accused by mistake.
    """
    if count is None or count.is_right is not False:
        return []
    return [who for who, accused in choices.items() if accused == count.accused]


def _expel(
    character: match_state.Character, result: match_state.Result, round_: int
) -> match_state.Character:
    """Expel an enemy that the group discovered.

    Args:
        character: Any character.
        result: Result of both votes.
        round_: Current round.

    Returns:
        The character. If it had an AI, its person comes back with a life at
        least, unless they left.
    """
    impostor, ai = result.impostor, result.ai
    if impostor and impostor.is_right and impostor.accused == character.id:
        return dataclasses.replace(
            character, status="expelled", expelled_round=round_
        )
    if ai and ai.is_right and ai.accused == character.id:
        return dataclasses.replace(
            character,
            is_ai=False,
            expelled_round=round_,
            lives=max(character.lives, 1),
            status="in_play" if character.has_person else "expelled",
        )
    return character


def resolve_votes(match: match_state.Match) -> match_state.Match:
    """Count both votes, take the lives and expel whoever was discovered.

    Args:
        match: State when the vote ends.

    Returns:
        The new state, with the result.
    """
    voters = [c for c in match_state.list_in_play(match) if c.lives > 0]
    empty = match_state.Ballot(None, None)
    ballots = {c.id: match.current.ballots.get(c.id, empty) for c in voters}
    for_impostor = {who: ballot.impostor for who, ballot in ballots.items()}
    for_ai = {who: ballot.ai for who, ballot in ballots.items()}
    impostors = frozenset(c.id for c in match.characters if c.is_impostor)
    ais = frozenset(c.id for c in match.characters if c.is_ai)
    result = match_state.Result(
        impostor=_count_votes(match, for_impostor, impostors)
        if match_state.has_impostor(match)
        else None,
        ai=_count_votes(match, for_ai, ais)
        if match_state.has_ai(match)
        else None,
    )
    lost = collections.Counter(
        _list_wrong_voters(result.impostor, for_impostor)
        + _list_wrong_voters(result.ai, for_ai)
    )
    match = match_state.replace_characters(
        match,
        [
            _expel(
                dataclasses.replace(c, lives=max(c.lives - lost[c.id], 0)),
                result,
                match.round,
            )
            for c in match.characters
        ],
    )
    return dataclasses.replace(
        match, current=dataclasses.replace(match.current, result=result)
    )
