# Entry points for the query side (src/cli/chat.py and src/main.py)

Two thin programs over the retrieval pipeline. Neither contains logic of its own; they check settings, set up logging, build the agent once and call `ask`.

## chat.py (python -m src.cli.chat)

- One file per command in `cli/`, never a `cli.py`. Flags with `argparse`: `--verbose` (also show the JSON logs in the terminal) and `--debug` (print every agent step).
- **Logging:** `configure_logging(..., log_to_terminal=arguments.verbose)` so JSON log lines do not mix into the conversation; they still go to the log file.
- **Start-up errors** (for example an empty collection) print one line to standard error and return exit code 1.
- **The loop:** read a line, ignore blanks, `/exit` (or `exit`, `quit`, Ctrl+C, end of input) quits, `/new` starts a new `thread_id`. A failed question prints a short apology and the chat continues; only `AppError` is caught per question, so real bugs still surface.
- `print` is allowed here: it is the program's own output, not logging.

```python
"""CLI: chat with the assistant in the terminal.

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
from src.service.retrieval.retrieval_pipeline import ask, build_agent
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry

EXIT_WORDS = {"/exit", "/quit", "exit", "quit"}


def parse_arguments() -> argparse.Namespace:
    """Read the command line flags."""
    parser = argparse.ArgumentParser(description="Chat with the assistant.")
    parser.add_argument("--verbose", action="store_true", help="show the JSON logs in the terminal too")
    parser.add_argument("--debug", action="store_true", help="print every step of the agent")
    return parser.parse_args()


def chat_loop(agent) -> None:
    """Read questions until the user quits. A failed question is reported and the chat goes on."""
    thread_id = uuid.uuid4().hex
    print("Assistant ready. /new = new conversation, /exit = quit.")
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
        agent = build_agent(debug=arguments.debug)
    except AppError as error:
        print(f"Could not start the chat: {error}", file=sys.stderr)
        return 1

    chat_loop(agent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## main.py (python -m src.main)

A scripted demo: build the agent, ask a fixed list of questions, print each answer. Use real questions that show the pattern: a narrow one, a broad one, one the documents do not answer, a follow-up that needs memory, and one outside the topic. Logs go to the file only. The exit code is 1 if any question failed.

```python
"""Entry point: a command-line demo of the assistant.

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
    "<a narrow question with a one-line answer>",
    "<a broad question that needs several documents>",
    "<a question the documents do not answer>",
    "<a follow-up that needs the earlier answer>",
    "<a question outside the topic>",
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

    print("Connecting to the assistant...")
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
```

Entry-point order for both: `check_settings()`, `configure_logging(...)`, `configure_telemetry(...)`, `configure_tracing()` (the agent also calls it), build the agent, then ask.
