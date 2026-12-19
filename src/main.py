from src.core.config import check_settings, settings
from src.utils.logging import configure_logging, configure_telemetry
from src.utils.tracing import configure_tracing


def main():
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)
    configure_tracing()
    print("Hello from hr-policy-rag!")


if __name__ == "__main__":
    main()
