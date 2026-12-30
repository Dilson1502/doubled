"""Connect to Postgres."""

from typing import Any
from typing import Final

import psycopg
import psycopg_pool

type Connection = psycopg.AsyncConnection[tuple[Any, ...]]
type Pool = psycopg_pool.AsyncConnectionPool[Connection]

_MIN_CONNECTIONS: Final = 1
_MAX_CONNECTIONS: Final = 10
# Fail soon when Postgres does not answer: a person is waiting.
_WAIT_S: Final = 5


def create_pool(database_url: str) -> Pool:
    """Prepare the connections, without opening any yet.

    Args:
        database_url: Address of Postgres, with the credentials.

    Returns:
        The connections. Each block that takes one is a transaction.
    """
    return psycopg_pool.AsyncConnectionPool(
        database_url,
        min_size=_MIN_CONNECTIONS,
        max_size=_MAX_CONNECTIONS,
        timeout=_WAIT_S,
        check=psycopg_pool.AsyncConnectionPool.check_connection,
        open=False,
    )
