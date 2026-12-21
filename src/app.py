"""Streamlit app: chat with the HR assistant in the browser.

Run from the project root:

    streamlit run src/app.py

The collection must already be filled: run python -m src.cli.ingest once first.
Logs go to logs/app.log only (the terminal stays quiet).

The page: chats and numbers in the sidebar, the conversation in the middle. The answer is shown as it is
written, with live progress and the reasoning summary. A repeated question is answered from the cache and
labelled. If the safety check blocks a question or an answer, it is shown as a warning. Under each answer:
how it was found, its sources, the timing, and thumbs up / down. The screens live in src/ui/.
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
from src.ui.messages import render_message  # noqa: E402
from src.ui.sidebar import render_sidebar  # noqa: E402
from src.ui.state import APP_TITLE, current_messages, init_state  # noqa: E402
from src.utils.exceptions import AppError  # noqa: E402
from src.utils.logging import configure_logging, configure_telemetry  # noqa: E402

EXAMPLE_QUESTIONS = {
    ":blue[:material/beach_access:] Annual leave days": "How many paid annual leave days do I get?",
    ":green[:material/work_history:] Probation notice period": "What is the notice period during probation?",
    ":orange[:material/home_work:] Work from home": "Can I work from home every day?",
    ":violet[:material/event_busy:] Leave in notice period": "What happens to my leave during my notice period?",
    ":red[:material/child_care:] Maternity leave": "How many weeks of maternity leave am I entitled to?",
}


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


def render_welcome(chat_id: str) -> str | None:
    """Shown in an empty chat: what the assistant can do, and one-click questions. Returns a picked question."""
    with st.container(border=True):
        st.markdown("**Ask about company HR policy.** Answers come only from the policy documents, with sources.")
        st.caption("Topics: " + ", ".join(settings.HR_POLICY_CATEGORIES))
    picked = st.pills("Try asking", list(EXAMPLE_QUESTIONS), key=f"suggest-{chat_id}", label_visibility="collapsed")
    return EXAMPLE_QUESTIONS[picked] if picked else None


def answer_question(agent, question: str, chat_id: str, show_reasoning: bool) -> None:
    """Ask the agent and show the answer as it is written. A blocked question or answer becomes a warning."""
    messages = current_messages()
    messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        started = time.perf_counter()
        status = st.status(":shimmer[Working on it]", type="compact", expanded=True)  # progress lines appear here
        reasoning_box = status.empty()  # the reasoning summary grows here
        answer_box = st.empty()  # the answer grows here
        steps, sources, reasoning, answer, usage, run_id = [], [], "", "", {}, ""
        from_cache = False

        try:
            for event in stream_answer(agent, question, chat_id):
                if event.kind == "progress":
                    steps.append(event.text)
                    status.write(f"- {event.text}")
                elif event.kind == "reasoning":
                    reasoning += event.text
                    if show_reasoning:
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
                messages.pop()
                st.session_state.notice = answer  # shown once after the page redraws
                return
            blocked = answer == OUTPUT_BLOCKED_MESSAGE
            label = "Blocked by the safety check" if blocked else "Found a saved answer" if from_cache else "How it answered"
            status.update(label=label, state="error" if blocked else "complete", expanded=False)
            if blocked:
                answer_box.warning(answer)
            else:
                answer_box.markdown(answer)
            messages.append(
                {
                    "id": uuid.uuid4().hex,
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
        except AppError as error:
            status.update(label="Failed", state="error", expanded=False)
            message = f"Sorry, something went wrong ({error}). Please try again."
            st.error(message)
            messages.append({"id": uuid.uuid4().hex, "role": "assistant", "content": message, "is_error": True})


def main() -> None:
    """Draw the page and handle one question per run."""
    st.set_page_config(page_title=APP_TITLE, page_icon=":material/support_agent:", layout="centered")
    init_state()
    debug, show_reasoning = render_sidebar()

    st.title(APP_TITLE, icon=":material/support_agent:")
    st.caption("Leave, work from home, notice period, maternity and more, answered from your company's HR policies.")

    try:
        agent = get_agent(debug)
    except SystemExit as error:  # check_settings() lists the missing settings
        st.error(f"Settings are missing: {error}", icon=":material/settings:")
        st.stop()
    except AppError as error:
        st.error(f"Could not start the assistant: {error}. Has `python -m src.cli.ingest` been run?")
        st.stop()

    chat_id = st.session_state.chat_id
    messages = current_messages()
    for message in messages:
        render_message(message, chat_id, show_reasoning)

    notice = st.session_state.pop("notice", None)  # a blocked question: shown once, not kept in the chat
    if notice:
        with st.chat_message("assistant"):
            st.warning(notice, icon=":material/shield:")

    prompt = st.chat_input("Ask about leave, notice period, work from home...", submit_mode="disable")
    welcome = st.empty()  # holds the welcome screen, so it can be removed before the first answer appears
    if not messages and not notice and not prompt:
        with welcome.container():
            prompt = render_welcome(chat_id)

    if prompt:
        welcome.empty()
        answer_question(agent, prompt, chat_id, show_reasoning)
        st.rerun()  # redraw so the sidebar numbers and chat list include this question


main()
