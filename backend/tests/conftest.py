"""Share the application and its players among the tests."""

from collections.abc import AsyncIterator
from collections.abc import Callable
import os

import fastapi
from fastapi import testclient
import httpx
import pytest

from src.api import application
from src.config import settings

_DATABASE_URL = "DATABASE_URL"
_SITE = "https://testserver"

type OpenBrowser = Callable[[], httpx.AsyncClient]


def create_app(database_url: str) -> fastapi.FastAPI:
    """Create the application, with a simulated model.

    Args:
        database_url: Address of Postgres.

    Returns:
        The application.
    """
    llm = settings.LlmSettings(
        "simulated", "http://localhost", "none", 1_000, 1_000_000, 40, "key"
    )
    return application.create_app(settings.Settings(database_url, 1, 15, llm))


@pytest.fixture(name="anyio_backend")
def _anyio_backend() -> str:
    """Choose what runs the asynchronous tests.

    Returns:
        The same as in production.
    """
    return "asyncio"


@pytest.fixture(name="client")
def _client() -> testclient.TestClient:
    """Create a client of the API, without a database or a model.

    Returns:
        The client.
    """
    return testclient.TestClient(
        create_app("postgresql://unused"), base_url=_SITE
    )


@pytest.fixture(name="app")
async def _app(anyio_backend: str) -> AsyncIterator[fastapi.FastAPI]:
    """Run the application over the database of the environment.

    The tests only touch the rooms that they create, so the database may have
    others.

    Args:
        anyio_backend: What runs the test.

    Yields:
        The application, with its connections open.
    """
    del anyio_backend
    if _DATABASE_URL not in os.environ:
        pytest.skip("there is no database")
    app = create_app(os.environ[_DATABASE_URL])
    async with app.router.lifespan_context(app):
        yield app


@pytest.fixture(name="open_browser")
async def _open_browser(app: fastapi.FastAPI) -> AsyncIterator[OpenBrowser]:
    """Open browsers, each one with its own cookies.

    Args:
        app: Application.

    Yields:
        The function that opens one.
    """
    browsers: list[httpx.AsyncClient] = []

    def open_one() -> httpx.AsyncClient:
        """Open a browser.

        Returns:
            Its client.
        """
        browser = httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url=_SITE
        )
        browsers.append(browser)
        return browser

    yield open_one
    for browser in browsers:
        await browser.delete("/api/v1/rooms/current/seat")
        await browser.aclose()
