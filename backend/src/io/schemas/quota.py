"""Define how the calls to the model are counted and set apart."""

import dataclasses


@dataclasses.dataclass(frozen=True)
class CallLimits:
    """Hold the limits that every room shares.

    Attributes:
        model: Model whose calls are counted.
        per_minute: Calls in any 60 seconds.
        per_day: Calls in a day of UTC, which is when the provider starts again.
    """

    model: str
    per_minute: int
    per_day: int


@dataclasses.dataclass(frozen=True)
class Permit:
    """Hold whether a call can be sent now.

    Attributes:
        is_granted: Whether it can. It is already counted then.
        retry_after_s: Seconds until there is room in the minute, or nothing
            when waiting does not help.
    """

    is_granted: bool
    retry_after_s: float | None = None


@dataclasses.dataclass(frozen=True)
class Reservation:
    """Hold what happened when a match asked for its calls.

    Attributes:
        is_granted: Whether the calls were set apart.
        calls_left: Calls that nobody has spent or set apart today.
        busy_ais: AIs of the other matches with calls set apart.
        frees_at_ms: When the next match lets its calls go at the latest, in
            milliseconds since 1970, or nothing when there is none.
    """

    is_granted: bool
    calls_left: int
    busy_ais: int
    frees_at_ms: int | None
