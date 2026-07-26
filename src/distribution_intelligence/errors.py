class ContractError(ValueError):
    """Raised when an input or generated artifact violates an explicit contract."""


class StageExecutionError(RuntimeError):
    """Raised when an external LLM stage fails or returns an invalid artifact."""
