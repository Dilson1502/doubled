"""Decide when the AI talks, what it says and whom it accuses.

It reads the view of its character, like a person, and only gives back what to
say or to vote: the rules check it like any other action.
"""

from collections.abc import Mapping
import dataclasses
import random
import re
import time
from typing import Final
import uuid

from src.config import rules
from src.io.schemas import ai
from src.io.schemas import llm
from src.io.schemas import views
from src.services import interfaces
from src.services.ai import answers
from src.services.ai import persona as personas
from src.services.ai import prompts
from src.services.ai import style
from src.services.ai.texts import catalog
from src.services.ai.texts import shape
from src.transforms import station_map

_MS_PER_S = 1000

# Order each kind of call among the ones of every room, and set the seconds
# until its answer is useless and until the AI can be called again.
_PRIORITIES: Final[dict[shape.Task, llm.Priority]] = {
    "vote": 1,
    "reply": 2,
    "opinion": 3,
    "encounter": 4,
}
_WINDOWS_S: Final[dict[shape.Task, float]] = {
    "reply": 9.0,
    "opinion": 11.0,
    "encounter": 9.0,
}
_GAPS_S: Final[dict[shape.Task, float]] = {
    "reply": 3.0,
    "opinion": 12.0,
    "encounter": 8.0,
}
_CHAT_TIMEOUT_S: Final = 6.0
_VOTE_TIMEOUT_S: Final = 10.0
# Prepare the topics before the time to answer the first one ends.
_TOPIC_PRIORITY: Final[llm.Priority] = 1
_TOPIC_TIMEOUT_S: Final = 12.0
_TOPIC_MARGIN_S: Final = 4.0
# Leave time to deliver the votes before the phase ends.
_VOTE_MARGIN_S: Final = 2.0
# Say nothing when the phase is about to end.
_MIN_TIME_LEFT_S: Final = 6.0
# End the silence of a meeting after this time.
_SILENCE_S: Final = 15.0

# Keep these calls of each round for the vote and for direct questions.
_CALLS_FOR_VOTE: Final = 1
_CALLS_FOR_REPLIES: Final = 2

_READING_CHARS_PER_S: Final = 25.0
_REACTION_S: Final = (0.8, 2.5)
_SEND_MARGIN_S: Final = 1.0


@dataclasses.dataclass(frozen=True)
class Speech:
    """Hold something to say.

    Attributes:
        text: Plain text, within the limit of the chat.
        send_at_ms: When a person would have finished writing it, in
            milliseconds since 1970. Send it then, not before.
    """

    text: str
    send_at_ms: int


@dataclasses.dataclass(frozen=True)
class Ballot:
    """Hold both votes.

    Attributes:
        impostor: Character accused of being the impostor, or nobody.
        ai: Character accused of being the AI, or nobody.
    """

    impostor: str | None = None
    ai: str | None = None


