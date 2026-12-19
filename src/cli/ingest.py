"""CLI: run the ingestion pipeline once: upload data/, parse files, chunk, embed and fill Qdrant.

    python -m src.cli.ingest                 # everything, skipping collections that already have points
    python -m src.cli.ingest --force         # rebuild the collections from scratch
    python -m src.cli.ingest --hr-only       # only the clean HR collection
    python -m src.cli.ingest --noisy-only    # only the HR + noise collection
    python -m src.cli.ingest --no-upload     # do not re-upload the local data/ files
"""

import argparse
import sys

from src.core.config import check_settings, settings
from src.ingestion.ingestion_pipeline import run_ingestion
from src.utils.exceptions import AppError
from src.utils.logging import configure_logging, configure_telemetry


def parse_arguments() -> argparse.Namespace:
    """Read the command line flags."""
    parser = argparse.ArgumentParser(description="Load the HR documents into Qdrant.")
    parser.add_argument("--force", action="store_true", help="rebuild collections that already have points")
    parser.add_argument("--hr-only", action="store_true", help="build only the clean HR collection")
    parser.add_argument("--noisy-only", action="store_true", help="build only the HR + noise collection")
    parser.add_argument("--no-upload", action="store_true", help="skip uploading the local data/ files")
    return parser.parse_args()


def main() -> int:
    """Check settings, set up logging, run ingestion. Returns the exit code."""
    arguments = parse_arguments()
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)

    try:
        run_ingestion(
            force=arguments.force,
            hr=not arguments.noisy_only,
            noisy=not arguments.hr_only,
            upload=not arguments.no_upload,
        )
    except AppError as error:
        print(f"Ingestion failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
