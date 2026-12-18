"""The application's own error types."""


class AppError(Exception):
    """Base class for the application's own errors."""


class MissingSettingError(AppError):
    """A required setting is unset or empty."""

    def __init__(self, name: str) -> None:
        super().__init__(f"missing setting: {name}")
        self.name = name


class IndexingError(AppError):
    """The search service could not be set up or could not index."""


class InvalidInputError(AppError):
    """The ingest target does not exist or is not a supported file type."""


class LoadError(AppError):
    """A document file could not be loaded."""


class UnknownDocumentError(AppError):
    """No document that is not deleted is stored under the given file name or URL."""

    def __init__(self, name: str) -> None:
        super().__init__(f"unknown document: {name}")
        self.name = name
