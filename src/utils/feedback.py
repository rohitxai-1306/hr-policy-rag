"""Feedback: record a thumbs up or down on an answer.

The score is always written to the app log. When LangSmith tracing is on, it is also attached to
the trace of that answer (by run_id), so you can filter the bad answers in LangSmith and read
their searches, passages and replies.

Never put the question or the answer text in the log. Never raises: a lost thumb must not break
the chat.
"""

import logging

from langsmith import Client

from src.core.config import settings

logger = logging.getLogger(__name__)

# The name of the score in LangSmith.
FEEDBACK_KEY = "user_rating"


def send_feedback(run_id: str, thumbs_up: bool, thread_id: str) -> bool:
    """Record the rating. Returns True when it also reached LangSmith."""
    logger.info(
        "Got feedback on an answer",
        extra={"event": "feedback_given", "run_id_answer": run_id, "thread_id": thread_id, "thumbs_up": thumbs_up},
    )
    if not (settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY):
        return False

    try:
        Client().create_feedback(run_id=run_id, key=FEEDBACK_KEY, score=1 if thumbs_up else 0)
    except Exception:  # network and LangSmith errors: the app log above still has the rating
        logger.warning("Could not send feedback to LangSmith", extra={"event": "feedback_langsmith_failed"})
        return False
    return True