class AiPlayer:
    """Imitate one replaced person until the match ends or it is expelled.

    Attributes:
        calls_used: Calls that were sent to the model. Save it to continue
            after a restart.
        plans: What to answer to the topic of each round, or nothing until the
            model is asked. Save it too, to ask only once in a match.
    """

    def __init__(
        self,
        gate: interfaces.LlmGate,
        persona: personas.Persona,
        *,
        room_id: uuid.UUID,
        control: int,
        max_calls: int,
        seed: int,
        calls_used: int = 0,
        topics: Mapping[int, str] | None = None,
        plans: dict[int, ai.TopicPlan] | None = None,
    ) -> None:
        """Create the player at the moment of the replacement.

        Args:
            gate: Only way to the model.
            persona: Whom it replaces.
            room_id: Room of the match.
            control: Turn of control of the character.
            max_calls: Calls for the whole match.
            seed: Start of the random numbers.
            calls_used: Calls sent before a restart.
            topics: Topic of the group in each round.
            plans: Answers prepared before a restart.
        """
        self.calls_used = calls_used
        self.plans = plans
        self._topics = dict(topics or {})
        self._gate = gate
        self._persona = persona
        self._room_id = room_id
        self._control = control
        self._max_calls = max_calls
        self._random = random.Random(seed)
        self._sightings: list[prompts.Sighting] = []
        self._read_until_ms = 0
        self._next_call_ms = 0
        self._next_reply_ms = 0
        self._opened_round = 0
        self._is_talking = False
        self._used_answers: set[str] = set()
        self._saved_answer_round = 0
        self._provisional = Ballot()
        self._provisional_round = 0

    def remember(self, view: views.PlayerView) -> None:
        """Remember where the character is and with whom.

        Call it when the character changes of zone or meets somebody, so that
        the AI can tell where it has been.

        Args:
            view: What the character sees now.
        """
        if view.phase != "map":
            return
        own = self._persona.character
        zones = station_map.STATION.zones
        places = {
            position.character: zones[position.tile.y][position.tile.x]
            for position in view.positions
        }
        zone = places.pop(own, None)
        if zone is None:
            return
        companions = frozenset(c for c, z in places.items() if z == zone)
        seen = prompts.Sighting(view.round, zone, companions)
        if not self._sightings or self._sightings[-1] != seen:
            self._sightings.append(seen)

    async def talk(self, view: views.PlayerView) -> Speech | None:
        """Say something, if this is a good moment.

        Call it on every new line of the chat, and every few seconds in a
        meeting. Most of the times it does nothing and spends no calls.

        Args:
            view: What the character sees now.

        Returns:
            What to say and when, or nothing.
        """
        self.remember(view)
        if self._is_talking:
            return None
        task = self._choose_task(view)
        if task is None:
            return None
        if view.now_ms < self._next_reply_ms:
            # Leave the line unread, to answer it in a moment.
            return None
        can_call = self._can_call(view, task)
        if not can_call and task != "reply":
            return None
        heard_ms = view.chat[-1].said_at_ms if view.chat else view.now_ms
        self._read_until_ms = heard_ms
        self._next_call_ms = view.now_ms + int(_GAPS_S[task] * _MS_PER_S)
        self._next_reply_ms = view.now_ms + int(_GAPS_S["reply"] * _MS_PER_S)
        self._opened_round = view.round
        started = time.monotonic()
        text = None
        if can_call:
            self._is_talking = True
            try:
                text = await self._ask_for_text(view, task)
            finally:
                self._is_talking = False
        if text is None and task == "reply":
            text = self._choose_saved_answer(view.round)
        if not text:
            return None
        now_ms = view.now_ms + int((time.monotonic() - started) * _MS_PER_S)
        return self._compute_speech(view, text, heard_ms, now_ms)

    async def answer_topic(self, view: views.PlayerView) -> str:
        """Choose whom to name for the topic of the round.

        The first time, one call prepares the answers of every round that is
        left, so that the topics cost a single call in the whole match.

        Args:
            view: What the character sees now.

        Returns:
            Identifier of a character. It is a random one when the model did
            not give a valid name.
        """
        if self.plans is None:
            self.plans = await self._prepare_topics(view)
        friends = prompts.list_friends(view)
        plan = self.plans.get(view.round)
        if plan and plan.name in friends:
            return plan.name
        # Choose somebody in play, as most people do.
        candidates = prompts.list_candidates(view) or friends
        return self._random.choice(sorted(candidates))

    async def _prepare_topics(
        self, view: views.PlayerView
    ) -> dict[int, ai.TopicPlan]:
        """Ask the model for the answers to all the topics that are left.

        Args:
            view: What the character sees now.

        Returns:
            The valid answers, by round.
        """
        asked = {
            number: topic
            for number, topic in self._topics.items()
            if number >= view.round
        }
        if not asked or self.calls_used >= self._max_calls:
            return {}
        result = await self._gate.ask(
            llm.LlmCall(
                room_id=self._room_id,
                character=self._persona.character,
                control=self._control,
                priority=_TOPIC_PRIORITY,
                expires_at_ms=view.phase_ends_at_ms
                - int(_TOPIC_MARGIN_S * _MS_PER_S),
                request=prompts.build_topic_request(
                    view, self._persona, asked, _TOPIC_TIMEOUT_S
                ),
            )
        )
        if result.outcome != "discarded":
            self.calls_used += 1
        if result.reply is None:
            return {}
        return answers.read_plans(
            result.reply.text, asked.keys(), prompts.list_friends(view)
        )

    async def vote(self, view: views.PlayerView) -> Ballot:
        """Decide both votes. Call it once, when the vote starts.

        Args:
            view: What the character sees now.

        Returns:
            The votes. Without an answer of the model, they are the ones of
            its last opinion in the meeting of this round.
        """
        candidates = prompts.list_candidates(view)
        if not view.own.can_vote or not view.votes or not candidates:
            return Ballot()
        turn = None
        if self.calls_used < self._max_calls:
            expires_at_ms = view.phase_ends_at_ms - int(
                _VOTE_MARGIN_S * _MS_PER_S
            )
            turn = await self._ask(view, "vote", expires_at_ms, _VOTE_TIMEOUT_S)
        ballot = Ballot()
        if turn:
            ballot = Ballot(turn.impostor_vote, turn.ai_vote)
        elif self._provisional_round == view.round:
            ballot = self._provisional
        impostor, accused_ai = answers.check_votes(
            ballot.impostor if "impostor" in view.votes else None,
            ballot.ai if "ai" in view.votes else None,
            candidates,
        )
        return Ballot(impostor, accused_ai)

    def _choose_task(self, view: views.PlayerView) -> shape.Task | None:
        """Decide whether this is a moment to talk.

        Args:
            view: What the character sees now.

        Returns:
            What to do, or nothing.
        """
        left_s = (view.phase_ends_at_ms - view.now_ms) / _MS_PER_S
        if view.phase not in {"map", "meeting"} or left_s < _MIN_TIME_LEFT_S:
            return None
        own = self._persona.character
        news = [
            line
            for line in view.chat
            if line.said_at_ms > self._read_until_ms and line.character != own
        ]
        if not news:
            # Open a meeting where nobody says anything.
            is_silent = (
                view.phase == "meeting"
                and self._opened_round != view.round
                and rules.MEETING_S - left_s > _SILENCE_S
            )
            return "opinion" if is_silent else None
        if self._is_asked(view, news):
            return "reply"
        if view.now_ms < self._next_call_ms:
            return None
        return "opinion" if view.phase == "meeting" else "encounter"

    def _is_asked(
        self, view: views.PlayerView, news: list[views.ChatLine]
    ) -> bool:
        """Tell whether somebody waits for an answer of this character.

        Args:
            view: What the character sees now.
            news: Lines of the others that it has not answered.

        Returns:
            Whether they said its name, or asked when nobody else was there.
        """
        own = self._persona.character
        name = next(c.name for c in view.characters if c.id == own)
        pattern = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
        if any(pattern.search(line.text) for line in news):
            return True
        # Count whom it sees besides itself.
        is_alone_with = len({p.character for p in view.positions} - {own}) == 1
        return view.phase == "map" and is_alone_with and "?" in news[-1].text

    def _can_call(self, view: views.PlayerView, task: shape.Task) -> bool:
        """Tell whether the calls of this round reach for one more.

        What a round does not spend is left for the next ones.

        Args:
            view: What the character sees now.
            task: What the call is for.

        Returns:
            Whether they do.
        """
        allowance = self._max_calls * view.round // view.rounds
        kept = _CALLS_FOR_VOTE if view.own.can_vote else 0
        if task != "reply":
            kept += _CALLS_FOR_REPLIES
        return self.calls_used + kept < allowance

    async def _ask_for_text(
        self, view: views.PlayerView, task: shape.Task
    ) -> str | None:
        """Ask the model what to say, and keep its provisional votes.

        Args:
            view: What the character sees now.
            task: What the call is for.

        Returns:
            What to say, an empty text to stay silent, or nothing when there
            is no usable answer.
        """
        expires_at_ms = min(
            view.now_ms + int(_WINDOWS_S[task] * _MS_PER_S),
            view.phase_ends_at_ms,
        )
        turn = await self._ask(view, task, expires_at_ms, _CHAT_TIMEOUT_S)
        if turn is None:
            return None
        if turn.impostor_vote or turn.ai_vote:
            self._provisional = Ballot(turn.impostor_vote, turn.ai_vote)
            self._provisional_round = view.round
        texts = catalog.TEXTS[self._persona.language]
        if "impostor" not in view.votes and texts.impostor_words.search(
            turn.text
        ):
            return None
        text = style.imitate_signs(turn.text, self._persona.samples)
        own = self._persona.character
        said = {
            line.text.casefold() for line in view.chat if line.character == own
        }
        return None if text.casefold() in said else text

    async def _ask(
        self,
        view: views.PlayerView,
        task: shape.Task,
        expires_at_ms: int,
        timeout_s: float,
    ) -> ai.AiTurn | None:
        """Call the model through the gate and check its answer.

        Args:
            view: What the character sees now.
            task: What the call is for.
            expires_at_ms: When the answer is useless.
            timeout_s: Seconds to wait for the model.

        Returns:
            The turn, or nothing when there is no usable answer.
        """
        result = await self._gate.ask(
            llm.LlmCall(
                room_id=self._room_id,
                character=self._persona.character,
                control=self._control,
                priority=_PRIORITIES[task],
                expires_at_ms=expires_at_ms,
                request=prompts.build_request(
                    view,
                    self._persona,
                    tuple(self._sightings),
                    task,
                    timeout_s,
                    (self.plans or {}).get(view.round),
                ),
            )
        )
        if result.outcome != "discarded":
            self.calls_used += 1
        if result.reply is None:
            return None
        own = self._persona.character
        name = next(c.name for c in view.characters if c.id == own)
        return answers.read_turn(
            result.reply.text, name, prompts.list_candidates(view)
        )

    def _choose_saved_answer(self, match_round: int) -> str | None:
        """Choose a sentence for when the model does not answer.

        Several in a row would give the AI away, more than its silence.

        Args:
            match_round: Current round.

        Returns:
            One that was not used in this match, as this person would write it,
            or nothing when none is left or this round already had one.
        """
        if self._saved_answer_round == match_round:
            return None
        texts = catalog.TEXTS[self._persona.language].saved_answers
        left = [text for text in texts if text not in self._used_answers]
        if not left:
            return None
        chosen = self._random.choice(left)
        self._used_answers.add(chosen)
        self._saved_answer_round = match_round
        return style.imitate_style(chosen, self._persona.samples)

    def _compute_speech(
        self, view: views.PlayerView, text: str, heard_ms: int, now_ms: int
    ) -> Speech:
        """Compute when this person would have sent a message.

        Args:
            view: What the character saw when it started to write.
            text: The message.
            heard_ms: Time of the line that it answers.
            now_ms: Current time.

        Returns:
            The message with its time, always before the phase ends.
        """
        read = len(view.chat[-1].text) if view.chat else 0
        seconds = (
            self._random.uniform(*_REACTION_S)
            + read / _READING_CHARS_PER_S
            + len(text) / self._persona.speed
        )
        latest = view.phase_ends_at_ms - int(_SEND_MARGIN_S * _MS_PER_S)
        send_at_ms = min(heard_ms + int(seconds * _MS_PER_S), latest)
        return Speech(text, max(now_ms, send_at_ms))
