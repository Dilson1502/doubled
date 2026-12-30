"""Create what opens a room or proves who a browser is."""

import base64
import hashlib
import secrets
from typing import Final
import uuid

_COOKIE_BYTES: Final = 32
# Leave out the characters that look alike when somebody reads them aloud.
_CODE_LETTERS: Final = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_CODE_CHARS: Final = 4
_INVITE_PURPOSE: Final = b"doubled invite"


def create_cookie() -> str:
    """Create the secret of a browser.

    Returns:
        A text that nobody can guess.
    """
    return secrets.token_urlsafe(_COOKIE_BYTES)


def create_code() -> str:
    """Create a short code to join by hand.

    Returns:
        The code, which another room may have.
    """
    return "".join(secrets.choice(_CODE_LETTERS) for _ in range(_CODE_CHARS))


def compute_invite(room_id: uuid.UUID) -> str:
    """Compute the token of the link of a room.

    It comes from the identifier, which is random and never leaves the server.
    So the server can give the link again to whoever joined with the code, and
    does not need to store it.

    Args:
        room_id: Room.

    Returns:
        The token.
    """
    digest = hashlib.sha256(_INVITE_PURPOSE + room_id.bytes).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def compute_hash(token: str) -> bytes:
    """Compute what the database keeps of a cookie or of a link.

    Args:
        token: Cookie or token of a link.

    Returns:
        The hash.
    """
    return hashlib.sha256(token.encode()).digest()


def read_code(key: str) -> str | None:
    """Read what somebody wrote as a short code.

    Args:
        key: Short code or token of a link.

    Returns:
        The code, or nothing when it cannot be one.
    """
    code = key.strip().upper()
    return code if len(code) == _CODE_CHARS else None
