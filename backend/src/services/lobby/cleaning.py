"""Delete what expired, because Postgres does not do it on its own."""

import asyncio
import logging
from typing import Final

from src.services import interfaces

_INTERVAL_S: Final = 60

_logger = logging.getLogger(__name__)


async def run_cleaning(
    rooms: interfaces.RoomRepository, interval_s: float = _INTERVAL_S
) -> None:
    """Delete what expired now and then, until it is cancelled.

    Args:
        rooms: Rooms.
        interval_s: Seconds between two times.
    """
    while True:
        try:
            await rooms.delete_expired()
        except Exception as error:  # Repeat it later anyway.
            # Write only the kind of error: its text may have personal data.
            _logger.warning("Cleaning failed: %s", type(error).__name__)
        await asyncio.sleep(interval_s)
