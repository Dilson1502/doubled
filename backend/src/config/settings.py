"""Read the backend settings from the environment."""

import dataclasses
import os

from src.config import rules

_DATABASE_URL = "DATABASE_URL"
_MAX_AIS_PER_ROOM = "MAX_AIS_PER_ROOM"
_ROOM_QUIET_MINUTES = "ROOM_QUIET_MINUTES"
_LLM_PROVIDER = "LLM_PROVIDER"
_LLM_BASE_URL = "LLM_BASE_URL"
_LLM_MODEL = "LLM_MODEL"
_LLM_API_KEY = "LLM_API_KEY"
_LLM_MAX_PER_MINUTE = "LLM_MAX_PER_MINUTE"
_LLM_MAX_PER_DAY = "LLM_MAX_PER_DAY"
_LLM_MAX_PER_AI = "LLM_MAX_PER_AI"
_LLM_ALLOWS_TRAINING = "LLM_ALLOWS_TRAINING"


@dataclasses.dataclass(frozen=True)
class LlmSettings:
    """Hold what is needed to talk to a language model.

    Attributes:
        provider: Name of the adapter to use, such as "openrouter".
        base_url: Address of its API.
        model: Identifier of the model, as the provider writes it.
        max_per_minute: Calls per minute, among every room.
        max_per_day: Calls per day, among every room.
        max_per_ai: Calls of each AI in a match.
        api_key: Secret key of the provider.
        allows_training: Whether the provider may train with what the players
            write. The players must know it before they accept.
    """

    provider: str
    base_url: str
    model: str
    max_per_minute: int
    max_per_day: int
    max_per_ai: int
    api_key: str = dataclasses.field(repr=False)
    allows_training: bool = False


@dataclasses.dataclass(frozen=True)
class Settings:
    """Hold the backend settings.

    Attributes:
        database_url: Address of Postgres, with the credentials.
        max_ais_per_room: AIs that a host can choose. The lobby tells the page.
        room_quiet_minutes: Close a room when nobody does anything for this
            long.
        llm: Provider and model that play as the AI.
    """

    database_url: str = dataclasses.field(repr=False)
    max_ais_per_room: int
    room_quiet_minutes: int
    llm: LlmSettings


def _read_quiet_minutes() -> int:
    """Read when a quiet room closes.

    Returns:
        The minutes.

    Raises:
        KeyError: If the variable is not set.
        ValueError: If there is no time to warn the players before.
    """
    minutes = int(os.environ[_ROOM_QUIET_MINUTES])
    if minutes * 60 <= rules.CLOSING_NOTICE_S:
        raise ValueError(f"{_ROOM_QUIET_MINUTES} is too short")
    return minutes


def read_from_environment() -> Settings:
    """Read every variable.

    There are no defaults on purpose, except for the training: without an
    explicit "true", nobody may train with what the players write.

    Returns:
        The settings.

    Raises:
        KeyError: If a variable is not set.
        ValueError: If a limit is not a whole number, or is too short.
    """
    return Settings(
        database_url=os.environ[_DATABASE_URL],
        max_ais_per_room=int(os.environ[_MAX_AIS_PER_ROOM]),
        room_quiet_minutes=_read_quiet_minutes(),
        llm=LlmSettings(
            provider=os.environ[_LLM_PROVIDER],
            base_url=os.environ[_LLM_BASE_URL],
            model=os.environ[_LLM_MODEL],
            max_per_minute=int(os.environ[_LLM_MAX_PER_MINUTE]),
            max_per_day=int(os.environ[_LLM_MAX_PER_DAY]),
            max_per_ai=int(os.environ[_LLM_MAX_PER_AI]),
            api_key=os.environ[_LLM_API_KEY],
            allows_training=os.environ.get(_LLM_ALLOWS_TRAINING) == "true",
        ),
    )
