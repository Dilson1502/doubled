"""Translate between HTTP and the waiting rooms."""

from typing import Annotated
from typing import Final

import fastapi

from src.io.schemas import http
from src.io.schemas import views
from src.io.writers import session_repository
from src.services.lobby import lobby

# Make the browser refuse the cookie without HTTPS or from another domain. The
# browsers also accept it in http://localhost.
COOKIE: Final = "__Host-doubled"
_COOKIE_LIFE_S: Final = int(session_repository.GUEST_LIFE.total_seconds())
_ADDRESS_HEADER: Final = "X-Real-IP"

router = fastapi.APIRouter(prefix="/api/v1/rooms")


def _get_lobby_service(request: fastapi.Request) -> lobby.Lobby:
    """Get the service that the application created.

    Args:
        request: Current request.

    Returns:
        The service.
    """
    service: lobby.Lobby = request.app.state.lobby
    return service


def _get_address(request: fastapi.Request) -> str:
    """Get the address of the browser, only to limit the attempts.

    Args:
        request: Current request.

    Returns:
        The one that the proxy of Railway writes or, without it, the one of the
        connection.
    """
    host = request.client.host if request.client else ""
    return request.headers.get(_ADDRESS_HEADER, host)


def _set_cookie(response: fastapi.Response, cookie: str) -> None:
    """Send the cookie, whose life starts again.

    Args:
        response: Response that carries it.
        cookie: Secret of the browser.
    """
    response.set_cookie(
        COOKIE,
        cookie,
        max_age=_COOKIE_LIFE_S,
        path="/",
        secure=True,
        httponly=True,
        samesite="lax",
    )


type _Service = Annotated[lobby.Lobby, fastapi.Depends(_get_lobby_service)]
type _Address = Annotated[str, fastapi.Depends(_get_address)]
type _Cookie = Annotated[str | None, fastapi.Cookie(alias=COOKIE)]


@router.post("")
async def create_room(
    body: http.CreateRoomRequest,
    response: fastapi.Response,
    service: _Service,
    address: _Address,
    cookie: _Cookie = None,
) -> http.RoomResponse:
    """Create a room.

    Args:
        body: Name, language, mode and options.
        response: Response that carries the cookie.
        service: Waiting rooms.
        address: Address of the browser.
        cookie: Secret of the browser.

    Returns:
        The link and the waiting room.
    """
    entry = await service.create_room(body, cookie, address)
    _set_cookie(response, entry.cookie)
    return entry.response


@router.post("/join")
async def join_room(
    body: http.JoinRoomRequest,
    response: fastapi.Response,
    service: _Service,
    address: _Address,
    cookie: _Cookie = None,
) -> http.RoomResponse:
    """Join a room by its code or by its link.

    Args:
        body: Name, language and key.
        response: Response that carries the cookie.
        service: Waiting rooms.
        address: Address of the browser.
        cookie: Secret of the browser.

    Returns:
        The link and the waiting room.
    """
    entry = await service.join_room(body, cookie, address)
    _set_cookie(response, entry.cookie)
    return entry.response


@router.get("/current")
async def get_lobby(
    response: fastapi.Response, service: _Service, cookie: _Cookie = None
) -> views.LobbyView:
    """Show the waiting room of the player.

    Args:
        response: Response that carries the cookie.
        service: Waiting rooms.
        cookie: Secret of the browser.

    Returns:
        The waiting room.
    """
    view = await service.get_lobby(cookie)
    if cookie:
        _set_cookie(response, cookie)
    return view


@router.put("/current/options")
async def change_options(
    body: views.RoomOptions, service: _Service, cookie: _Cookie = None
) -> views.LobbyView:
    """Change the lives and the AIs, as the host.

    Args:
        body: The new ones.
        service: Waiting rooms.
        cookie: Secret of the browser.

    Returns:
        The waiting room.
    """
    return await service.change_options(cookie, body)


@router.put("/current/interview")
async def save_interview(
    body: http.InterviewRequest, service: _Service, cookie: _Cookie = None
) -> views.LobbyView:
    """Save the interview of the player.

    Args:
        body: Answers.
        service: Waiting rooms.
        cookie: Secret of the browser.

    Returns:
        The waiting room.
    """
    return await service.save_interview(cookie, body)


@router.delete("/current/seat", status_code=fastapi.status.HTTP_204_NO_CONTENT)
async def leave_room(service: _Service, cookie: _Cookie = None) -> None:
    """Leave the room.

    Args:
        service: Waiting rooms.
        cookie: Secret of the browser.
    """
    await service.leave_room(cookie)
