"""Test the numbers of each match."""

import pytest

from src.config import rules


@pytest.mark.parametrize(
    ("players", "ais", "expected"),
    [
        (4, 0, rules.MatchRules(3, True, 1, 1)),
        (8, 0, rules.MatchRules(3, True, 2, 1)),
        (4, 1, rules.MatchRules(3, False, 0, 1)),
        (6, 1, rules.MatchRules(5, True, 1, 2)),
        (7, 1, rules.MatchRules(5, True, 2, 2)),
    ],
)
def test_numbers_follow_the_rules_of_the_game(
    players: int, ais: int, expected: rules.MatchRules
) -> None:
    assert rules.get_match_rules(players, ais) == expected


@pytest.mark.parametrize(
    ("players", "ais"), [(3, 1), (6, 2), (9, 0), (5, 3), (5, -1)]
)
def test_other_rooms_are_rejected(players: int, ais: int) -> None:
    with pytest.raises(ValueError, match="cannot play"):
        rules.get_match_rules(players, ais)


def test_the_solo_mode_is_a_valid_match() -> None:
    assert rules.get_match_rules(rules.SOLO_CHARACTERS, rules.SOLO_AIS)


def test_every_impostor_leaves_two_real_crew_members() -> None:
    for players in range(rules.MIN_PLAYERS, rules.MAX_PLAYERS + 1):
        for ais in rules.list_allowed_ais(players, 1):
            match = rules.get_match_rules(players, ais)
            enemies = ais + match.has_impostor
            assert players - enemies - match.max_eliminations >= 2


def test_the_setting_limits_the_ais_of_a_room() -> None:
    assert rules.list_allowed_ais(8, 1) == (0, 1)
    assert rules.list_allowed_ais(8, 0) == (0,)
    assert rules.list_allowed_ais(3, 1) == ()
