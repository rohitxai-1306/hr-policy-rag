"""CLI: chat with the HR assistant in the terminal.

    python -m src.cli.chat                # chat; the JSON logs go to logs/app.log only
    python -m src.cli.chat --verbose      # also show the JSON logs in the terminal
    python -m src.cli.chat --debug        # also print every agent step

Type a question and press Enter. Type /new for a fresh conversation, /exit (or Ctrl+C) to quit.
The collection must already be filled: run python -m src.cli.ingest once first.
"""

import argparse
import sys
import uuid

from src.core.config import check_settings, settings
from src.service.retrieval.retrieval_pipeline import ask, build_hr_assistant
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry

EXIT_WORDS = {"/exit", "/quit", "exit", "quit"}


def parse_arguments() -> argparse.Namespace:
    """Read the command line flags."""
    parser = argparse.ArgumentParser(description="Chat with the HR policy assistant.")
    parser.add_argument("--verbose", action="store_true", help="show the JSON logs in the terminal too")
    parser.add_argument("--debug", action="store_true", help="print every step of the agent")
    return parser.parse_args()


def chat_loop(agent) -> None:
    """Read questions until the user quits. A failed question is reported and the chat goes on."""
    thread_id = uuid.uuid4().hex
    print("HR assistant ready. Ask about HR policies. /new = new conversation, /exit = quit.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if not question:
            continue
        if question.lower() in EXIT_WORDS:
            return
        if question.lower() == "/new":
            thread_id = uuid.uuid4().hex
            print("Started a new conversation.")
            continue

        try:
            print(f"\nAssistant: {ask(agent, question, thread_id)}")
        except AppError as error:
            print(f"\nAssistant: sorry, something went wrong ({error}). Please try again.", file=sys.stderr)


def main() -> int:
    """Check settings, set up logging, build the agent, run the chat. Returns the exit code."""
    arguments = parse_arguments()
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
        log_to_terminal=arguments.verbose,
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)

    try:
        agent = build_hr_assistant(debug=arguments.debug)
    except AppError as error:
        print(f"Could not start the chat: {error}", file=sys.stderr)
        return 1

    chat_loop(agent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
