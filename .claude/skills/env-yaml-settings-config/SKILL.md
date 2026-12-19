---
name: env-yaml-settings-config
description: >-
  Configuration pattern for any Python application (API, CLI, worker, LLM, RAG or agent app) - secrets, API keys, endpoints and URLs in .env, every other value in src/core/settings.yaml, both loaded by one src/core/config.py that holds a plain `class Settings` of os.getenv and yaml_config[...] lines, plus a simple check_settings() that stops early with a clear message when a required key is missing. Use whenever creating, scaffolding, editing or reviewing config.py, settings.yaml, .env, environment variables, API keys, service endpoints, model, storage, database, vector store, chunking, retrieval or tracing settings, "load env", "settings class", "where should this value live", or "validate keys at startup" - even if the user does not name the pattern. Generic and independent of any provider or project.
---

# .env + settings.yaml + config.py

One rule decides where a value lives: **if leaking it would matter or it is a connection address, it goes in `.env`; every other value goes in `settings.yaml`.** One module, `src/core/config.py`, reads both, so the rest of the app never touches `os.getenv` or opens YAML.

## Layout

```
project/
├── .env                      # secrets + endpoints/URLs (git-ignored)
├── requirements.txt          # python-dotenv, pyyaml (+ pyproject.toml dependencies, keep both in sync)
├── main.py                   # calls check_settings() first
└── src/
    ├── __init__.py
    └── core/
        ├── __init__.py
        ├── config.py         # Settings class + check_settings()
        └── settings.yaml     # non-secret values, grouped by section
```

## What goes where

| `.env` (never in YAML) | `settings.yaml` |
|---|---|
| API keys, tokens, connection strings | model or deployment names, API version, embedding dimensions |
| Endpoints and base URLs (`*_ENDPOINT`, `*_URL`, `*_BASE_URL`) | bucket, table, collection and index names |
| | tunables: chunk size, overlap, top-k, batch sizes, limits |
| | feature flags, tracing flag, environment label, timeouts, retry counts |

Keep endpoints and URLs in `.env` even though they are not secret: they differ per environment and reveal resource names.

## config.py pattern (follow strictly)

```python
"""Runtime configuration: plain os.getenv and dotenv, with non-secret values in settings.yaml.

The only module that reads the environment, .env and settings.yaml.
Everything else does `from src.core.config import settings`.
"""

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

# Open settings.yaml once, then read values with square brackets.
with open(Path(__file__).with_name("settings.yaml"), encoding="utf-8") as yaml_file:
    yaml_config = yaml.safe_load(yaml_file)


class Settings:
    """Flat settings. Keys and endpoints come from the environment, the rest from YAML."""

    # --- Model service ---
    MODEL_ENDPOINT = os.getenv("MODEL_ENDPOINT")
    MODEL_API_KEY = os.getenv("MODEL_API_KEY")
    MODEL_API_VERSION = yaml_config["model"]["api_version"]
    MODEL_NAME = yaml_config["model"]["name"]

    # --- Storage ---
    STORAGE_URL = os.getenv("STORAGE_URL")
    STORAGE_CONNECTION_STRING = os.getenv("STORAGE_CONNECTION_STRING")  # optional key sign-in
    STORAGE_CONTAINER = yaml_config["storage"]["container"]

    # --- settings.yaml: chunking ---
    CHUNK_SIZE = yaml_config["chunking"]["chunk_size"]


settings = Settings()


def check_settings() -> None:
    """Stop early with a clear message if a required key or endpoint is missing from .env."""
    required = ["MODEL_ENDPOINT", "MODEL_API_KEY", "STORAGE_URL"]
    missing = [name for name in required if not getattr(settings, name)]
    if missing:
        raise SystemExit(f"Missing required settings in .env: {', '.join(missing)}")
```

Rules, and why:
- **Class attributes, no `self`, no `__init__`, no pydantic.** Anyone reads the whole config top to bottom; imports never crash on a missing value.
- **One line per value, attribute name = env var name in upper case,** grouped under `# --- Service ---` comments. Greppable from `.env` to usage.
- **Env values: `os.getenv("NAME")`.** Add an inline default or `int(...)` only when the user asks or a missing value would break the import.
- **YAML values: `yaml_config["section"]["key"]`** with square brackets, so a missing key fails at start-up naming the key. Attribute names stay upper case (`CHUNK_SIZE`).
- **`load_dotenv()` once at the top, `settings = Settings()` at the bottom.** Other modules only import `settings`.
- **No `validate()` method, no custom exception class.** Required-key checking is the single function `check_settings()` after `settings`.

## check_settings()

- List only values the app cannot run without: API keys, endpoints, URLs from `.env`. When a provider is switched (for example the reranker moves to another service), replace the old provider's names in this list with the new provider's, so the app does not stop for a key it no longer uses. Leave optional integrations (telemetry, tracing, fallback providers, an optional connection string) out unless the user says they are required.
- Report **all** missing names in one message, then `raise SystemExit(...)` - clear message, no traceback.
- Call it once, first thing in the entry point (`main()` in `main.py`), before any client is built.

## settings.yaml pattern

Top comment says secrets stay in `.env`. One top-level section per concern, each with a `# --- Name ---` comment, snake_case keys, a sensible order follows the data: model service, storage, database or vector store, chunking, retrieval, logging, tracing. Quote values YAML would misread (`api_version: "2024-01-01"`). Full example: [references/settings-yaml-example.md](references/settings-yaml-example.md).

**Chunking is an ingestion setting, not retrieval.** `chunk_size` / `chunk_overlap` go under `chunking:`; `top_k` and similar query-time values go under `retrieval:`.

## Working rules

1. **Start from the user's real `.env`.** Read variable *names* (never print or paste values of keys); build `Settings` from exactly those. Do not invent variables, sections or tunables the user did not ask for. A pasted reference file shows the style, not the contents to copy.
2. **When moving a value to YAML,** copy its value from `.env`, add the `yaml_config[...]` line, then delete it from `.env` (it would be a confusing duplicate). Warn if an SDK reads that variable straight from the environment (for example a tracing flag the SDK reads itself, which then no longer switches on by itself). The fix is a small `configure_tracing()` that copies the flag back into the environment (see the app-logging-and-exceptions skill).
3. **Dependencies:** `python-dotenv` and `pyyaml` go in both `requirements.txt` and `pyproject.toml`.
3a. **Switching a provider:** remove the old provider's attributes from `Settings` and from `check_settings()`, add the new ones, and tell the user which `.env` variables are now unused (do not edit their `.env` yourself).
4. **Never print, log or echo secrets,** and keep `.env` out of git; offer a `.env.example` with names only if asked.
5. **Verify:** run `python -c "from src.core.config import settings, check_settings; check_settings()"` with the project venv.
6. **Tests:** change values with `monkeypatch.setattr(settings, "NAME", ...)`; do not reload the module.
