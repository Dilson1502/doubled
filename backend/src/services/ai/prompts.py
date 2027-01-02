"""Write what the model reads, from the view of one character.

The instructions are constants. Everything that a player wrote, even a name,
goes in another message, as JSON.
"""

from collections.abc import Mapping
import dataclasses
import json
from typing import Any
from typing import Final

from src.config import topics
from src.io.schemas import ai
from src.io.schemas import llm
from src.io.schemas import names
from src.io.schemas import views
from src.services.ai import persona as personas
from src.services.ai.texts import catalog
from src.services.ai.texts import shape

# Allow one short message and two names.
_MAX_TOKENS: Final = 160
# Allow a name and a reason for each round.
_MAX_TOPIC_TOKENS: Final = 500
_TEMPERATURE: Final = 1.0
# Cut what is sent in each call.
_MAX_CHAT_LINES: Final = 60
_MAX_OWN_MESSAGES: Final = 20

_SCHEMA: Final[dict[str, Any]] = {
    "type": "object",
    "properties": {
        "speak": {"type": "boolean"},
        "text": {"type": "string"},
        "impostor_vote": {"type": ["string", "null"]},
        "ai_vote": {"type": ["string", "null"]},
    },
    "required": ["speak", "text", "impostor_vote", "ai_vote"],
    "additionalProperties": False,
}
_TOPIC_SCHEMA: Final[dict[str, Any]] = {
    "type": "object",
    "properties": {
        "answers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "round": {"type": "integer"},
                    "name": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["round", "name", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["answers"],
    "additionalProperties": False,
}


@dataclasses.dataclass(frozen=True)
class Sighting:
    """Hold where the character was and with whom.

    Attributes:
        round: Round.
        zone: Place.
        companions: Identifiers of who was there too.
    """

    round: int
    zone: names.Zone
    companions: frozenset[str]


def list_candidates(view: views.PlayerView) -> dict[str, str]:
    """List whom a character can accuse.

    Args:
        view: What the character sees.

    Returns:
        Name of each character in play, by its identifier.
    """
    return {
        character.id: character.name
        for character in view.characters
        if character.status == "in_play" and character.id != view.own.character
    }


def list_friends(view: views.PlayerView) -> dict[str, str]:
    """List whom a character can name for a topic.

    Args:
        view: What the character sees.

    Returns:
        Name of each other character, by its identifier. Whoever is out of the
        match is there too.
    """
    return {
        character.id: character.name
        for character in view.characters
        if character.id != view.own.character
    }


def _write_topic(topic: str, language: names.Language) -> str:
    """Write a topic in a language.

    Args:
        topic: Its identifier.
        language: The language.

    Returns:
        The question.
    """
    found = topics.BY_ID[topic]
    return found.es if language == "es" else found.en


def _describe_topic(
    view: views.PlayerView,
    persona: personas.Persona,
    plan: ai.TopicPlan | None,
) -> dict[str, Any] | None:
    """Tell the topic of the round and what the character answered.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.
        plan: Why it answered that, if the model said it.

    Returns:
        The data, or nothing before the topic is asked.
    """
    if view.own.topic is None:
        return None
    named = view.own.topic_answer
    return {
        "question": _write_topic(view.own.topic, persona.language),
        "you_named": list_friends(view).get(named) if named else None,
        "because": plan.reason if plan and plan.name == named else None,
    }


def _describe_chat(
    view: views.PlayerView, persona: personas.Persona
) -> list[dict[str, Any]]:
    """Tell the last things that the character heard and read.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.

    Returns:
        The lines, with names instead of identifiers.
    """
    places = catalog.TEXTS[persona.language].places
    by_id = {character.id: character.name for character in view.characters}
    return [
        {
            "from": by_id.get(line.character),
            "place": places[line.room] if line.room else None,
            "text": line.text,
        }
        for line in view.chat[-_MAX_CHAT_LINES:]
    ]


def _describe_match(
    view: views.PlayerView,
    persona: personas.Persona,
    sightings: tuple[Sighting, ...],
    plan: ai.TopicPlan | None,
) -> dict[str, Any]:
    """Gather what the character knows, with names instead of identifiers.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.
        sightings: Where the character has been.
        plan: Why it answered the topic of the round like that, if known.

    Returns:
        The data, ready for JSON.
    """
    places = catalog.TEXTS[persona.language].places
    by_id = {character.id: character.name for character in view.characters}
    return {
        "you": by_id[persona.character],
        "interview": persona.answers,
        "own_messages": persona.messages[-_MAX_OWN_MESSAGES:],
        "round": view.round,
        "rounds": view.rounds,
        "repairs": f"{view.repairs}/{view.repairs_goal}",
        "clue": places[view.clue] if view.clue else None,
        "out": [c.name for c in view.characters if c.status != "in_play"],
        "candidates": list(list_candidates(view).values()),
        "places": [
            {
                "round": sighting.round,
                "place": places[sighting.zone],
                "with": sorted(by_id[c] for c in sighting.companions),
            }
            for sighting in sightings
        ],
        "topic": _describe_topic(view, persona, plan),
        "named": [
            {
                "from": by_id[answer.character],
                "named": by_id[answer.named] if answer.named else None,
            }
            for answer in view.answers
        ],
        "chat": _describe_chat(view, persona),
    }


def build_request(
    view: views.PlayerView,
    persona: personas.Persona,
    sightings: tuple[Sighting, ...],
    task: shape.Task,
    timeout_s: float,
    plan: ai.TopicPlan | None = None,
) -> llm.ChatRequest:
    """Write a call to the model.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.
        sightings: Where the character has been.
        task: What to ask for.
        timeout_s: Seconds to wait for the answer.
        plan: Why it answered the topic of the round like that, if known.

    Returns:
        The request.
    """
    texts = catalog.TEXTS[persona.language]
    data = _describe_match(view, persona, sightings, plan)
    orders = [texts.instructions, texts.tasks[task]]
    if "impostor" not in view.votes:
        orders.append(texts.no_impostor)
    return llm.ChatRequest(
        messages=(
            llm.ChatMessage("system", "\n\n".join(orders)),
            llm.ChatMessage("user", json.dumps(data, ensure_ascii=False)),
        ),
        max_tokens=_MAX_TOKENS,
        temperature=_TEMPERATURE,
        timeout_s=timeout_s,
        json_schema=_SCHEMA,
    )


def build_topic_request(
    view: views.PlayerView,
    persona: personas.Persona,
    asked: Mapping[int, str],
    timeout_s: float,
) -> llm.ChatRequest:
    """Write the call that prepares the answers to the topics.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.
        asked: Topic of each round that is left.
        timeout_s: Seconds to wait for the answer.

    Returns:
        The request.
    """
    friends = list_friends(view)
    by_id = {character.id: character.name for character in view.characters}
    data = {
        "you": by_id[persona.character],
        "interview": persona.answers,
        "own_messages": persona.messages[-_MAX_OWN_MESSAGES:],
        "chat": _describe_chat(view, persona),
        "friends": list(friends.values()),
        "topics": [
            {"round": number, "question": _write_topic(topic, persona.language)}
            for number, topic in sorted(asked.items())
        ],
    }
    texts = catalog.TEXTS[persona.language]
    return llm.ChatRequest(
        messages=(
            llm.ChatMessage("system", texts.topic_instructions),
            llm.ChatMessage("user", json.dumps(data, ensure_ascii=False)),
        ),
        max_tokens=_MAX_TOPIC_TOKENS,
        temperature=_TEMPERATURE,
        timeout_s=timeout_s,
        json_schema=_TOPIC_SCHEMA,
    )
