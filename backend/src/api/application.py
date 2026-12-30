"""Create the web application."""

import asyncio
from collections.abc import AsyncIterator
import contextlib

import fastapi

from src.api import errors
from src.api import rooms
from src.api import routes
from src.config import settings
from src.io import postgres
from src.io.writers import room_repository
from src.io.writers import session_repository
from src.services.lobby import cleaning
from src.services.lobby import lobby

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
        cleaner.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await cleaner
        await pool.close()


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
    app.state.rooms = room_repository.RoomRepository(pool)
    app.state.lobby = lobby.Lobby(
        app.state.sessions, app.state.rooms, app_settings.max_ais_per_room
    )
    errors.add_handlers(app)
    app.include_router(routes.router)
    app.include_router(rooms.router)
    return app
