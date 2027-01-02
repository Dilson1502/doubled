"""Define what the AI decides. The server checks it like any other action."""

from src.io.schemas import wire


class TopicPlan(wire.WireModel):
    """Hold what the model wants to answer to the topic of a round.

    Attributes:
        round: The round.
        name: Whom it names.
        reason: Why, for when somebody asks.
    """

    round: int
    name: str
    reason: str


class TopicPlans(wire.WireModel):
    """Hold what the model wants to answer to all the topics that are left.

    Attributes:
        answers: One for each round.
    """

    answers: tuple[TopicPlan, ...]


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
