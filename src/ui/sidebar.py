"""The sidebar: chats, this session's numbers, the safeguards in use, the models, and settings."""

import streamlit as st

from src.agent.hr_assistant.cache_middleware import saved
from src.core.config import settings
from src.ui.state import chat_as_text, chat_title, delete_chat, new_chat, open_chat, session_stats


def clear_saved_answers() -> None:
    """Forget every saved answer, for example after the policy documents changed."""
    saved.clear()
    st.toast("Saved answers cleared.")


def render_chats() -> None:
    """New chat button, the list of earlier chats, and download / delete for the open one."""
    st.button("New chat", icon=":material/edit_square:", type="primary", width="stretch", on_click=new_chat)

    chats = {chat_id: messages for chat_id, messages in st.session_state.chats.items() if messages}
    if chats:
        st.caption("Recent chats")
        with st.container(gap=None):
            for chat_id, messages in reversed(chats.items()):
                title = chat_title(messages)
                is_open = chat_id == st.session_state.chat_id
                st.button(
                    f"**{title}**" if is_open else title,
                    type="tertiary",
                    wrap=False,
                    key=f"chat-{chat_id}",
                    on_click=open_chat,
                    args=(chat_id,),
                )
    if st.session_state.chats[st.session_state.chat_id]:
        with st.container(horizontal=True):
            st.download_button(
                "Download",
                chat_as_text(),
                file_name="hr-assistant-chat.txt",
                icon=":material/download:",
                type="tertiary",
            )
            st.button("Delete", icon=":material/delete:", type="tertiary", on_click=delete_chat)


def render_session() -> None:
    """Four numbers about this visitor's questions."""
    stats = session_stats()
    with st.expander("This session", icon=":material/monitoring:", expanded=True):
        left, right = st.columns(2)
        left.metric("Questions", stats["questions"], border=True)
        right.metric("Cached", stats["from_cache"], border=True)
        left.metric("Avg time", f"{stats['average_seconds']:.1f}s", border=True)
        right.metric("Tokens", f"{stats['tokens']:,}", border=True)


def render_safeguards() -> None:
    """What protects the answers, read from the settings so it is always true."""
    checked = settings.GUARDRAIL_PROVIDER == "azure_content_safety"
    tracing = bool(settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY)
    with st.expander("Safeguards", icon=":material/shield:"):
        st.markdown(
            f"- :material/menu_book: HR policy documents only ({len(settings.HR_POLICY_CATEGORIES)} categories)\n"
            f"- :material/verified_user: Azure Content Safety {':green-badge[on]' if checked else ':gray-badge[off]'}\n"
            f"- :material/security: Attack check over your last {settings.GUARDRAIL_HISTORY_TURNS} questions\n"
            f"- :material/visibility_off: Emails and card numbers hidden\n"
            f"- :material/bolt: Saved answers ({settings.SEMANTIC_CACHE_THRESHOLD}, {settings.SEMANTIC_CACHE_TTL_SECONDS // 60} min)\n"
            f"- :material/autorenew: {settings.LLM_MAX_RETRIES} retries, then backup model\n"
            f"- :material/speed: Call limits per question\n"
            f"- :material/forum: Memory within a chat\n"
            f"- :material/timeline: LangSmith tracing {':green-badge[on]' if tracing else ':gray-badge[off]'}"
        )


def render_models() -> None:
    """The models and data behind the answers."""
    with st.expander("Models and data", icon=":material/hub:"):
        st.markdown(
            f"- **Chat model:** {settings.AZURE_OPENAI_CHAT_DEPLOYMENT}\n"
            f"- **Backup model:** {settings.LLM_FALLBACK_MODEL}\n"
            f"- **Embeddings:** {settings.AZURE_OPENAI_EMBEDDING_DEPLOYMENT}\n"
            f"- **Reranker:** {settings.RERANK_MODEL}\n"
            f"- **Search:** top {settings.RERANK_CANDIDATE_K}, rerank keeps {settings.TOP_K}\n"
            f"- **Collection:** {settings.QDRANT_COLLECTION_NAME}"
        )


def render_settings() -> tuple[bool, bool]:
    """Switches for this visitor. Returns (debug, show_reasoning)."""
    with st.expander("Settings", icon=":material/tune:"):
        show_reasoning = st.toggle(
            "Show reasoning summary",
            value=True,
            key="show_reasoning",
            help="Show the model's short reasoning summary inside 'How it answered'.",
        )
        debug = st.toggle(
            "Debug mode",
            value=False,
            key="debug",
            help="Prints every agent step to the terminal that runs Streamlit. Rebuilds the agent.",
        )
        st.caption(f"{len(saved)} saved answers")
        st.button(
            "Clear saved answers",
            icon=":material/delete_sweep:",
            on_click=clear_saved_answers,
            width="stretch",
            help="Use this after the policy documents change, so old answers are not shown again.",
        )
    return debug, show_reasoning


def render_sidebar() -> tuple[bool, bool]:
    """Draw the whole sidebar. Returns (debug, show_reasoning)."""
    with st.sidebar:
        st.markdown("### :material/support_agent: HR assistant")
        render_chats()
        render_session()
        render_safeguards()
        render_models()
        debug, show_reasoning = render_settings()
        st.caption(f"Chat id `{st.session_state.chat_id[:8]}`")
    return debug, show_reasoning
