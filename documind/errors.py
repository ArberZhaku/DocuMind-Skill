"""Exception types used by DocuMind."""


class DocuMindError(Exception):
    """Base exception for expected DocuMind failures."""


class ConfigurationError(DocuMindError):
    """Raised when configuration is invalid."""


class OllamaError(DocuMindError):
    """Raised when Ollama cannot complete a request."""


class IndexError(DocuMindError):
    """Raised when the local document index cannot be used."""


class IngestionError(DocuMindError):
    """Raised when a source document cannot be ingested."""
