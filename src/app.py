"""Streamlit app: chat with the HR assistant in the browser.

Run from the project root:

    streamlit run src/app.py

The collection must already be filled: run python -m src.cli.ingest once first.
Logs go to logs/app.log only (the terminal stays quiet). Everything the CLI chat does is here
too: memory per conversation, a new conversation, the agent's debug steps, friendly errors.
The answer is shown as it is written, with live progress and the reasoning summary. If the safety check blocks
it, the text is swapped for a warning.
Under each answer: the policy passages it used (Sources) and thumbs up / down buttons.
"""

import sys
import time
import uuid
from pathlib import Path

# `streamlit run src/app.py` puts src/ on the path, not the project root. Add the root so the
# `from src...` imports used everywhere else in the project work here too.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from src.agent.hr_assistant.guardrail_middleware import INPUT_BLOCKED_MESSAGE, OUTPUT_BLOCKED_MESSAGE  # noqa: E402
from src.core.config import check_settings, settings  # noqa: E402
from src.service.retrieval.retrieval_pipeline import build_agent  # noqa: E402
from src.service.retrieval.streaming import stream_answer  # noqa: E402
from src.utils.exceptions import AppError  # noqa: E402
from src.utils.feedback import send_feedback  # noqa: E402
from src.utils.logging import configure_logging, configure_telemetry  # noqa: E402

APP_TITLE = "HR Policy Assistant"
EXAMPLE_QUESTIONS = [
    ("🏖️", "How many paid annual leave days do I get?"),
    ("📋", "What is the notice period during probation?"),
    ("🏠", "Can I work from home every day?"),
    ("🔁", "What happens to my leave during my notice period?"),
    ("👶", "How many weeks of maternity leave am I entitled to?"),
]
SAFETY_FEATURES = [
    "Answers only from the HR policy documents (no guessing)",
    "Remembers earlier questions in the same conversation",
    "Emails and card numbers you type are redacted before the model sees them",
    "Failed model and search calls are retried automatically",
    "Hard limits on model calls and searches per question",
    "Repeated identical questions are answered from a cache",
]

CSS = """
<style>
    .block-container {padding-top: 1.6rem; max-width: 880px;}
    .hero {
        background: linear-gradient(120deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%);
        border-radius: 18px; padding: 1.5rem 1.8rem; color: white; margin-bottom: 1.1rem;
        box-shadow: 0 8px 24px rgba(79, 70, 229, 0.25);
    }
    .hero h1 {margin: 0; font-size: 1.9rem; color: white;}
    .hero p {margin: .35rem 0 0 0; opacity: .92; font-size: 1rem;}
    .chip {
        display: inline-block; padding: .18rem .65rem; margin: .15rem .25rem .15rem 0;
        border-radius: 999px; font-size: .78rem; background: rgba(124, 58, 237, .12);
        color: #6d28d9; border: 1px solid rgba(124, 58, 237, .25);
    }
    .chip.ok {background: rgba(16, 185, 129, .12); color: #047857; border-color: rgba(16, 185, 129, .3);}
    .chip.off {background: rgba(107, 114, 128, .12); color: #4b5563; border-color: rgba(107, 114, 128, .3);}
    .stat {
        border-radius: 12px; padding: .6rem .8rem; text-align: center;
        background: rgba(124, 58, 237, .08); border: 1px solid rgba(124, 58, 237, .18);
    }
    .stat b {display: block; font-size: 1.3rem;}
    .stat span {font-size: .75rem; opacity: .75;}
    [data-testid="stChatMessage"] {border-radius: 14px; padding: .8rem 1rem;}
    .answer-meta {font-size: .76rem; opacity: .6; margin-top: .2rem;}
    div.stButton > button {border-radius: 12px; text-align: left; justify-content: flex-start;}
</style>
"""


@st.cache_resource(show_spinner="Setting up the assistant (happens once)...")
def get_agent(debug: bool):
    """Check settings, set up logging and build the agent. Cached: the agent is built once per debug setting."""
    check_settings()
    configure_logging(
        log_file_path=settings.LOG_FILE_PATH,
        log_file_max_bytes=settings.LOG_FILE_MAX_BYTES,
        log_file_backups=settings.LOG_FILE_BACKUP_COUNT,
        log_to_terminal=False,
    )
    configure_telemetry(settings.APPLICATION_INSIGHTS_CONNECTION_STRING)
    return build_agent(debug=debug)


def start_new_conversation() -> None:
    """Forget the conversation: a new thread_id gives the agent a fresh memory."""
    st.session_state.thread_id = uuid.uuid4().hex
    st.session_state.messages = []
    st.session_state.pending_question = None


def init_session() -> None:
    """Set the per-visitor state once."""
    if "thread_id" not in st.session_state:
        start_new_conversation()
    st.session_state.setdefault("seconds", [])
    st.session_state.setdefault("tokens", [])  # input + output tokens of each answer


