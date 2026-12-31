"""Describe the person that the AI replaces, once and for the whole match."""

from collections.abc import Iterable
import dataclasses
import re
import statistics
from typing import Final

from src.io.schemas import names
from src.io.schemas import sessions
from src.io.schemas import views
from src.services.ai.texts import catalog

_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?")
_SPANISH_LETTERS = re.compile(r"[ñ¿¡áéíóú]", re.IGNORECASE)
# Let the letters that only Spanish has weigh as much as some words.
_LETTER_WEIGHT = 2

# Keep within these limits the characters per second of somebody who writes on
# a phone.
_MIN_SPEED: Final = 2.0
_MAX_SPEED: Final = 7.0
_DEFAULT_SPEED: Final = 3.5
_MS_PER_S = 1000


@dataclasses.dataclass(frozen=True)
class Persona:
    """Hold who the AI has to be.

    Attributes:
        character: Identifier of the character.
        language: Language of the chat of this person, not of their screen. It
            does not change during the match.
        answers: Their interview.
        messages: What they wrote in this match before the replacement.
        speed: Characters that they write per second, more or less.
    """

    character: str
    language: names.Language
    answers: tuple[str, ...] = dataclasses.field(repr=False)
    messages: tuple[str, ...] = dataclasses.field(repr=False)
    speed: float

    @property
    def samples(self) -> tuple[str, ...]:
        """Return what shows how they write: the chat, or else the interview."""
        return self.messages or self.answers


def guess_language(texts: Iterable[str]) -> names.Language | None:
    """Guess the language of some texts by their most common words.

    Args:
        texts: What somebody wrote.

    Returns:
        The language, or nothing when it is not clear.
    """
    joined = " ".join(texts).lower().replace("’", "'")
    words = _WORD.findall(joined)
    spanish = sum(word in catalog.TEXTS["es"].common_words for word in words)
    english = sum(word in catalog.TEXTS["en"].common_words for word in words)
    spanish += _LETTER_WEIGHT * len(_SPANISH_LETTERS.findall(joined))
    if spanish == english:
        return None
    return "es" if spanish > english else "en"


def _measure_speed(view: views.PlayerView) -> float:
    """Measure how fast a person writes, from the chat before the replacement.

    Args:
        view: What their character sees.

    Returns:
        Characters per second, within what is normal.
    """
    speeds = []
    for before, line in zip(view.chat, view.chat[1:], strict=False):
        seconds = (line.said_at_ms - before.said_at_ms) / _MS_PER_S
        if line.character == view.own.character and seconds > 0:
            speeds.append(len(line.text) / seconds)
    if not speeds:
        return _DEFAULT_SPEED
    return min(_MAX_SPEED, max(_MIN_SPEED, statistics.median(speeds)))


def create_persona(
    view: views.PlayerView,
    interview: sessions.Interview | None,
    screen_language: names.Language,
) -> Persona:
    """Describe a person at the moment of the replacement.

    Args:
        view: What their character sees then.
        interview: What they answered, and nobody else's.
        screen_language: Language of their screen, the last resort.

    Returns:
        The persona.
    """
    own = view.own.character
    messages = tuple(line.text for line in view.chat if line.character == own)
    answers = interview.answers if interview else ()
    language = (
        guess_language(messages)
        or guess_language(answers)
        or guess_language(line.text for line in view.chat)
        or screen_language
    )
    return Persona(
        character=own,
        language=language,
        answers=answers,
        messages=messages,
        speed=_measure_speed(view),
    )
