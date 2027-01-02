"""Play with a character that an AI took: talk, vote, walk and repair.

It sees what the character sees, and everything it does goes through the queue
and the rules of the room, like the actions of a browser.
"""

import asyncio
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Coroutine
import logging
import random
import time
from typing import Any
from typing import Final

from src.io.schemas import actions
from src.io.schemas import ai
from src.io.schemas import names
from src.io.schemas import views
from src.services.ai import player as players
from src.services.rooms import walker as walkers

_MS: Final = 1000
_ACTION_ID: Final = "ai"
# Look again after this time, even if nothing happens around.
_LOOK_S: Final = 3.0
_WAIT_FOR_MAP_S: Final = 0.5
_PAUSE_AFTER_ERROR_S: Final = 5.0
# Answer a topic after this time, as somebody who thinks about it.
_TOPIC_THINKING_S: Final = (4.0, 13.0)
# Look at who asks for help after this time.
_INVITATION_S: Final = (1.2, 4.0)

_logger = logging.getLogger(__name__)

type Look = Callable[[], views.PlayerView | None]
type Act = Callable[
    [actions.ClientAction], Awaitable[names.RejectionCode | None]
]


def _read_clock() -> int:
    """Read the clock.

    Returns:
        Milliseconds since 1970.
    """
    return time.time_ns() // 1_000_000


class Replacement:
    """Run an AI from the moment when it takes a character until it leaves."""

    def __init__(
        self,
        player: players.AiPlayer,
        walker: walkers.Walker,
        look: Look,
        act: Act,
        chance: random.Random,
    ) -> None:
        """Prepare the AI, without starting it.

        Args:
            player: Who talks and votes.
            walker: Who walks and repairs.
            look: Returns what the character sees now, or nothing when the AI
                does not control it anymore.
            act: Asks the room for an action.
            chance: Origin of the times.
        """
        self._player = player
        self._walker = walker
        self._look = look
        self._act = act
        self._chance = chance
        self._news = asyncio.Event()
        self._invitation = asyncio.Event()
        self._was_invited = False
        self._answered_round = 0
        self._is_busy_talking = False
        self._voted_round = 0
        self._tasks: list[asyncio.Task[None]] = []

    @property
    def calls_used(self) -> int:
        """Return the calls to the model that this AI has spent."""
        return self._player.calls_used

    @property
    def plans(self) -> dict[int, ai.TopicPlan] | None:
        """Return the answers to the topics, if they were prepared."""
        return self._player.plans

    def start(self) -> None:
        """Start to play."""
        self._tasks = [
            asyncio.create_task(self._keep_going(self._talk_or_vote)),
            asyncio.create_task(self._keep_going(self._walk)),
        ]

    def stop(self) -> None:
        """Stop at once, even in the middle of a sentence."""
        for task in self._tasks:
            task.cancel()

    def notice(self) -> None:
        """Look at what has just happened around the character."""
        view = self._look()
        if view is not None:
            self._player.remember(view)
            self._news.set()
            # Attend each invitation once, when it arrives.
            is_invited = walkers.is_invited(view)
            if is_invited and not self._was_invited:
                self._invitation.set()
            self._was_invited = is_invited

    async def _keep_going(
        self, play: Callable[[], Coroutine[Any, Any, None]]
    ) -> None:
        """Repeat a part of the play while the AI has the character.

        Args:
            play: The part.
        """
        while self._look() is not None:
            try:
                await play()
            except Exception as error:  # Let the match go on with a quiet AI.
                _logger.error("The AI failed: %s", type(error).__name__)
                await asyncio.sleep(_PAUSE_AFTER_ERROR_S)

    async def _talk_or_vote(self) -> None:
        """Talk or vote if it is a good moment, and wait for news."""
        self._news.clear()
        view = self._look()
        if view is None:
            return
        if view.phase == "vote":
            await self._vote(view)
        elif view.phase == "topic":
            await self._answer_topic(view)
        else:
            await self._talk(view)
        try:
            async with asyncio.timeout(_LOOK_S):
                await self._news.wait()
        except TimeoutError:
            return

    async def _talk(self, view: views.PlayerView) -> None:
        """Say something, when a person would have finished writing it.

        Args:
            view: What the character sees.
        """
        self._is_busy_talking = True
        try:
            speech = await self._player.talk(view)
            if speech is None:
                return
            await asyncio.sleep(max(0, speech.send_at_ms - _read_clock()) / _MS)
            now = self._look()
            # Forget what belonged to another moment.
            if now and (now.phase, now.round) == (view.phase, view.round):
                await self._act(actions.Talk(id=_ACTION_ID, text=speech.text))
        finally:
            self._is_busy_talking = False

    async def _vote(self, view: views.PlayerView) -> None:
        """Vote once in each round.

        Args:
            view: What the character sees.
        """
        if self._voted_round == view.round or not view.own.can_vote:
            return
        self._voted_round = view.round
        ballot = await self._player.vote(view)
        await self._act(
            actions.Vote(id=_ACTION_ID, impostor=ballot.impostor, ai=ballot.ai)
        )

    async def _answer_topic(self, view: views.PlayerView) -> None:
        """Answer the topic once in each round.

        Args:
            view: What the character sees.
        """
        if self._answered_round == view.round:
            return
        self._answered_round = view.round
        thinking_s = self._chance.uniform(*_TOPIC_THINKING_S)
        async with asyncio.TaskGroup() as group:
            choice = group.create_task(self._player.answer_topic(view))
            group.create_task(asyncio.sleep(thinking_s))
        await self._act(
            actions.AnswerTopic(id=_ACTION_ID, named=choice.result())
        )

    async def _walk(self) -> None:
        """Stand still for a while, and then walk, repair or help."""
        view = self._look()
        if view is None or view.phase != "map":
            await asyncio.sleep(_WAIT_FOR_MAP_S)
            return
        try:
            async with asyncio.timeout(self._walker.choose_rest_s()):
                await self._invitation.wait()
        except TimeoutError:
            pass
        else:
            self._invitation.clear()
            await asyncio.sleep(self._chance.uniform(*_INVITATION_S))
            view = self._look()
            if view and self._walker.is_willing_to_help(view):
                await self._act(actions.Repair(id=_ACTION_ID))
            return
        view = self._look()
        # Finish the sentence before leaving.
        if view is None or view.phase != "map" or self._is_busy_talking:
            return
        step = self._walker.choose_step(view)
        if step.action is not None:
            await self._act(step.action)
            await asyncio.sleep(step.busy_s)
