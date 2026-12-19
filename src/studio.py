"""LangGraph Studio entry point: expose the HR assistant agent to `langgraph dev`.

    langgraph dev          # from the project root; opens Studio at the URL it prints

langgraph.json points at the `agent` variable below. Studio keeps the conversation memory
itself, so the agent is built without its own checkpointer. The collection must already be
filled: run python -m src.cli.ingest once first.
"""

from src.core.config import check_settings, settings
from src.service.retrieval.retrieval_pipeline import build_agent
from src.utils.logging import configure_logging

check_settings()
configure_logging(
    log_file_path=settings.LOG_FILE_PATH,
    log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
    log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
    log_to_terminal=False,
)

agent = build_agent(use_memory=False)
