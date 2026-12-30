"""Define how the waiting room refuses a request."""

from src.io.schemas import names


class LobbyError(Exception):
    """Report that a request cannot be done.

    Attributes:
        code: Reason, which each browser writes in the language of its player.
    """

    def __init__(self, code: names.ProblemCode) -> None:
        """Create the error.

        Args:
            code: Reason.
        """
        super().__init__(code)
        self.code = code
