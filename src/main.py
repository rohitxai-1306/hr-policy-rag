"""Entry point: a command-line demo of the HR assistant.

Run `python -m src.cli.ingest` once first to fill Qdrant, then:  python -m src.main
For your own questions use the chat instead:  python -m src.cli.chat
"""

import sys

from src.core.config import check_settings, settings
from src.service.retrieval.retrieval_pipeline import ask, build_agent
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry
from src.utils.tracing import configure_tracing

DEMO_QUESTIONS = [
    "How many paid annual leave days do I get?",
    "What is the notice period during probation?",
    "Can I work from home every day?",
    "What happens to my leave during my notice period?",
    "How many weeks of maternity leave am I entitled to?",
]


def main() -> int:
    """Check settings, set up logging, build the agent and ask the demo questions. Returns the exit code."""
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
        log_to_terminal=False,  # the demo prints questions and answers; logs go to the log file
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)
    configure_tracing()

    print("Connecting to the HR policy assistant...")
    try:
        agent = build_agent()
    except AppError as error:
        print(f"Could not start the assistant: {error}", file=sys.stderr)
        return 1
    print("Assistant ready!\n")

    failed = 0
    for question in DEMO_QUESTIONS:
        print("=" * 60)
        print("QUESTION:", question)
        print("-" * 60)
        try:
            print("ANSWER:", ask(agent, question))
        except AppError as error:
            failed += 1
            print(f"ANSWER: failed ({error})", file=sys.stderr)
        print("=" * 60)
        print()

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
