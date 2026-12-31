"""Write a sentence with the habits of a person: accents, signs and capitals."""

from collections.abc import Sequence
from typing import Final

_ACCENTS: Final = str.maketrans("áéíóúüÁÉÍÓÚÜ", "aeiouuAEIOUU")
_OPENING_SIGNS: Final = "¿¡"


def _is_habit(count: int, samples: Sequence[str]) -> bool:
    """Tell whether somebody does something more often than not.

    Args:
        count: Messages where they did it.
        samples: Every message.

    Returns:
        Whether it is most of them.
    """
    return 2 * count > len(samples)


def imitate_signs(text: str, samples: Sequence[str]) -> str:
    """Remove the accents and the opening signs that a person never writes.

    Args:
        text: What the AI is going to say.
        samples: What the person wrote. Without any, nothing changes.

    Returns:
        The text.
    """
    written = "".join(samples)
    if not written:
        return text
    if written.translate(_ACCENTS) == written:
        text = text.translate(_ACCENTS)
    for sign in _OPENING_SIGNS:
        if sign not in written:
            text = text.replace(sign, "")
    return text


def imitate_style(text: str, samples: Sequence[str]) -> str:
    """Write a saved sentence, which the model did not write for this person.

    Args:
        text: Sentence in lower case and without a final period.
        samples: What the person wrote. Without any, nothing changes.

    Returns:
        The sentence.
    """
    text = imitate_signs(text, samples)
    if not samples:
        return text
    if not any("," in sample for sample in samples):
        text = text.replace(",", "")
    if _is_habit(sum(s[:1].isupper() for s in samples), samples):
        text = text[:1].upper() + text[1:]
    if _is_habit(sum(s.endswith(".") for s in samples), samples):
        text += "."
    return text
