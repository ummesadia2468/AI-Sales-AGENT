"""Typed Ollama integration errors."""


class OllamaError(Exception):
    """Base error for Ollama inference failures."""


class OllamaUnavailableError(OllamaError):
    """Ollama could not be reached after retries."""


class OllamaTimeoutError(OllamaError):
    """Ollama did not respond before the configured timeout."""


class OllamaResponseError(OllamaError):
    """Ollama returned an invalid or unsuccessful response."""


class OllamaModelNotFoundError(OllamaError):
    """No suitable local model was found."""

