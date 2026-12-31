"""Talk to Workers AI, of Cloudflare, which does not train with the texts."""

from collections.abc import Mapping
import datetime
from typing import Any
from typing import Final

import httpx

from src.clients.llm import chat
from src.config import settings
from src.io.schemas import llm

# Recognize the end of the free calls of the day. Any other 429 is brief.
_DAY_IS_SPENT: Final = 3036
_DAY: Final = datetime.timedelta(days=1)
_EXTRAS: Final[dict[str, Any]] = {
    # Turn off the reasoning: it makes the answer slower and longer.
    "chat_template_kwargs": {"enable_thinking": False},
    # Fail at once instead of waiting in a queue: a late answer is useless.
    "options": {"rejectIfBusy": True},
}


def _count_seconds_until_tomorrow() -> float:
    """Count the time until the free calls start again, at midnight of UTC.

    Returns:
        Seconds.
    """
    now = datetime.datetime.now(datetime.UTC)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return (midnight + _DAY - now).total_seconds()


class CloudflareProvider(chat.ChatProvider):
    """Send the conversations to Workers AI."""

    def __init__(
        self,
        llm_settings: settings.LlmSettings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Create the provider.

        Args:
            llm_settings: Address, which includes the account, model and key.
            transport: Replacement of the network, for the tests.
        """
        super().__init__(llm_settings, _EXTRAS, transport)

    def _read_error(
        self, response: httpx.Response, body: Mapping[str, Any]
    ) -> llm.LlmError:
        """Read why it refused a request. It has its own list of errors.

        Args:
            response: Its answer.
            body: Content of the answer, already read from JSON.

        Returns:
            The error.
        """
        found = body.get("errors")
        problems = found if isinstance(found, list) else []
        if any(
            isinstance(problem, dict) and problem.get("code") == _DAY_IS_SPENT
            for problem in problems
        ):
            return llm.LlmRateLimitError(_count_seconds_until_tomorrow())
        return super()._read_error(response, body)
