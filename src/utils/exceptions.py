"""The application's own error types.

Every error here inherits from AppError, so a caller can catch AppError to handle
any of them. Raise them with a short, plain message and `from error` to keep the cause.
"""


class AppError(Exception):
    """Base class for all of the application's own errors."""


class MissingSettingError(AppError):
    """A required setting is not set or is empty."""

    def __init__(self, setting_name: str) -> None:
        super().__init__(f"missing setting: {setting_name}")
        self.setting_name = setting_name


class DocumentLoadError(AppError):
    """A document could not be read from storage, or its content is not valid."""


class InvalidInputError(AppError):
    """The file or folder given to ingest does not exist or is not a supported type."""


class IndexingError(AppError):
    """The vector store could not be set up, or the chunks could not be indexed."""


class DocumentNotFoundError(AppError):
    """No stored document matches the given file name or URL."""

    def __init__(self, document_name: str) -> None:
        super().__init__(f"document not found: {document_name}")
        self.document_name = document_name


class DocumentSaveError(AppError):
    """A processed document could not be written to storage."""


class ChunkingError(AppError):
    """Documents could not be split into chunks."""


class EmbeddingError(AppError):
    """The embedding model could not be created or could not embed the text."""


class VectorStoreError(AppError):
    """The vector store (Qdrant) could not be reached, built or searched."""


class LLMError(AppError):
    """The chat model could not be created or could not answer."""


class RerankError(AppError):
    """The rerank service could not be reached or answered in an unexpected shape."""


class AgentError(AppError):
    """The agent could not be built or could not finish a question."""
