"""Translate between HTTP and the services, without any other logic."""

import fastapi

from src.config import settings
from src.io.schemas import http
from src.io.schemas import station
from src.transforms import station_map

_PREFIX = "/api/v1"

router = fastapi.APIRouter(prefix=_PREFIX)


@router.get("/health")
def check_health() -> http.Health:
    """Answer while the process is alive.

    It does not ask Postgres on purpose: Railway restarts what does not answer,
    and a failure of the database must not end the games in memory.

    Returns:
        The state of the service.
    """
    return http.Health(status="ok")


@router.get("/station")
def get_station() -> station.Station:
    """Return the map, so that the page and the server share the same one.

    Returns:
        The station.
    """
    return station_map.STATION


@router.get("/model-provider")
def get_model_provider(request: fastapi.Request) -> http.ModelProvider:
    """Return who receives the texts, for the notice before the interview.

    Args:
        request: Current request.

    Returns:
        The provider of the settings.
    """
    llm: settings.LlmSettings = request.app.state.settings.llm
    return http.ModelProvider(
        name=llm.provider, model=llm.model, may_train=llm.allows_training
    )
