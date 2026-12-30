"""Turn every failure into a `Problem`."""

import logging
from typing import Final

import fastapi
from fastapi import exceptions
from fastapi import responses
import psycopg
from starlette import exceptions as starlette_exceptions

from src.io.schemas import http
from src.io.schemas import names
from src.services.lobby import problems

_STATUSES: Final[dict[names.ProblemCode, int]] = {
    "invalid_request": 422,
    "no_session": 401,
    "room_not_found": 404,
    "room_full": 409,
    "already_seated": 409,
    "name_taken": 409,
    "not_host": 403,
    "not_ready": 409,
    "invalid_options": 422,
    "too_many_attempts": 429,
    "ai_quota": 409,
    "match_started": 409,
    "unavailable": 503,
}

_logger = logging.getLogger(__name__)


def _build_response(
    code: names.ProblemCode,
    status: int | None = None,
    quota: http.QuotaProblem | None = None,
) -> responses.JSONResponse:
    """Build the answer of a problem.

    Args:
        code: What happened.
        status: Status of HTTP, unless it is the one of the code.
        quota: Details of "ai_quota".

    Returns:
        The answer.
    """
    return responses.JSONResponse(
        http.Problem(code=code, quota=quota).model_dump(mode="json"),
        status_code=status or _STATUSES[code],
    )


async def _answer_lobby_error(
    _: fastapi.Request, error: Exception
) -> responses.JSONResponse:
    """Answer what the waiting room refused.

    Args:
        _: Current request.
        error: Reason.

    Returns:
        The problem.
    """
    assert isinstance(error, problems.LobbyError)
    return _build_response(error.code, quota=error.quota)


async def _answer_invalid_request(
    _: fastapi.Request, error: Exception
) -> responses.JSONResponse:
    """Answer a body that does not follow the contract, without repeating it.

    Args:
        _: Current request.
        error: Details, which may have texts of the player.

    Returns:
        The problem.
    """
    del error
    return _build_response("invalid_request")


async def _answer_http_error(
    _: fastapi.Request, error: Exception
) -> responses.JSONResponse:
    """Answer an address or a method that does not exist.

    Args:
        _: Current request.
        error: Error with its status.

    Returns:
        The problem.
    """
    assert isinstance(error, starlette_exceptions.HTTPException)
    return _build_response("invalid_request", error.status_code)


async def _answer_database_error(
    _: fastapi.Request, error: Exception
) -> responses.JSONResponse:
    """Answer that Postgres failed.

    Args:
        _: Current request.
        error: Error of the driver.

    Returns:
        The problem.
    """
    # Write only the kind of error: its text may have what a player wrote.
    _logger.error("Postgres failed: %s", type(error).__name__)
    return _build_response("unavailable")


def add_handlers(app: fastapi.FastAPI) -> None:
    """Make an application answer every failure with a `Problem`.

    Args:
        app: Application.
    """
    app.add_exception_handler(problems.LobbyError, _answer_lobby_error)
    app.add_exception_handler(
        exceptions.RequestValidationError, _answer_invalid_request
    )
    app.add_exception_handler(
        starlette_exceptions.HTTPException, _answer_http_error
    )
    app.add_exception_handler(psycopg.Error, _answer_database_error)
