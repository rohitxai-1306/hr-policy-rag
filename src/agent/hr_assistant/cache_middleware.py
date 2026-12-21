"""Semantic cache middleware: a repeated question gets the saved answer, without searching or calling the model."""

import logging
import time
from collections import deque
from functools import lru_cache

import numpy as np
from langchain.agents.middleware import after_agent, before_agent
from langchain.messages import AIMessage

from src.agent.hr_assistant.guardrail_middleware import INPUT_BLOCKED_MESSAGE, OUTPUT_BLOCKED_MESSAGE
from src.core.config import settings
from src.ingestion.embedding.embedding import get_embeddings_model

logger = logging.getLogger(__name__)

# The saved answers. When it is full, the oldest one is dropped to make room.
saved = deque(maxlen=settings.SEMANTIC_CACHE_MAX_ENTRIES)


@lru_cache(maxsize=128)  # the same text is embedded once, even if lookup and store both ask for it
def embed(text: str) -> np.ndarray:
    """Turn a question into numbers that describe its meaning, scaled to length 1."""
    vector = np.array(get_embeddings_model().embed_query(text))
    return vector / np.linalg.norm(vector)


@before_agent(can_jump_to=["end"])
def cache_lookup(state, runtime):
    """If a very similar question was answered before, reply with that answer and stop."""
    questions = [message for message in state["messages"] if message.type == "human"]
    if len(questions) > 1:  # a follow-up depends on the conversation, so it is never cached
        return None

    vector = embed(questions[-1].text)
    too_old = time.monotonic() - settings.SEMANTIC_CACHE_TTL_SECONDS
    best_score, best_entry = 0.0, None
    for entry in saved:
        score = float(vector @ entry["vector"])  # 1.0 = same meaning, 0 = unrelated
        if entry["stored_at"] >= too_old and score > best_score:
            best_score, best_entry = score, entry

    if best_score < settings.SEMANTIC_CACHE_THRESHOLD:
        return None
    logger.info("Answered from the cache", extra={"event": "cache_hit", "score": round(best_score, 3)})
    runtime.stream_writer({"sources": best_entry["sources"]})  # the chat screens show them like after a real search
    return {
        "messages": [AIMessage(content=best_entry["answer"], additional_kwargs={"from_cache": True})],
        "jump_to": "end",
    }


@after_agent
def cache_store(state, runtime):
    """Save the final answer, but only a real, checked answer to a first question."""
    messages = state["messages"]
    questions = [message for message in messages if message.type == "human"]
    answer = messages[-1]
    sources = [passage for m in messages if m.type == "tool" for passage in (m.artifact or [])]

    if len(questions) != 1 or answer.additional_kwargs.get("from_cache"):
        return None  # a follow-up, or an answer that came from the cache already
    if not sources or answer.text in (INPUT_BLOCKED_MESSAGE, OUTPUT_BLOCKED_MESSAGE):
        return None  # a refusal, an error or a "not found" is never saved

    saved.append({"vector": embed(questions[0].text), "answer": answer.text, "sources": sources, "stored_at": time.monotonic()})
    return None
