"""Chat state of one visitor, kept in st.session_state: every chat, and which one is open.

Each chat has its own id. The id is also the agent's thread_id, so every chat has its own memory.
"""

import uuid

import streamlit as st

APP_TITLE = "HR policy assistant"


def new_chat_id() -> str:
    """Make an empty chat and return its id."""
    chat_id = uuid.uuid4().hex
    st.session_state.chats[chat_id] = []
    return chat_id


def init_state() -> None:
    """Set up the visitor's chats once."""
    st.session_state.setdefault("chats", {})  # chat id -> list of messages
    if "chat_id" not in st.session_state:
        st.session_state.chat_id = new_chat_id()


def current_messages() -> list[dict]:
    """The messages of the open chat."""
    return st.session_state.chats[st.session_state.chat_id]


def new_chat() -> None:
    """Start a new chat. An empty chat that is already open is reused."""
    if current_messages():
        st.session_state.chat_id = new_chat_id()


def open_chat(chat_id: str) -> None:
    """Switch to another chat (used as a button callback, so the run after it draws that chat)."""
    st.session_state.chat_id = chat_id


def delete_chat() -> None:
    """Forget the open chat and open a fresh one."""
    st.session_state.chats.pop(st.session_state.chat_id, None)
    st.session_state.chat_id = new_chat_id()


def chat_title(messages: list[dict]) -> str:
    """The first question, shortened, names the chat in the sidebar."""
    title = messages[0]["content"]
    return title if len(title) <= 38 else title[:36] + "..."


def session_stats() -> dict:
    """Numbers for the sidebar, counted over all chats of this visitor."""
    answers = [
        message
        for messages in st.session_state.chats.values()
        for message in messages
        if message["role"] == "assistant" and message.get("seconds") is not None
    ]
    usages = [answer.get("usage") or {} for answer in answers]
    return {
        "questions": len(answers),
        "from_cache": sum(1 for answer in answers if answer.get("from_cache")),
        "average_seconds": sum(answer["seconds"] for answer in answers) / len(answers) if answers else 0.0,
        "tokens": sum(usage.get("input_tokens", 0) + usage.get("output_tokens", 0) for usage in usages),
    }


def chat_as_text() -> str:
    """The open chat as plain text, for the download button."""
    lines = [f"{APP_TITLE} - conversation", ""]
    for message in current_messages():
        speaker = "You" if message["role"] == "user" else "Assistant"
        lines += [f"{speaker}: {message['content']}", ""]
    return "\n".join(lines)
