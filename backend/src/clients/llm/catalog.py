"""Choose the provider of the model by its name in the settings.

To add another one, write its adapter in this folder and list it here.
"""

from collections.abc import Callable
from typing import Final

from src.clients.llm import chat
from src.clients.llm import cloudflare
from src.clients.llm import openrouter
from src.clients.llm import simulated
from src.config import settings

type Provider = chat.ChatProvider | simulated.SimulatedProvider

_PROVIDERS: Final[dict[str, Callable[[settings.LlmSettings], Provider]]] = {
    "cloudflare": cloudflare.CloudflareProvider,
    "openrouter": openrouter.OpenRouterProvider,
    "simulated": lambda _: simulated.SimulatedProvider(),
}


def create_provider(llm_settings: settings.LlmSettings) -> Provider:
    """Create the provider of LLM_PROVIDER.

    Args:
        llm_settings: Settings of the model.

    Returns:
        The provider.

    Raises:
        ValueError: If there is no provider with that name.
    """
    create = _PROVIDERS.get(llm_settings.provider)
    if create is None:
        known = ", ".join(_PROVIDERS)
        raise ValueError(f"LLM_PROVIDER must be one of: {known}")
    return create(llm_settings)
