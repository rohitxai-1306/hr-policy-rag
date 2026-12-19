---
name: app-logging-and-exceptions
description: >-
  House pattern for error handling and logging in any Python application (API, CLI, worker, RAG or agent app) - one src/utils/exceptions.py with an AppError base class and small specific errors, one src/utils/logging.py that writes one JSON object per line to standard error (and a rotating log file) with a per-run run_id and optional OpenTelemetry export to a monitoring backend, one src/utils/tracing.py that switches on model tracing from settings and names its project, and the rule for using them together (catch the library error, log a sentence with an event field, raise our own error from the original). Use whenever writing or reviewing try/except blocks, custom exceptions, error classes, error messages, logger setup, structured or JSON logging, log levels, log fields, telemetry, tracing, or when the user says "add logging", "add exception handling", "proper error handling", "log properly", "custom exception names", "stop swallowing errors", even if they name no pattern. Generic and domain independent.
---

# Application logging and exceptions

Three small modules and one habit. The modules give every project the same error vocabulary and the same log format; the habit makes every failure end up in both: logged once with searchable fields, then raised as our own error type with the original cause attached. Anyone debugging a run can filter by `run_id`, search by `event`, and catch `AppError` to handle everything the app raises on purpose.

## Files

```
src/utils/
├── __init__.py
├── exceptions.py     -> references/exceptions-template.md
├── logging.py        -> references/logging-template.md
└── tracing.py        -> references/tracing-template.md   (only for apps that call a model)
```

Create `exceptions.py` and `logging.py` first; every other module imports them. `tracing.py` is added when the app calls a model. Copy the templates and change only the marked swap points (time zone, logger name, the domain error list).

## Exceptions

- One base class `AppError(Exception)`. Every error the app raises on purpose inherits from it, so a caller can catch `AppError` for all of them and still let real bugs (`TypeError`, `KeyError` in our own code) crash loudly.
- One class per failure the caller would handle differently, named for the failure, not the module: `DocumentLoadError`, `ChunkingError`, `PaymentDeclinedError`. A component that calls a service usually gets its own: `LLMError` (chat model), `RerankError` (rerank service), `AgentError` (agent could not be built or could not answer). Names end in `Error`. Avoid `Exception`, `GenericError`, `CustomError`.
- Body is a one-line docstring saying when it is raised. No logic.
- Add `__init__` only when the error carries data the caller needs. Store it as an attribute with a clear name and build a readable message from it:

```python
class MissingSettingError(AppError):
    """A required setting is not set or is empty."""

    def __init__(self, setting_name: str) -> None:
        super().__init__(f"missing setting: {setting_name}")
        self.setting_name = setting_name
```

- Always include `MissingSettingError`. Add domain errors as the project needs them; do not pre-create errors nothing raises. A project-specific list belongs in that project's skill, not here.
- Messages: lowercase, short, say what failed and which thing (`could not download object: report.pdf`). Never put secrets, tokens, connection strings or document text in a message.

## The try / log / raise pattern

```python
try:
    result = client.fetch(name)
except SpecificLibraryError as error:      # the library's own error when it has one
    logger.error("Could not fetch item", extra={"event": "item_fetch_failed", "item": name})
    raise ItemFetchError(f"could not fetch item: {name}") from error
```

Rules, and why:
- **Catch the narrowest error you can.** A broad `except Exception as error:  # <why>` is only for third-party code that raises many unrelated types (file parsers, embedding or vector clients); the comment explains why it is broad. Never a bare `except:` and never `except Exception: pass`.
- **Always `from error`.** The original traceback stays attached for debugging while callers see our type.
- **Log once, where you convert.** Log right before the raise, not again in each caller, so one failure is one log line.
- **Validate before the work.** Empty input, impossible settings, missing prerequisites: log and raise (or return early with a warning) at the top of the function instead of letting a library fail deep inside.
- **Do not swallow.** A failure is never turned into `None`, `[]` or `False` unless that is the documented meaning (`collection_exists` returning `False` for "not there" is fine; a failed network call is not "not there").
- **Where errors end.** Library layers raise `AppError` subclasses. The entry point (CLI `main`, API exception handler, worker loop) is the only place that catches `AppError` to show a friendly message or return a status code. A chat loop catches `AppError` per question, prints a short apology and keeps going. Inside an agent, a tool's `AppError` is turned into a plain message for the model by the agent's tool-error middleware, so the technical detail never reaches the model or the user.

## Logging

- `logger = logging.getLogger(__name__)` right after the imports in every module. Never `print()`, never `logging.info(...)` on the root logger, never create loggers with made-up names. Module names under the app package (`src...`) are what telemetry filters on.
- The message is a plain sentence ("Loaded documents from storage"). Everything searchable goes in `extra={...}`; the first key is always `event`, snake_case, `<thing>_<verbed>` or `<thing>_failed` (`documents_loaded`, `item_fetch_failed`).
- Other fields are short context: ids, counts, container or collection names, sizes, durations. Do **not** reuse log-record attribute names as keys (`name`, `message`, `args`, `module`, `msg`): the logging module raises on them. Use `item_name`, `blob_name`.
- Levels: `info` after a successful step with counts; `warning` when input was empty or something was skipped but the run continues; `error` right before a raise; `debug` for detail you only want when investigating; `exception()` only when you want the traceback in the log line and are not re-raising with `from error`.
- Never log secrets (keys, tokens, passwords, connection strings), personal data, or full document, prompt or chunk text. Log sizes and ids instead.
- Entry point calls `configure_logging(...)` once (it is safe to call twice), passing the log-file path, size limit and backup count from settings. The file gets the same JSON lines as the terminal, rolls over at the size limit, and its folder (`logs/`) is git-ignored. A program that talks to the user (a chat, a demo that prints answers) passes `log_to_terminal=False` so the JSON lines do not mix into the conversation; they still go to the file. `logging.py` never imports settings; the caller passes the values in. Telemetry export is optional and does nothing when no connection string is set.

## Entry point order

```python
check_settings()                 # stop early when config is missing
configure_logging(               # JSON lines on standard error and in the rotating log file
    log_file_path=settings.LOG_FILE_PATH,
    log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
    log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
    log_to_terminal=True,        # False for a chat or demo that prints to the user
)
configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)   # optional
configure_tracing()              # only if the app calls a model (references/tracing-template.md)
```

## Testing it

- Exceptions: raise through the real function with a fake collaborator that throws the library error, then `pytest.raises(ItemFetchError)` and assert `error.__cause__` is the original.
- Logs: use `caplog`; assert the `event` through `record.event` and that no secret value appears in `record.getMessage()` or `vars(record)`.
- `configure_logging()` twice must leave exactly one `JsonHandler` and one `JsonFileHandler` on the root logger, and with a `log_file_path` the log file must contain the JSON line.

## Tracing

`configure_tracing()` (template in `references/tracing-template.md`) copies the tracing flag from `settings.yaml` into the environment, sets the project name to `<agent_id>-<environment>`, and logs `tracing_on` or `tracing_off`. Two things to remember: tracing uploads questions, retrieved text and answers, so tests with real questions must switch it off first; and without a project name every run lands in the backend's shared default project (LangSmith calls it `default`).

## Working rules

- Add only the errors and log lines the code actually needs; do not invent a hierarchy up front.
- Do not add a logging framework, structlog or loguru unless the user asks; the standard library plus the JSON formatter is the pattern.
- When reviewing code, flag: bare or silent excepts, missing `from error`, `print` calls, secrets in logs, double logging of the same failure, errors named after modules instead of failures.
