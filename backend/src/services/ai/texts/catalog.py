"""Give the texts of the AI by language."""

from typing import Final

from src.io.schemas import names
from src.services.ai.texts import english
from src.services.ai.texts import shape
from src.services.ai.texts import spanish

TEXTS: Final[dict[names.Language, shape.Texts]] = {
    "es": spanish.TEXTS,
    "en": english.TEXTS,
}
