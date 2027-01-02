"""Check what the model answers, as if it came from a browser."""

from collections.abc import Collection
import re
from typing import Final

import pydantic

from src.config import rules
from src.io.schemas import ai
from src.services.ai.texts import catalog

_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)
_LINK = re.compile(
    r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|io|co|gg|me)\b\S*",
    re.IGNORECASE,
)
# Find the marks of a list, a title or bold letters, which nobody types here.
_MARKUP = re.compile(r"^\s*(?:[#>*-]+\s+)|\*\*|__|`", re.MULTILINE)
_SPACES = re.compile(r"\s+")
_MAX_REASON_CHARS: Final = 120
_QUOTES: Final = '"“”«» '


def _shorten(text: str) -> str:
    """Cut a text to the limit of the chat, without splitting a word.

    Args:
        text: Text in one line.

    Returns:
        The text, or its beginning.
    """
    if len(text) <= rules.MAX_CHAT_CHARS:
        return text
    cut = text[: rules.MAX_CHAT_CHARS + 1]
    return (cut.rpartition(" ")[0] or cut)[: rules.MAX_CHAT_CHARS].rstrip()


def clean_text(text: str, own_name: str) -> str:
    """Leave a text as a person would write it in the chat.

    Args:
        text: What the model wrote.
        own_name: Name of the character, which some models put first.

    Returns:
        One line without links or marks. It is empty when the text would give
        the AI away.
    """
    if any(texts.giveaways.search(text) for texts in catalog.TEXTS.values()):
        return ""
    plain = _MARKUP.sub("", _LINK.sub("", text))
    plain = _SPACES.sub(" ", plain).strip(_QUOTES)
    prefix = f"{own_name}:"
    if plain.casefold().startswith(prefix.casefold()):
        plain = plain[len(prefix) :].strip(_QUOTES)
    return _shorten(plain)


def check_votes(
    impostor: str | None, accused_ai: str | None, candidates: dict[str, str]
) -> tuple[str | None, str | None]:
    """Keep only the votes that the rules allow.

    Args:
        impostor: Identifier or name of the supposed impostor.
        accused_ai: Identifier or name of the supposed AI.
        candidates: Name of each character that can be accused, by identifier.

    Returns:
        Identifiers of both. A character cannot be in the two.
    """
    known = {name.casefold(): key for key, name in candidates.items()}
    known.update({key.casefold(): key for key in candidates})
    first = known.get(impostor.strip().casefold()) if impostor else None
    second = known.get(accused_ai.strip().casefold()) if accused_ai else None
    return first, None if first == second else second


def read_plans(
    text: str, rounds: Collection[int], friends: dict[str, str]
) -> dict[int, ai.TopicPlan]:
    """Read what the model wants to answer to the topics.

    Args:
        text: Answer. It can have something around the JSON.
        rounds: Rounds that were asked.
        friends: Name of each character that can be named, by identifier.

    Returns:
        The plan of each round with a valid name, with the identifier instead
        of the name.
    """
    found = _JSON_OBJECT.search(text)
    if not found:
        return {}
    try:
        plans = ai.TopicPlans.model_validate_json(found[0], strict=True)
    except pydantic.ValidationError:
        return {}
    known = {name.casefold(): key for key, name in friends.items()}
    return {
        plan.round: ai.TopicPlan(
            round=plan.round,
            name=known[plan.name.strip().casefold()],
            reason=plan.reason[:_MAX_REASON_CHARS],
        )
        for plan in plans.answers
        if plan.round in rounds and plan.name.strip().casefold() in known
    }


def read_turn(
    text: str, own_name: str, candidates: dict[str, str]
) -> ai.AiTurn | None:
    """Read the answer of the model.

    Args:
        text: Answer. It can have something around the JSON.
        own_name: Name of the character.
        candidates: Name of each character that can be accused, by identifier.

    Returns:
        The turn, with identifiers instead of names, or nothing when the
        answer is not valid or what it says cannot be shown.
    """
    found = _JSON_OBJECT.search(text)
    if not found:
        return None
    try:
        turn = ai.AiTurn.model_validate_json(found[0], strict=True)
    except pydantic.ValidationError:
        return None
    said = clean_text(turn.text, own_name) if turn.speak else ""
    if turn.speak and not said:
        return None
    impostor, accused_ai = check_votes(
        turn.impostor_vote, turn.ai_vote, candidates
    )
    return ai.AiTurn(
        speak=bool(said),
        text=said,
        impostor_vote=impostor,
        ai_vote=accused_ai,
    )
