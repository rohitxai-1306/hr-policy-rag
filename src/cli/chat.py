"""CLI: chat with the HR assistant in the terminal.

    python -m src.cli.chat                # chat; the JSON logs go to logs/app.log only
    python -m src.cli.chat --verbose      # also show the JSON logs in the terminal
    python -m src.cli.chat --debug        # also print every agent step
    python -m src.cli.chat --reasoning    # also show the model's reasoning summary

The answer is written as it is generated. Progress lines ("- Searching...") come first and the
token counts last. If the safety check blocks an answer after it was shown, a "[blocked ...]" line follows.

Type a question and press Enter. Type /new for a fresh conversation, /exit (or Ctrl+C) to quit.
The collection must already be filled: run python -m src.cli.ingest once first.
"""

import argparse
import sys
import uuid

from src.core.config import check_settings, settings
from src.service.retrieval.retrieval_pipeline import build_agent
from src.service.retrieval.streaming import stream_answer
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry

EXIT_WORDS = {"/exit", "/quit", "exit", "quit"}


def parse_arguments() -> argparse.Namespace:
    """Read the command line flags."""
    parser = argparse.ArgumentParser(description="Chat with the HR policy assistant.")
    parser.add_argument("--verbose", action="store_true", help="show the JSON logs in the terminal too")
    parser.add_argument("--debug", action="store_true", help="print every step of the agent")
    parser.add_argument("--reasoning", action="store_true", help="show the model's reasoning summary")
    return parser.parse_args()


def print_answer(agent, question: str, thread_id: str, show_reasoning: bool) -> None:
    """Stream one answer to the terminal: progress lines, then the text as it is written, then the token counts."""
    reasoning = ""
    answer_started = False
    for event in stream_answer(agent, question, thread_id):
        if event.kind == "progress":
            print(f"  - {event.text}", flush=True)
        elif event.kind == "reasoning":
            reasoning += event.text
        elif event.kind == "token":
            if not answer_started:
                if show_reasoning and reasoning:
                    print(f"\n  [reasoning] {reasoning.strip()}")
                print("\nAssistant: ", end="")
                answer_started = True
            print(event.text, end="", flush=True)
        elif event.kind == "cached":
            print("  - Found a saved answer (cache)", flush=True)
        elif event.kind == "replace":  # the safety check blocked the answer that was just shown
            print(f"\n\n  [blocked by the safety check] {event.text}", end="")
        elif event.kind == "usage":
            usage = event.usage
            print(
                f"\n\n  [{usage['input_tokens']} tokens in, {usage['output_tokens']} out, "
                f"{usage['reasoning_tokens']} of those out tokens were reasoning]"
            )


def chat_loop(agent, show_reasoning: bool) -> None:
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
            print_answer(agent, question, thread_id, show_reasoning)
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

    chat_loop(agent, show_reasoning=arguments.reasoning)
    return 0


if __name__ == "__main__":
    sys.exit(main())
