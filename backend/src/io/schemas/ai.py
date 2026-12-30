"""Define what the AI decides. The server checks it like any other action."""

from src.io.schemas import wire


class AiTurn(wire.WireModel):
    """Hold the answer of the model, once it has been validated.

    Attributes:
        speak: Whether it says something. Staying silent is valid too.
        text: What it says, in the language of the chat, or an empty text.
        impostor_vote: Character that it would accuse of being the impostor. It
            is provisional until the vote ends.
        ai_vote: Character that it would accuse of being the AI, provisional
            too.
    """

    speak: bool
    text: str
    impostor_vote: str | None
    ai_vote: str | None