def chat_as_text() -> str:
    """The conversation as plain text, for the download button."""
    lines = [f"{APP_TITLE} - conversation", ""]
    for message in st.session_state.messages:
        speaker = "You" if message["role"] == "user" else "Assistant"
        lines += [f"{speaker}: {message['content']}", ""]
    return "\n".join(lines)


def render_sidebar() -> bool:
    """Draw the sidebar. Returns the debug switch."""
    with st.sidebar:
        st.markdown("### 🤖 HR Assistant")
        if st.button("➕ New conversation", use_container_width=True, type="primary"):
            start_new_conversation()
            st.rerun()
        if st.session_state.messages:
            st.download_button(
                "⬇️ Download chat",
                chat_as_text(),
                file_name="hr-assistant-chat.txt",
                use_container_width=True,
            )

        questions = len([m for m in st.session_state.messages if m["role"] == "user"])
        average = sum(st.session_state.seconds) / len(st.session_state.seconds) if st.session_state.seconds else 0
        first, second, third = st.columns(3)
        first.markdown(f'<div class="stat"><b>{questions}</b><span>questions</span></div>', unsafe_allow_html=True)
        second.markdown(f'<div class="stat"><b>{average:.1f}s</b><span>avg answer</span></div>', unsafe_allow_html=True)
        third.markdown(
            f'<div class="stat"><b>{sum(st.session_state.tokens):,}</b><span>tokens</span></div>', unsafe_allow_html=True
        )

        st.divider()
        st.markdown("**How it answers**")
        st.markdown(
            f'<span class="chip">search top {settings.RERANK_CANDIDATE_K}</span>'
            f'<span class="chip">rerank keeps {settings.TOP_K}</span>'
            f'<span class="chip">{settings.RERANK_MODEL}</span>'
            f'<span class="chip">{settings.AZURE_OPENAI_CHAT_DEPLOYMENT}</span>'
            f'<span class="chip">{settings.QDRANT_COLLECTION_NAME}</span>',
            unsafe_allow_html=True,
        )
        tracing_on = bool(settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY)
        st.markdown(
            f'<span class="chip {"ok" if tracing_on else "off"}">'
            f'LangSmith tracing {"on" if tracing_on else "off"}</span>',
            unsafe_allow_html=True,
        )

        with st.expander("🛡️ Built-in safeguards"):
            for feature in SAFETY_FEATURES:
                st.markdown(f"- {feature}")
            if settings.GUARDRAIL_PROVIDER != "none":
                st.markdown("- Questions and answers are checked by Azure AI Content Safety")

        st.divider()
        debug = st.toggle(
            "Debug mode",
            value=False,
            help="Prints every agent step (model calls, searches) to the terminal running Streamlit. Rebuilds the agent.",
        )
        st.caption(f"Conversation id: `{st.session_state.thread_id[:8]}`")
    return debug


def render_welcome() -> None:
    """Shown before the first question: what to ask, with one-click examples."""
    st.markdown("##### Try one of these")
    for icon, question in EXAMPLE_QUESTIONS:
        if st.button(f"{icon}  {question}", key=f"example-{question}", use_container_width=True):
            st.session_state.pending_question = question
            st.rerun()


def format_meta(seconds: float, usage: dict, from_cache: bool = False) -> str:
    """The small line under an answer: how long it took and how many tokens it used."""
    meta = f"answered in {seconds:.1f}s"
    if from_cache:
        meta += " &middot; ⚡ from the cache (no search, no model call)"
    elif usage:
        meta += (
            f" &middot; {usage['input_tokens']:,} tokens in, {usage['output_tokens']:,} out"
            f" ({usage['reasoning_tokens']:,} reasoning)"
        )
    return meta


def render_how_it_answered(steps: list[str], reasoning: str) -> None:
    """A closed box under an answer: the steps the agent took and its reasoning summary."""
    if not steps and not reasoning:
        return
    with st.expander("🔎 How it answered"):
        for step in steps:
            st.markdown(f"- {step}")
        if reasoning:
            st.markdown("**Reasoning**")
            st.markdown(reasoning)


def render_sources(sources: list[dict]) -> None:
    """A closed box under an answer: the policy passages the assistant read, best match first."""
    if not sources:
        return
    with st.expander(f"📄 Sources ({len(sources)})"):
        for number, item in enumerate(sources, start=1):
            score = f" &middot; match {item['score']:.2f}" if item.get("score") is not None else ""
            st.markdown(f"**{number}. {item['source']}**{score}", unsafe_allow_html=True)
            st.markdown("> " + item["text"].strip().replace("\n", "\n> "))


def save_feedback(index: int, key: str) -> None:
    """Called when the user clicks a thumb: record it for the answer at this position."""
    rating = st.session_state[key]  # 1 = thumbs up, 0 = thumbs down, None = the thumb was clicked off
    if rating is None:
        return
    reached_langsmith = send_feedback(
        st.session_state.messages[index]["run_id"], thumbs_up=rating == 1, thread_id=st.session_state.thread_id
    )
    st.toast("Thanks for the feedback!" + (" It was added to the trace." if reached_langsmith else ""))


