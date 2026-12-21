"""Draw one chat message: the answer, how it was found, its sources, timing and thumbs up / down."""

import streamlit as st

from src.ui.live import thought_label
from src.utils.feedback import send_feedback


def meta_line(message: dict) -> str:
    """The small line under an answer: how long it took and how many tokens it used."""
    text = f"Answered in {message['seconds']:.1f}s"
    usage = message.get("usage") or {}
    if message.get("from_cache"):
        text += " · saved answer, no search and no model call"
    elif usage:
        text += (
            f" · {usage['input_tokens']:,} tokens in, {usage['output_tokens']:,} out"
            f" ({usage['reasoning_tokens']:,} reasoning)"
        )
    return text


def render_steps(message: dict, show_reasoning: bool) -> None:
    """The collapsed 'Thought for N seconds' toggle: the reasoning summary and the search lines, as steps."""
    steps = message.get("steps", [])
    reasoning = message.get("reasoning", "") if show_reasoning else ""
    if not steps and not reasoning:
        return
    seconds = message.get("thought_seconds")
    with st.status(thought_label(seconds) if seconds is not None else "How it answered", type="compact", state="complete"):
        if reasoning:
            with st.status("Reasoning", type="step", state="complete"):
                st.markdown(reasoning)
        if steps:
            with st.status("Searching the policies", type="step", state="complete"):
                for step in steps:
                    st.markdown(f"- {step}")


def render_sources(sources: list[dict]) -> None:
    """A closed box with the policy passages the answer is based on, best match first."""
    if not sources:
        return
    with st.expander(f"Sources ({len(sources)})", icon=":material/description:"):
        for number, item in enumerate(sources, start=1):
            with st.container(border=True):
                score = f"  :gray-badge[match {item['score']:.2f}]" if item.get("score") is not None else ""
                st.markdown(f"**{number}. {item['source']}**{score}")
                st.markdown("> " + item["text"].strip().replace("\n", "\n> "))


def render_badges(message: dict) -> None:
    """Small labels under the answer: it came from the cache, or the safety check blocked it."""
    if not (message.get("from_cache") or message.get("is_blocked")):
        return
    with st.container(horizontal=True):
        if message.get("from_cache"):
            st.badge("From cache", icon=":material/bolt:", color="green", help="A saved answer to a very similar question")
        if message.get("is_blocked"):
            st.badge("Blocked by safety check", icon=":material/shield:", color="red")


def save_feedback(run_id: str, key: str, chat_id: str) -> None:
    """Called when a thumb is clicked: record it against the answer's trace."""
    rating = st.session_state[key]  # 1 = thumbs up, 0 = thumbs down, None = the thumb was clicked off
    if rating is None:
        return
    reached_langsmith = send_feedback(run_id, thumbs_up=rating == 1, thread_id=chat_id)
    st.toast("Thanks for the feedback!" + (" It was added to the trace." if reached_langsmith else ""))


def render_feedback(message: dict, chat_id: str) -> None:
    """Thumbs up / down. The key holds the message id, so each answer keeps its own rating."""
    if not message.get("run_id"):
        return
    key = f"feedback-{message['id']}"
    st.feedback("thumbs", key=key, on_change=save_feedback, args=(message["run_id"], key, chat_id), persist_state="session")


def render_message(message: dict, chat_id: str, show_reasoning: bool) -> None:
    """Draw one saved message of the chat."""
    if message["role"] == "user":
        with st.chat_message("user"):
            st.markdown(message["content"])
        return

    with st.chat_message("assistant"):
        render_steps(message, show_reasoning)
        if message.get("is_error"):
            st.error(message["content"])
        elif message.get("is_blocked"):
            st.warning(message["content"])
        else:
            st.markdown(message["content"])
        render_badges(message)
        render_sources(message.get("sources", []))
        if message.get("seconds") is not None:
            st.caption(meta_line(message))
        render_feedback(message, chat_id)
