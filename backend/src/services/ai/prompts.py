"""Write what the model reads, from the view of one character.

The instructions are constants. Everything that a player wrote, even a name,
goes in another message, as JSON.
"""

import dataclasses
import json
from typing import Any
from typing import Final

from src.io.schemas import llm
from src.io.schemas import names
from src.io.schemas import views
from src.services.ai import persona as personas
from src.services.ai.texts import catalog
from src.services.ai.texts import shape

# Allow one short message and two names.
_MAX_TOKENS: Final = 160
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


def _describe_match(
    view: views.PlayerView,
    persona: personas.Persona,
    sightings: tuple[Sighting, ...],
) -> dict[str, Any]:
    """Gather what the character knows, with names instead of identifiers.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.
        sightings: Where the character has been.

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
        "chat": [
            {
                "from": by_id.get(line.character),
                "place": places[line.room] if line.room else None,
                "text": line.text,
            }
            for line in view.chat[-_MAX_CHAT_LINES:]
        ],
    }


def build_request(
    view: views.PlayerView,
    persona: personas.Persona,
    sightings: tuple[Sighting, ...],
    task: shape.Task,
    timeout_s: float,
) -> llm.ChatRequest:
    """Write a call to the model.

    Args:
        view: What the character sees.
        persona: Whom the AI replaces.
        sightings: Where the character has been.
        task: What to ask for.
        timeout_s: Seconds to wait for the answer.

    Returns:
        The request.
    """
    texts = catalog.TEXTS[persona.language]
    data = _describe_match(view, persona, sightings)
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
