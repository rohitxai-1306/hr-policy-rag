# exceptions.py template

```python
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


class InvalidInputError(AppError):
    """The input given to an operation does not exist or is not supported."""


# Add one class per failure the caller handles differently, for example:
#
# class ResourceLoadError(AppError):
#     """A resource could not be read, or its content is not valid."""
#
# class ResourceNotFoundError(AppError):
#     """No stored resource matches the given name."""
#
#     def __init__(self, resource_name: str) -> None:
#         super().__init__(f"resource not found: {resource_name}")
#         self.resource_name = resource_name
```

## Naming guide

| Failure | Good name | Avoid |
|---|---|---|
| a file or record could not be read | `DocumentLoadError` | `LoadException`, `FileError` |
| a write failed | `DocumentSaveError` | `WriteFailure` |
| a setting is absent | `MissingSettingError` | `ConfigException` |
| an upstream API call failed | `<Service>RequestError` | `ApiError` |
| the chat model could not be created or called | `LLMError` | `ModelException` |
| the rerank service failed or answered in an unexpected shape | `RerankError` | `RerankFailure` |
| the agent could not be built or could not answer | `AgentError` | `AgentException` |
| input is wrong | `InvalidInputError` | `BadRequest` (that is an HTTP status, not an app error) |

## Mapping at the edge (only when there is an API)

```python
STATUS_BY_ERROR = {InvalidInputError: 400, ResourceNotFoundError: 404}

def to_status(error: AppError) -> int:
    return next((code for kind, code in STATUS_BY_ERROR.items() if isinstance(error, kind)), 500)
```

Library code never knows about HTTP; only the edge maps error types to status codes.
