# logging.py template

One JSON object per line on standard error, and optionally the same lines in a size-rotating log file. Every line carries `run_id`. Optional Application Insights export of the app's own log lines only.

```python
"""Logging setup: one JSON object per line on standard error, and optionally in a log file.

Callers log a plain sentence as the message and pass searchable fields with
`extra={...}`, including `event` (a short machine name). Never put document
text, keys or tokens in either.

Entry points call `configure_logging()` once at start-up. Library modules only
do `logger = logging.getLogger(__name__)`.
"""

import json
import logging
import sys
import uuid
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Time zone of the "time" field. UTC by default. For local time use, for example:
# timezone(timedelta(hours=5, minutes=30), "IST")
LOG_TIME_ZONE = timezone.utc

# Top-level package name of the app. Only loggers under it are sent to telemetry.
APP_LOGGER_NAME = "src"

# Libraries that log every request and response at INFO. Their warnings and errors still show.
NOISY_LIBRARIES = ("azure", "urllib3", "opentelemetry")

# Call tracking switched off for telemetry, so only our own log lines are sent.
REQUEST_TRACKERS = ("azure_sdk", "requests", "urllib", "urllib3", "httpx")

# One short ID per process run. Every log line carries it as `run_id`, so one run can be filtered.
RUN_ID = uuid.uuid4().hex[:8]

# Fields every log record already has. Anything else on a record came from `extra={...}`.
STANDARD_RECORD_FIELDS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "taskName"}

run_id_added = False


def add_run_id_to_records() -> None:
    """Stamp `run_id` on every log record, wherever it goes (terminal or telemetry)."""
    global run_id_added
    if run_id_added:
        return

    original_factory = logging.getLogRecordFactory()

    def factory_with_run_id(*args, **kwargs):
        record = original_factory(*args, **kwargs)
        record.run_id = RUN_ID
        return record

    logging.setLogRecordFactory(factory_with_run_id)
    run_id_added = True


class JsonFormatter(logging.Formatter):
    """Turn a log record into one JSON line: time, level, message, then the `extra` fields."""

    def format(self, record: logging.LogRecord) -> str:
        log_line = {
            "time": datetime.fromtimestamp(record.created, LOG_TIME_ZONE).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        for field_name, field_value in vars(record).items():
            if field_name not in STANDARD_RECORD_FIELDS:
                log_line[field_name] = field_value
        if record.exc_info:
            log_line["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_line, default=str)


class JsonHandler(logging.StreamHandler):
    """Our own handler type, so configure_logging can find and replace it on a second call."""


class JsonFileHandler(RotatingFileHandler):
    """Same idea for the log file: a file that rolls over to .1, .2 ... when it gets too big."""


def configure_telemetry(connection_string: str | None) -> bool:
    """Also send this app's own logs to Application Insights.

    Does nothing and returns False when no connection string is set. Library request
    logs are not sent, only the events this app logs.
    """
    if not connection_string:
        return False

    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(
        connection_string=connection_string,
        logger_name=APP_LOGGER_NAME,
        enable_live_metrics=True,
        enable_performance_counters=False,
        # On Windows the exporter cannot lock down its retry folder and logs an error.
        disable_offline_storage=True,
        # Switch off request tracking: it would add a row for every call and bury our log lines.
        instrumentation_options={tracker: {"enabled": False} for tracker in REQUEST_TRACKERS},
    )
    return True


def configure_logging(
    level: int | str = logging.INFO,
    log_file_path: str | None = None,
    log_file_max_bytes: int = 5 * 1024 * 1024,
    log_file_backups: int = 3,
    log_to_terminal: bool = True,
) -> None:
    """Send logs to standard error as JSON lines, and to a log file when a path is given.

    Pass log_to_terminal=False for a program that talks to the user (a chat), so the JSON
    lines do not mix into the conversation. They still go to the log file.

    Safe to call twice. `level` is a level or its name, such as "DEBUG". The log file
    (and its folder) is created if missing and rolls over at `log_file_max_bytes`,
    keeping `log_file_backups` old files.
    """
    add_run_id_to_records()

    root_logger = logging.getLogger()
    for old_handler in [h for h in root_logger.handlers if isinstance(h, (JsonHandler, JsonFileHandler))]:
        root_logger.removeHandler(old_handler)

    if log_to_terminal:
        json_handler = JsonHandler(sys.stderr)
        json_handler.setFormatter(JsonFormatter())
        root_logger.addHandler(json_handler)

    if log_file_path:
        Path(log_file_path).parent.mkdir(parents=True, exist_ok=True)
        file_handler = JsonFileHandler(
            log_file_path, maxBytes=log_file_max_bytes, backupCount=log_file_backups, encoding="utf-8"
        )
        file_handler.setFormatter(JsonFormatter())
        root_logger.addHandler(file_handler)

    root_logger.setLevel(level)

    for library_name in NOISY_LIBRARIES:
        logging.getLogger(library_name).setLevel(logging.WARNING)
```

## Swap points

- `LOG_TIME_ZONE`: the zone shown in the `time` field.
- `APP_LOGGER_NAME`: the app's top-level package (`src`, `app`, `myservice`).
- `configure_telemetry`: replace the exporter for another backend (or delete the function if there is none); keep the "return False when not configured" behaviour.
- `NOISY_LIBRARIES` / `REQUEST_TRACKERS`: add the libraries your stack makes chatty.

## Example output

```json
{"time": "2026-01-01T10:00:00+00:00", "level": "INFO", "message": "Loaded documents from storage", "run_id": "9eacb196", "event": "documents_loaded", "container": "raw", "count": 12}
```
