# tracing.py template (LangSmith)

LangChain sends a trace of every model call, tool call and agent step to LangSmith when the
`LANGSMITH_TRACING` environment variable is `"true"`. The API key and endpoint are read from the
environment too, and `load_dotenv()` in `config.py` already puts them there from `.env`.

The on/off switch and the names live in `settings.yaml` (not `.env`), so one small module copies
them into the environment and logs the result. Entry points that call a model (an app, a chat,
an agent builder) call `configure_tracing()` once, after logging is configured and before the
first model call. Ingestion-only entry points do not need it.

```python
"""LangSmith tracing: switch it on from settings and log whether this run is traced.

Runs go to the LangSmith project "<agent_id>-<environment>" (settings.yaml, tracing section),
for example my-agent-local. Without a project name LangSmith uses "default".
"""

import logging
import os

from langsmith.utils import get_env_var

from src.core.config import settings

logger = logging.getLogger(__name__)


def configure_tracing() -> bool:
    """Turn LangSmith tracing on when settings.yaml asks for it and a key is set.

    Returns True when tracing is on. Never raises: a run without tracing is still a good run.
    """
    if not settings.TRACING_ENABLED:
        logger.info("LangSmith tracing is off (tracing.enabled is false in settings.yaml)", extra={"event": "tracing_off"})
        return False

    if not settings.TRACING_API_KEY:
        logger.warning(
            "LangSmith tracing is wanted but the API key is not set, so it stays off",
            extra={"event": "tracing_off_no_key"},
        )
        return False

    project = f"{settings.TRACING_AGENT_ID}-{settings.TRACING_ENVIRONMENT}"
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_PROJECT"] = project
    get_env_var.cache_clear()  # the library remembers env values it has already read
    logger.info("LangSmith tracing is on", extra={"event": "tracing_on", "project": project})
    return True
```

Swap points: the `settings.TRACING_*` names (match your `config.py`), and the project naming rule.
`TRACING_API_KEY` must be read from `LANGSMITH_API_KEY` in `config.py` so the SDK and the
setting see the same value.

## Why it is written this way

- **The switch is copied into the environment** because the SDK only reads the environment. If the
  flag was moved from `.env` to YAML, tracing silently stays off until this module runs.
- **`get_env_var.cache_clear()`** because the library caches env values it already read.
- **A project name is set** because otherwise every run lands in `default`, and the dashboard looks
  empty when you open the project you expected.
- **Never raises:** tracing is optional; a missing key is a warning, not a crash.
- **Privacy:** tracing uploads questions, retrieved text and answers. Turn the flag off for tests
  that use real questions: set `settings.TRACING_ENABLED = False` before the first model call.

## Testing it

- Flag on and key set: returns `True`, `os.environ["LANGSMITH_TRACING"] == "true"`, and
  `langsmith.utils.tracing_is_enabled()` is `True`; the project env var equals `<agent_id>-<environment>`.
- No key, or flag off: returns `False` and the env var stays unset.
- Never send a real trace in a test.
