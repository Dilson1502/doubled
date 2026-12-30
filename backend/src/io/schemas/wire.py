"""Define what every message to or from a browser has in common."""

import pydantic


class WireModel(pydantic.BaseModel):
    """Refuse unknown fields, and never change after it is created.

    An unknown field in an answer is an error too, so that no internal data
    leaves the server by accident.
    """

    model_config = pydantic.ConfigDict(extra="forbid", frozen=True)
