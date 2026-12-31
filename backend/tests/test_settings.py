"""Test the settings."""

import pytest

from src.config import settings


def test_secrets_are_never_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LLM_PROVIDER", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.setenv(name, "x")
    for name in (
        "MAX_AIS_PER_ROOM",
        "LLM_MAX_PER_MINUTE",
        "LLM_MAX_PER_DAY",
        "LLM_MAX_PER_AI",
    ):
        monkeypatch.setenv(name, "5")
    monkeypatch.setenv("LLM_API_KEY", "secret-key")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secret-password@x/y")
    monkeypatch.delenv("LLM_ALLOWS_TRAINING", raising=False)
    found = settings.read_from_environment()
    assert found.llm.api_key == "secret-key"
    assert "secret" not in repr(found)
    # Refuse the training unless somebody accepts it in so many words.
    assert not found.llm.allows_training
    for value, expected in (("", False), ("false", False), ("true", True)):
        monkeypatch.setenv("LLM_ALLOWS_TRAINING", value)
        found = settings.read_from_environment()
        assert found.llm.allows_training is expected
