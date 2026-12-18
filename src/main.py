from src.core.config import check_settings, settings
from src.utils.logging import configure_logging, configure_telemetry


def main():
    check_settings()
    configure_logging()
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)
    print("Hello from hr-policy-rag!")


if __name__ == "__main__":
    main()
