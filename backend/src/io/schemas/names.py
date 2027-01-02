"""List the names that the rules, the messages and the tables share."""

from typing import Literal

type Mode = Literal["group", "solo"]
type Language = Literal["es", "en"]
type EnemyRole = Literal["impostor", "ai"]
type Role = Literal["crew", "impostor", "ai"]
type Phase = Literal["map", "topic", "meeting", "vote", "result", "reveal"]
type RoomStatus = Literal["waiting", "playing", "closed"]
type Room = Literal["laboratory", "kitchen", "engines", "storage"]
type Zone = Literal["laboratory", "kitchen", "engines", "storage", "hallway"]
type Color = Literal[
    "yellow", "pink", "blue", "green", "orange", "purple", "red", "white"
]
# Tell what everybody knows about a character. There is no value for a replaced
# one, because nobody may notice it.
type CharacterStatus = Literal["in_play", "eliminated", "expelled", "gone"]
# Tell a person, and only that person, what they can do.
type Standing = Literal["playing", "replaced", "eliminated", "expelled"]
type ProblemCode = Literal[
    "invalid_request",
    "no_session",
    "room_not_found",
    "room_full",
    "already_seated",
    "name_taken",
    "not_host",
    "not_ready",
    "invalid_options",
    "too_many_attempts",
    "ai_quota",
    "match_started",
    "unavailable",
]
type RejectionCode = Literal[
    "invalid_message",
    "not_allowed",
    "wrong_phase",
    "unreachable",
    "quotes_topic",
    "too_fast",
]
