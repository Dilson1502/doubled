"""Share a client of the API among the tests."""

from fastapi import testclient
import pytest

from src.api import application
from src.config import settings


@pytest.fixture(name="client")
def _client() -> testclient.TestClient:
    """Create a client of the API, without a database or a model.

    Returns:
        The client.
    """
    llm = settings.LlmSettings(
        "none", "http://localhost", "none", 1, 1, 1, "key"
    )
    return testclient.TestClient(
        application.create_app(settings.Settings("postgresql://unused", 1, llm))
    )
