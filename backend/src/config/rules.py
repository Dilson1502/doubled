"""Set the numbers of the game, which will change after playing with people."""

import dataclasses
from typing import Final

MIN_PLAYERS: Final = 4
MAX_PLAYERS: Final = 8

MAP_S: Final = 75
ENCOUNTER_S: Final = 30
# Answer the topic of the round just before the meeting.
TOPIC_S: Final = 20
MEETING_S: Final = 90
VOTE_S: Final = 20
RESULT_S: Final = 15

# Repair in pairs. With this many players in play, one can also do it alone.
REPAIR_S: Final = 5
REPAIR_ALONE_S: Final = 10
MAX_PLAYERS_TO_REPAIR_ALONE: Final = 4
REPAIRS_LOST_BY_SABOTAGE: Final = 1
# Set the repairs that give the clue, by the rounds of the match.
REPAIRS_GOALS: Final = {3: 4, 5: 6}
# Give the impostor another topic in this many rounds, by the rounds of the
# match. The more there are, the sooner the group finds the impostor.
ROUNDS_WITH_OTHER_TOPIC: Final = {3: 2, 5: 3}
FIRST_ROUND_WITH_ELIMINATIONS: Final = 2

# Remove from the game whoever does not come back in this time.
ABSENCE_LIMIT_S: Final = 60
# Warn this long before a quiet room closes. The setting ROOM_QUIET_MINUTES says
# when it does.
CLOSING_NOTICE_S: Final = 120

INTERVIEW_QUESTIONS: Final = 4
MAX_ANSWER_CHARS: Final = 300
MAX_NAME_CHARS: Final = 12
MAX_CHAT_CHARS: Final = 200


MIN_LIVES: Final = 1
MAX_LIVES: Final = 3
# Accept this many in the messages and the tables. The setting MAX_AIS_PER_ROOM
# says how many a room can have today.
MAX_AIS: Final = 2
DEFAULT_AIS: Final = 1

# Take these characters, AIs and lives in the solo mode: a person and five
# characters of the server.
SOLO_CHARACTERS: Final = 6
SOLO_AIS: Final = 1


@dataclasses.dataclass(frozen=True)
class MatchRules:
    """Hold the numbers that depend on the players and on the AIs.

    Attributes:
        rounds: Rounds of the match.
        has_impostor: Whether one of the players is the impostor.
        max_eliminations: Players that the impostor can eliminate. It keeps at
            least two real crew members until the end.
        default_lives: Lives of each player, unless the host chooses others.
    """

    rounds: int
    has_impostor: bool
    max_eliminations: int
    default_lives: int

    @property
    def repairs_goal(self) -> int:
        """Return the repairs that give the clue."""
        return REPAIRS_GOALS[self.rounds]

    @property
    def other_topics(self) -> int:
        """Return the rounds where the impostor gets another topic."""
        return ROUNDS_WITH_OTHER_TOPIC[self.rounds] if self.has_impostor else 0


_WITHOUT_AI = {
    4: MatchRules(3, True, 1, 1),
    5: MatchRules(3, True, 2, 1),
    6: MatchRules(3, True, 2, 1),
    7: MatchRules(3, True, 2, 1),
    8: MatchRules(3, True, 2, 1),
}
_WITH_ONE_AI = {
    4: MatchRules(3, False, 0, 1),
    5: MatchRules(5, True, 1, 2),
    6: MatchRules(5, True, 1, 2),
    7: MatchRules(5, True, 2, 2),
    8: MatchRules(5, True, 2, 2),
}
_WITH_TWO_AIS = {
    7: MatchRules(5, True, 1, 2),
    8: MatchRules(5, True, 1, 2),
}
_RULES = (_WITHOUT_AI, _WITH_ONE_AI, _WITH_TWO_AIS)


def list_allowed_ais(players: int, max_ais: int) -> tuple[int, ...]:
    """List how many AIs a room can have.

    Args:
        players: Players in the room.
        max_ais: Setting MAX_AIS_PER_ROOM.

    Returns:
        The amounts, from the lowest. There are none with too few players.
    """
    return tuple(
        ais
        for ais, by_players in enumerate(_RULES[: max_ais + 1])
        if players in by_players
    )


def get_match_rules(players: int, ais: int) -> MatchRules:
    """Return the numbers of a match.

    Args:
        players: Characters in the match.
        ais: AIs in the match.

    Returns:
        The numbers.

    Raises:
        ValueError: If those players cannot play with that many AIs.
    """
    if ais not in list_allowed_ais(players, MAX_AIS):
        raise ValueError(f"{players} players cannot play with {ais} AIs")
    return _RULES[ais][players]
