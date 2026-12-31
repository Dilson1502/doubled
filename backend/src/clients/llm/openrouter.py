"""Talk to OpenRouter."""

import httpx

from src.clients.llm import chat
from src.config import settings

_KEY_PATH = "/key"
_KEY_TIMEOUT_S = 5.0


class OpenRouterProvider(chat.ChatProvider):
    """Send the conversations to OpenRouter."""

    def __init__(
        self,
        llm_settings: settings.LlmSettings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        """Create the provider.

        Args:
            llm_settings: Address, model, key and permission to train.
            transport: Replacement of the network, for the tests.
        """
        collection = "allow" if llm_settings.allows_training else "deny"
        extras = {
            # Turn off the reasoning: it makes the answer slower and longer.
            "reasoning": {"enabled": False},
            # Refuse the providers that train with what the players write,
            # unless the settings accept it. A model without any other answers
            # a 404.
            "provider": {"data_collection": collection},
        }
        super().__init__(llm_settings, extras, transport)

    async def count_calls_left(self) -> int | None:
        """Ask how many free calls the account has left today.

        It counts what other programs spent with the same account, and asking
        it spends none.

        Returns:
            The calls, or nothing when the provider does not say it.
        """
        try:
            response = await self._client.get(_KEY_PATH, timeout=_KEY_TIMEOUT_S)
            response.raise_for_status()
            usage = response.json()["data"]["free_model_daily_requests"]
            return max(0, int(usage["remaining"]))
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return None
