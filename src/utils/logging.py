"""Logging setup: one JSON object per line on standard error.

Callers log a plain sentence as the message and pass searchable fields with
`extra={...}`, including `event` (a short machine name). Never put document
text, chunk text, keys or tokens in either.

Entry points call `configure_logging()` once at start-up. Library modules only
do `logger = logging.getLogger(__name__)`.
"""

import json
import logging
import sys
import uuid
from datetime import datetime, timedelta, timezone

# Terminal log times are in Indian Standard Time. Application Insights stores UTC.
INDIAN_TIME_ZONE = timezone(timedelta(hours=5, minutes=30), "IST")

# Libraries that log every request and response at INFO. Their warnings and errors still show.
NOISY_LIBRARIES = ("azure", "urllib3", "opentelemetry")

# Call tracking we switch off for Application Insights, so only our own log lines are sent.
REQUEST_TRACKERS = ("azure_sdk", "requests", "urllib", "urllib3", "httpx")

# One short ID per process run. Every log line carries it as `run_id`, so one run can be filtered.
RUN_ID = uuid.uuid4().hex[:8]

# Fields every log record already has. Anything else on a record came from `extra={...}`.
STANDARD_RECORD_FIELDS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "taskName"}

run_id_added = False


def add_run_id_to_records() -> None:
    """Stamp `run_id` on every log record, wherever it goes (terminal or Application Insights)."""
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
            "time": datetime.fromtimestamp(record.created, INDIAN_TIME_ZONE).isoformat(),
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


def configure_telemetry(connection_string: str | None) -> bool:
    """Also send this app's own logs (the `src` loggers) to Application Insights.

    Does nothing and returns False when no connection string is set. The Azure SDK's
    request logs are not sent, only the events this app logs.
    """
    if not connection_string:
        return False

    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor(
        connection_string=connection_string,
        logger_name="src",
        enable_live_metrics=True,
        enable_performance_counters=False,
        # On Windows the exporter cannot lock down its retry folder and logs an error.
        disable_offline_storage=True,
        # Switch off request tracking: it would add a row for every call and bury our log lines.
        instrumentation_options={tracker: {"enabled": False} for tracker in REQUEST_TRACKERS},
    )
    return True


def configure_logging(level: int | str = logging.INFO) -> None:
    """Send logs to standard error as JSON lines. Safe to call twice.

    `level` is a level or its name, such as "DEBUG".
    """
    add_run_id_to_records()

    root_logger = logging.getLogger()
    for old_handler in [h for h in root_logger.handlers if isinstance(h, JsonHandler)]:
        root_logger.removeHandler(old_handler)

    json_handler = JsonHandler(sys.stderr)
    json_handler.setFormatter(JsonFormatter())
    root_logger.addHandler(json_handler)
    root_logger.setLevel(level)

    for library_name in NOISY_LIBRARIES:
        logging.getLogger(library_name).setLevel(logging.WARNING)
