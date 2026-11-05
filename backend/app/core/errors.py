class DocumentError(ValueError):
    """Document cannot be parsed or processed as requested."""


class ModelUnavailable(RuntimeError):
    """Local Ollama is unreachable or the requested model is unavailable."""


class InvalidModelOutput(RuntimeError):
    """The generation service returned an invalid response."""
