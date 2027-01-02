"""Define what the AI reads and says in each language."""

import dataclasses
import re
from typing import Literal

from src.io.schemas import names

# Tell what the AI is asked for in a call.
type Task = Literal["reply", "opinion", "encounter", "vote"]


@dataclasses.dataclass(frozen=True)
class Texts:
    """Hold every text of the AI in one language.

    Attributes:
        instructions: Rules of the game and of the answer. They never include
            anything that a player wrote.
        topic_instructions: The same for the only call that prepares the answers
            to the topics.
        tasks: What to do in each kind of call.
        no_impostor: What to add when the group does not look for an impostor,
            because there was none or it is already out.
        impostor_words: Words for an impostor.
        places: Name of each zone.
        saved_answers: What it says when it is asked and there is no answer of
            the model.
        giveaways: Phrases that a friend would never say, but a model would.
        common_words: Words that tell this language from the other one.
    """

    instructions: str
    topic_instructions: str
    tasks: dict[Task, str]
    no_impostor: str
    impostor_words: re.Pattern[str]
    places: dict[names.Zone, str]
    saved_answers: tuple[str, ...]
    giveaways: re.Pattern[str]
    common_words: frozenset[str]
