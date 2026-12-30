"""Test the secrets of the rooms and the limit of attempts."""

import uuid

from src.services.lobby import attempts
from src.services.lobby import tokens


def test_the_link_is_always_the_same_and_does_not_show_the_room() -> None:
    room_id = uuid.uuid4()
    invite = tokens.compute_invite(room_id)
    assert invite == tokens.compute_invite(room_id)
    assert invite != tokens.compute_invite(uuid.uuid4())
    assert room_id.hex not in invite
    assert len(invite) == 43


def test_a_code_is_read_as_people_write_it() -> None:
    code = tokens.create_code()
    assert tokens.read_code(f" {code.lower()} ") == code
    assert tokens.read_code(tokens.compute_invite(uuid.uuid4())) is None


def test_each_address_has_its_own_attempts_until_the_window_ends() -> None:
    now = [0.0]
    limiter = attempts.AttemptLimiter(2, 60, lambda: now[0])
    for _ in range(2):
        assert not limiter.is_blocked("a")
        limiter.record("a")
    assert limiter.is_blocked("a")
    assert not limiter.is_blocked("b")
    now[0] = 60
    assert not limiter.is_blocked("a")
