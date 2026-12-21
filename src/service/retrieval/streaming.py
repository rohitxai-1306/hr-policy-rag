"""Streaming: ask the agent a question and get the answer piece by piece.

    question -> agent -> StreamEvent, StreamEvent, ...

Same agent and same memory as ask() in retrieval_pipeline.py. Only the way the answer comes back
is different: instead of waiting for the whole answer, the chat screens (the Streamlit app and
the terminal chat) show each event as it arrives. There are seven kinds:

    progress   a step the agent is on, for example "Searching the policy documents..."
    reasoning  a piece of the model's reasoning summary (only when reasoning.enabled in settings.yaml)
    token      a piece of the answer text, as the model writes it
    cached     sent only when the answer came from the semantic cache (no search, no model call)
    replace    sent only if the safety check changed the answer: the text that must be shown instead
    sources    the policy passages the search tool used (file name, text, match score)
    usage      once, at the end: the tokens the whole question used (reasoning tokens included),
               and the run_id of the question, which feedback is attached to
"""

import logging
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field

from src.utils.exceptions import AgentError, InvalidInputError

logger = logging.getLogger(__name__)


@dataclass
class StreamEvent:
    """One piece of a streamed answer."""

    kind: str  # "progress", "reasoning", "token", "cached", "replace", "sources" or "usage"
    text: str = ""
    usage: dict = field(default_factory=dict)  # filled only when kind is "usage"
    sources: list[dict] = field(default_factory=list)  # filled only when kind is "sources"
    run_id: str = ""  # filled only when kind is "usage"


def add_usage(total: dict, usage_metadata: dict) -> None:
    """Add the token counts of one model call to the running total of the question."""
    total["input_tokens"] += usage_metadata.get("input_tokens", 0)
    total["output_tokens"] += usage_metadata.get("output_tokens", 0)
    output_details = usage_metadata.get("output_token_details") or {}
    total["reasoning_tokens"] += output_details.get("reasoning", 0)


def read_step(update: dict) -> Iterator[StreamEvent]:
    """When the model decides to call a tool, say what it is looking for."""
    model_step = update.get("model")
    if not isinstance(model_step, dict):  # the middleware steps are not interesting here
        return
    for message in model_step.get("messages", []):
        for tool_call in getattr(message, "tool_calls", []):
            yield StreamEvent("progress", text=f"Looking up: {tool_call['args'].get('question', '')}")


def stream_answer(agent, question: str, thread_id: str = "default-session") -> Iterator[StreamEvent]:
    """Ask one question and yield its events as they happen.

    The same thread_id remembers earlier turns, like ask(). Raises InvalidInputError for an empty
    question and AgentError if the agent fails (possibly part-way through the stream).

    The answer text is streamed as the model writes it. The safety check runs after that, so if it
    blocks the answer, a "replace" event follows with the refusal and the screen swaps the text. When
    the model wrote nothing (a cached answer, or a blocked question) the final text is sent as one token.
    """
    if not question.strip():
        raise InvalidInputError("the question must not be empty")

    tokens_used = {"input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0}
    run_id = str(uuid.uuid4())  # names this question's trace in LangSmith, so feedback can find it
    final_state = {}  # the agent's state after the last step: its last message is the checked answer
    shown = ""  # the answer text already sent to the screen
    try:
        for chunk in agent.stream(
            {"messages": [{"role": "user", "content": question}]},
            config={"configurable": {"thread_id": thread_id}, "run_id": run_id},
            stream_mode=["messages", "updates", "custom", "values"],
            version="v2",
        ):
            if chunk["type"] == "custom":  # sent by the search tool: a progress line or the passages it used
                if isinstance(chunk["data"], dict):
                    yield StreamEvent("sources", sources=chunk["data"]["sources"])
                else:
                    yield StreamEvent("progress", text=str(chunk["data"]))

            elif chunk["type"] == "updates":  # one finished agent step
                yield from read_step(chunk["data"])

            elif chunk["type"] == "values":  # the whole state; the last one holds the final answer
                final_state = chunk["data"]

            elif chunk["type"] == "messages":  # a piece of a model reply
                piece, metadata = chunk["data"]
                if metadata.get("langgraph_node") != "model":  # tool results also arrive here
                    continue
                if piece.usage_metadata:
                    add_usage(tokens_used, piece.usage_metadata)
                for block in piece.content_blocks:
                    if block["type"] == "text" and block["text"]:
                        shown += block["text"]
                        yield StreamEvent("token", text=block["text"])
                    elif block["type"] == "reasoning" and block.get("reasoning"):
                        yield StreamEvent("reasoning", text=block["reasoning"])
    except Exception as error:  # the agent, its middleware and the model raise many kinds of errors
        logger.error("The agent could not stream an answer", extra={"event": "stream_failed", "thread_id": thread_id})
        raise AgentError("the agent could not answer the question") from error

    final_message = final_state["messages"][-1]
    checked_answer = final_message.text
    if final_message.additional_kwargs.get("from_cache"):  # set by the cache middleware
        yield StreamEvent("cached")
    if not shown:  # a cached answer or a blocked question: the model wrote nothing
        yield StreamEvent("token", text=checked_answer)
    elif checked_answer != shown:  # the safety check replaced the answer
        yield StreamEvent("replace", text=checked_answer)
    logger.info("Streamed an answer", extra={"event": "answer_streamed", "thread_id": thread_id, **tokens_used})
    yield StreamEvent("usage", usage=tokens_used, run_id=run_id)
