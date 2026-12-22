"""CLI: score the HR assistant's answers with an LLM judge and upload the scores to LangSmith.

    python -m src.cli.evaluate

It asks the assistant every question in src/evaluation/dataset.py, then scores each answer for
correctness (matches the reference answer) and groundedness (supported by the policy passages).
The results appear in LangSmith as an experiment on the dataset named in settings.yaml (evals.dataset_name).
Needs LANGSMITH_API_KEY and the OpenRouter keys in .env, and a filled collection (python -m src.cli.ingest).
"""

import sys

from src.core.config import check_settings, settings
from src.evaluation.runner import run_evaluation
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry


def main() -> int:
    """Check settings, set up logging, run the evaluation. Returns the exit code."""
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
        log_to_terminal=False,
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)

    if not settings.LANGSMITH_API_KEY:
        print("LANGSMITH_API_KEY is not set in .env, so the scores cannot be uploaded.", file=sys.stderr)
        return 1

    print(f"Running the evaluation ({settings.EVAL_DATASET_NAME}). This asks every question, so it takes a few minutes...")
    try:
        results = run_evaluation()
    except AppError as error:
        print(f"The evaluation stopped: {error}", file=sys.stderr)
        return 1

    print(f"\nDone. Open the '{settings.EVAL_DATASET_NAME}' dataset in LangSmith to see the experiment.")
    print(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
