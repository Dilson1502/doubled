"""Define how the waiting room refuses a request."""

from src.io.schemas import http
from src.io.schemas import names


class LobbyError(Exception):
    """Report that a request cannot be done.

    Attributes:
        code: Reason, which each browser writes in the language of its player.
        quota: Details of "ai_quota".
    """

    def __init__(
        self, code: names.ProblemCode, quota: http.QuotaProblem | None = None
    ) -> None:
        """Create the error.

        Args:
            code: Reason.
            quota: Details of "ai_quota".
        """
        super().__init__(code)
        self.code = code
        self.quota = quota
