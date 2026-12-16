class AtlasError(Exception):
    """Base exception for Atlas Copilot."""


class AtlasValidationError(AtlasError):
    """Raised when domain data is invalid."""


class AtlasIngestionError(AtlasError):
    """Raised when data ingestion fails."""
