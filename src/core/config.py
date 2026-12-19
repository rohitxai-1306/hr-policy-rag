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

    # --- Azure OpenAI (Foundry) ---
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_API_VERSION = yaml_config["azure_openai"]["api_version"]
    AZURE_OPENAI_CHAT_DEPLOYMENT = yaml_config["azure_openai"]["chat_deployment"]
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT = yaml_config["azure_openai"]["embedding_deployment"]
    EMBEDDING_DIMENSIONS = yaml_config["azure_openai"]["embedding_dimensions"]

    # --- Reranker (Cohere rerank on Azure AI Foundry) ---
    RERANK_DEPLOYMENT = yaml_config["rerank"]["deployment"]
    AZURE_RERANK_API_KEY = os.getenv("AZURE_RERANK_API_KEY")
    AZURE_RERANK_ENDPOINT = os.getenv("AZURE_RERANK_ENDPOINT")

    # --- Azure Blob Storage (raw and cleaned containers) ---
    AZURE_STORAGE_ACCOUNT_URL = os.getenv("AZURE_STORAGE_ACCOUNT_URL")
    AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")  # optional key sign-in
    AZURE_STORAGE_RAW_CONTAINER = yaml_config["storage"]["raw_container"]
    AZURE_STORAGE_CLEANED_CONTAINER = yaml_config["storage"]["cleaned_container"]

    # --- Qdrant Cloud ---
    QDRANT_URL = os.getenv("QDRANT_URL")
    QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
    QDRANT_COLLECTION_NAME = yaml_config["qdrant"]["collection_name"]
    QDRANT_NOISY_COLLECTION_NAME = yaml_config["qdrant"]["noisy_collection_name"]

    # --- settings.yaml: logging ---
    LOG_FILE_PATH = yaml_config["logging"]["file_path"]
    LOG_FILE_MAX_BYTES = yaml_config["logging"]["file_max_megabytes"] * 1024 * 1024
    LOG_FILE_BACKUP_COUNT = yaml_config["logging"]["file_backup_count"]

    # --- Application Insights (optional: logs go there only when this is set) ---
    APPLICATION_INSIGHTS_CONNECTION_STRING = os.getenv("APPLICATION_INSIGHTS_CONNECTION_STRING")

    # --- LangSmith tracing (optional) ---
    LANGSMITH_TRACING = yaml_config["langsmith"]["tracing"]
    LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")
    LANGSMITH_ENDPOINT = os.getenv("LANGSMITH_ENDPOINT")
    LANGSMITH_AGENT_ID = yaml_config["langsmith"]["agent_id"]
    LANGSMITH_AGENT_ENVIRONMENT = yaml_config["langsmith"]["agent_environment"]

    # --- OpenRouter ---
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL")

    # --- settings.yaml: chunking ---
    CHUNK_SIZE = yaml_config["chunking"]["chunk_size"]
    CHUNK_OVERLAP = yaml_config["chunking"]["chunk_overlap"]

    # --- settings.yaml: retrieval ---
    TOP_K = yaml_config["retrieval"]["top_k"]
    RERANK_CANDIDATE_K = yaml_config["retrieval"]["rerank_candidate_k"]


settings = Settings()


def check_settings() -> None:
    """Stop early with a clear message if a required key or endpoint is missing from .env."""
    required = [
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_RERANK_ENDPOINT",
        "AZURE_RERANK_API_KEY",
        "AZURE_STORAGE_ACCOUNT_URL",
        "QDRANT_URL",
        "QDRANT_API_KEY",
    ]
    missing = [name for name in required if not getattr(settings, name)]
    if missing:
        raise SystemExit(f"Missing required settings in .env: {', '.join(missing)}")
