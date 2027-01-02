"""Create the web application."""

import asyncio
from collections.abc import AsyncIterator
import contextlib
import datetime

import fastapi

from src.api import errors
from src.api import play
from src.api import rooms
from src.api import routes
from src.clients.llm import catalog
from src.config import settings
from src.io import postgres
from src.io.schemas import quota as quota_schemas
from src.io.writers import llm_usage
from src.io.writers import room_repository
from src.io.writers import session_repository
from src.services.ai import gate
from src.services.ai import quota
from src.services.lobby import cleaning
from src.services.lobby import lobby
from src.services.rooms import game
from src.services.rooms import hub
from src.services.rooms import live_room

_TITLE = "Doubled API"
_VERSION = "0.1.0"


@contextlib.asynccontextmanager
async def _run(app: fastapi.FastAPI) -> AsyncIterator[None]:
    """Keep the connections open and the tables clean while the server lives.

    Args:
        app: Application.

    Yields:
        Nothing, while the server attends requests.
    """
    pool: postgres.Pool = app.state.pool
    # Start even if Postgres does not answer: the pool keeps trying.
    await pool.open(wait=False)
    cleaner = asyncio.create_task(cleaning.run_cleaning(app.state.rooms))
    try:
        yield
    finally:
        await app.state.hub.close()
        await app.state.gate.close()
        await app.state.provider.close()
        cleaner.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await cleaner
        await pool.close()


def _get_quiet_life(app_settings: settings.Settings) -> datetime.timedelta:
    """Get the time that a room stays open if nobody does anything.

    Args:
        app_settings: Settings of the backend.

    Returns:
        The time.
    """
    return datetime.timedelta(minutes=app_settings.room_quiet_minutes)


def _add_live_rooms(
    app: fastapi.FastAPI, app_settings: settings.Settings
) -> None:
    """Add the matches in real time, and the only way to the model.

    Args:
        app: Application, with its repositories.
        app_settings: Settings of the backend.
    """
    llm = app_settings.llm
    provider = catalog.create_provider(llm)
    ledger = llm_usage.LlmUsageWriter(
        app.state.pool,
        quota_schemas.CallLimits(
            provider.model, llm.max_per_minute, llm.max_per_day
        ),
    )
    app.state.provider = provider
    app.state.gate = gate.SharedLlmGate(provider, ledger)
    app.state.hub = hub.Hub(
        live_room.Shared(
            sessions=app.state.sessions,
            rooms=app.state.rooms,
            lobby=app.state.lobby,
            keeper=quota.QuotaKeeper(ledger, provider, llm),
            ai_settings=game.AiSettings(app.state.gate, llm.max_per_ai),
            quiet_life=_get_quiet_life(app_settings),
        )
    )


def create_app(app_settings: settings.Settings) -> fastapi.FastAPI:
    """Build the application.

    Args:
        app_settings: Settings of the backend.

    Returns:
        The application.
    """
    app = fastapi.FastAPI(title=_TITLE, version=_VERSION, lifespan=_run)
    pool = postgres.create_pool(app_settings.database_url)
    app.state.settings = app_settings
    app.state.pool = pool
    app.state.sessions = session_repository.SessionRepository(pool)
    app.state.rooms = room_repository.RoomRepository(
        pool, _get_quiet_life(app_settings)
    )
    app.state.lobby = lobby.Lobby(
        app.state.sessions, app.state.rooms, app_settings.max_ais_per_room
    )
    _add_live_rooms(app, app_settings)
    errors.add_handlers(app)
    app.include_router(routes.router)
    app.include_router(rooms.router)
    app.include_router(play.router)
    return app
