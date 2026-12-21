"""Guardrails: check the user's question and the model's answer with Azure AI Content Safety.

check_input(question)  -> is the question safe to send to the model?
check_output(answer)   -> is the answer safe to show to the user?

Both return (allowed, reason). allowed is True or False; reason is a short text for the logs.
"""

import logging

from azure.ai.contentsafety import ContentSafetyClient
from azure.ai.contentsafety.models import AnalyzeTextOptions, ShieldPromptOptions
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from langsmith import traceable

from src.core.config import settings

logger = logging.getLogger(__name__)


def get_client() -> ContentSafetyClient:
    """Connect to Azure Content Safety with the key from .env (or your Azure login if there is no key)."""
    if settings.CONTENT_SAFETY_KEY:
        credential = AzureKeyCredential(settings.CONTENT_SAFETY_KEY)
    else:
        credential = DefaultAzureCredential()
    return ContentSafetyClient(
        settings.CONTENT_SAFETY_ENDPOINT,
        credential,
        api_version=settings.CONTENT_SAFETY_API_VERSION,
    )


def find_harm(text: str) -> str | None:
    """Ask Azure about hate, sexual, violence and self-harm. Return the category that is too high, or None."""
    result = get_client().analyze_text(AnalyzeTextOptions(text=text[:10000]))  # Azure accepts 10,000 characters
    for item in result.categories_analysis:
        if item.severity >= settings.GUARDRAIL_HARM_SEVERITY_BLOCK_AT:
            return str(item.category)
    return None


def azure_failed(error: Exception, fail_open: bool) -> tuple[bool, str]:
    """Azure could not be reached. Allow the text or block it, as set in settings.yaml."""
    logger.error("Content Safety check failed", extra={"event": "guardrail_failed", "error": type(error).__name__})
    return fail_open, "safety check unavailable"


@traceable(name="guardrail_check_input")
def check_input(question: str, previous_questions: list[str] | None = None) -> tuple[bool, str]:
    """Check a question before it goes to the model."""
    if settings.GUARDRAIL_PROVIDER == "none":
        return True, "guardrail is off"

    # Azure checks up to 5 earlier questions as well, in case an attack is spread over several turns.
    turns = min(settings.GUARDRAIL_HISTORY_TURNS, 5)
    earlier = [text[:2000] for text in (previous_questions or [])[-turns:]] if turns else []

    try:
        shield = get_client().shield_prompt(ShieldPromptOptions(user_prompt=question[:10000], documents=earlier))
        if shield.user_prompt_analysis.attack_detected:
            return False, "attack in the question"
        if any(doc.attack_detected for doc in shield.documents_analysis or []):
            return False, "attack in an earlier question"
        harm = find_harm(question)
    except Exception as error:  # no connection, wrong key, quota
        return azure_failed(error, settings.GUARDRAIL_FAIL_OPEN_INPUT)

    if harm:
        return False, f"harmful content: {harm}"
    return True, "ok"


@traceable(name="guardrail_check_output")
def check_output(answer: str) -> tuple[bool, str]:
    """Check an answer before the user sees it."""
    if settings.GUARDRAIL_PROVIDER == "none":
        return True, "guardrail is off"

    try:
        harm = find_harm(answer)
    except Exception as error:
        return azure_failed(error, settings.GUARDRAIL_FAIL_OPEN_OUTPUT)

    if harm:
        return False, f"harmful content: {harm}"
    return True, "ok"
