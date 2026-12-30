"""Define why a provider gave no usable answer, the same for all of them."""

from src.io.schemas import llm


class LlmTimeoutError(llm.LlmError):
    """Report that the answer did not arrive in time."""


class LlmInvalidAnswerError(llm.LlmError):
    """Report that the answer does not have the expected shape."""
