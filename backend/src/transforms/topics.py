"""Choose the topics of a match, and find who quotes one."""

from collections.abc import Collection
import math
import random
import re
from typing import Final
import unicodedata

from src.config import rules
from src.config import topics
from src.transforms import match_state

# Return a message with this share of the words that matter in a topic.
_QUOTED_SHARE: Final = 0.75
_MIN_QUOTED_WORDS: Final = 2
_MIN_WORD_CHARS: Final = 4
_COMMON_WORDS: Final = frozenset({"quien", "would", "could", "their", "they"})


def choose_topics(
    limits: rules.MatchRules, seed: str, used: Collection[str]
) -> tuple[match_state.RoundTopics, ...]:
    """Choose the topics of every round.

    Args:
        limits: Numbers of the match.
        seed: Origin of the random choices.
        used: Topics that these players already had. They only come again when
            there are not enough new ones.

    Returns:
        The topics, in the order of the rounds. Either topic of a pair can be
        the one of the group, so knowing the list does not help.
    """
    chance = random.Random(f"{seed}:topics")
    options = [
        pair for pair in topics.PAIRS if not any(t.id in used for t in pair)
    ]
    if len(options) < limits.rounds:
        options = list(topics.PAIRS)
    different = chance.sample(range(limits.rounds), limits.other_topics)
    chosen = []
    for position, pair in enumerate(chance.sample(options, limits.rounds)):
        group, other = chance.sample(pair, 2)
        impostor = other if position in different else group
        chosen.append(match_state.RoundTopics(group.id, impostor.id))
    return tuple(chosen)


def remember_topics(
    used: Collection[str], played: Collection[match_state.RoundTopics]
) -> frozenset[str]:
    """Add the topics of a match to the ones that these players had.

    Args:
        used: Topics of their matches before it.
        played: Topics of the match.

    Returns:
        The topics to avoid in the next match.
    """
    found = frozenset(topic.group for topic in played)
    # Start again when the list ran out, which is the only way to repeat.
    return found if found & set(used) else found | set(used)


def get_topic(match: match_state.Match, character_id: str) -> str | None:
    """Return the topic of a character in this round.

    Args:
        match: State of the match.
        character_id: The character.

    Returns:
        The topic, or nothing before it is asked.
    """
    if match.phase == "map" or not match.topics:
        return None
    topic = match.topics[match.round - 1]
    character = match_state.get_character(match, character_id)
    return topic.impostor if character.is_impostor else topic.group


def _list_words(text: str) -> frozenset[str]:
    """List the words of a text that matter, without accents or capitals.

    Args:
        text: The text.

    Returns:
        The words.
    """
    plain = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return frozenset(
        word
        for word in re.findall(r"\w+", plain)
        if len(word) >= _MIN_WORD_CHARS and word not in _COMMON_WORDS
    )


def is_quoting(match: match_state.Match, character_id: str, text: str) -> bool:
    """Tell whether a message copies a topic that its author has had.

    Only look at the topics of the author: the answer would otherwise tell the
    impostor that a guess about the topic of the group is right.

    Args:
        match: State of the match.
        character_id: Who writes.
        text: The message.

    Returns:
        Whether it has almost all the words of one of them, in any language.
    """
    said = _list_words(text)
    is_impostor = match_state.get_character(match, character_id).is_impostor
    asked = match.round - (match.phase == "map")
    for topic in match.topics[:asked]:
        own = topics.BY_ID[topic.impostor if is_impostor else topic.group]
        for version in (own.es, own.en):
            words = _list_words(version)
            needed = max(
                math.ceil(len(words) * _QUOTED_SHARE), _MIN_QUOTED_WORDS
            )
            if len(words & said) >= min(needed, len(words)):
                return True
    return False