def render_feedback(index: int, message: dict) -> None:
    """Thumbs up / down under an answer. The key has the conversation id, so a new chat starts clean."""
    if not message.get("run_id"):
        return
    key = f"feedback-{st.session_state.thread_id}-{index}"
    st.feedback("thumbs", key=key, on_change=save_feedback, args=(index, key))


def render_history() -> None:
    """Draw the earlier messages of this conversation."""
    for index, message in enumerate(st.session_state.messages):
        avatar = "🧑" if message["role"] == "user" else "🤖"
        with st.chat_message(message["role"], avatar=avatar):
            if message.get("is_error"):
                st.error(message["content"])
            elif message.get("is_blocked"):
                st.warning(message["content"])
            else:
                st.markdown(message["content"])
            render_how_it_answered(message.get("steps", []), message.get("reasoning", ""))
            render_sources(message.get("sources", []))
            if message.get("seconds") is not None:
                meta = format_meta(message["seconds"], message.get("usage", {}), message.get("from_cache", False))
                st.markdown(f'<div class="answer-meta">{meta}</div>', unsafe_allow_html=True)
            render_feedback(index, message)


def answer_question(agent, question: str) -> None:
    """Ask the agent and show the answer as it is written. A blocked question or answer becomes a warning."""
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="🤖"):
        started = time.perf_counter()
        status = st.status("Working on it...", expanded=True)  # the progress lines appear inside this box
        reasoning_box = status.empty()  # the reasoning summary grows here
        answer_box = st.empty()  # the answer grows here
        steps, sources, reasoning, answer, usage, run_id = [], [], "", "", {}, ""
        from_cache = False

        try:
            for event in stream_answer(agent, question, st.session_state.thread_id):
                if event.kind == "progress":
                    steps.append(event.text)
                    status.write(event.text)
                elif event.kind == "reasoning":
                    reasoning += event.text
                    reasoning_box.markdown(reasoning)
                elif event.kind == "sources":
                    sources.extend(item for item in event.sources if item not in sources)  # one search can repeat another
                elif event.kind == "token":
                    answer += event.text
                    answer_box.markdown(answer)
                elif event.kind == "cached":
                    from_cache = True
                elif event.kind == "replace":  # the safety check blocked the answer: swap the text
                    answer = event.text
                else:
                    usage, run_id = event.usage, event.run_id
            seconds = time.perf_counter() - started
            if answer == INPUT_BLOCKED_MESSAGE:
                # The agent forgot this question, so keep it out of the saved chat too.
                st.session_state.messages.pop()
                st.session_state.notice = answer  # shown once after the page redraws
                return
            blocked = answer == OUTPUT_BLOCKED_MESSAGE
            label = "Blocked" if blocked else "Answered from the cache" if from_cache else "Done"
            status.update(label=label, state="error" if blocked else "complete", expanded=False)
            if blocked:
                answer_box.warning(answer)
            else:
                answer_box.markdown(answer)
            st.markdown(f'<div class="answer-meta">{format_meta(seconds, usage, from_cache)}</div>', unsafe_allow_html=True)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "is_blocked": blocked,
                    "from_cache": from_cache,
                    "seconds": seconds,
                    "steps": steps,
                    "reasoning": reasoning,
                    "sources": sources,
                    "usage": usage,
                    "run_id": run_id,
                }
            )
            st.session_state.seconds.append(seconds)
            st.session_state.tokens.append(usage["input_tokens"] + usage["output_tokens"])
        except AppError as error:
            status.update(label="Failed", state="error", expanded=False)
            message = f"Sorry, something went wrong ({error}). Please try again."
            st.error(message)
            st.session_state.messages.append({"role": "assistant", "content": message, "is_error": True})


def main() -> None:
    """Draw the page and handle one question per run."""
    st.set_page_config(page_title=APP_TITLE, page_icon="🤖", layout="centered")
    st.markdown(CSS, unsafe_allow_html=True)
    init_session()
    debug = render_sidebar()

    st.markdown(
        f'<div class="hero"><h1>🤖 {APP_TITLE}</h1>'
        "<p>Ask anything about company HR policy: leave, work from home, notice period, maternity and more.</p></div>",
        unsafe_allow_html=True,
    )

    try:
        agent = get_agent(debug)
    except SystemExit as error:  # check_settings() lists the missing settings
        st.error(f"Settings are missing: {error}")
        st.stop()
    except AppError as error:
        st.error(f"Could not start the assistant: {error}. Has `python -m src.cli.ingest` been run?")
        st.stop()

    render_history()
    notice = st.session_state.pop("notice", None)
    if notice:
        with st.chat_message("assistant", avatar="🤖"):
            st.warning(notice)
    if not st.session_state.messages and not notice:
        render_welcome()

    typed = st.chat_input("Ask a question about HR policy...")
    question = typed or st.session_state.pending_question
    st.session_state.pending_question = None
    if question:
        answer_question(agent, question)
        st.rerun()  # redraw so the sidebar counters include this question


main()
