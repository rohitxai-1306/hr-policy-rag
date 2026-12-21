"""The assistant's message while an answer is being produced, the way Claude and ChatGPT show it.

    :shimmer[Thinking]            a compact toggle, open while the agent works. Inside, one step each for the
      |- Reasoning                  model's reasoning summary (it grows as it is written) and the search lines.
      '- Searching the policies
    Thought for 12 seconds        the toggle closes and gets this label as soon as the first answer text arrives.
    The answer ...▍               the answer is typed out below it, with a cursor.
"""

import time

import streamlit as st

CURSOR = " ▍"


def thought_label(seconds: float) -> str:
    """'Thought for 1 second' / 'Thought for 12 seconds'."""
    rounded = max(1, round(seconds))
    return f"Thought for {rounded} second{'s' if rounded != 1 else ''}"


class LiveAnswer:
    """Draws one answer as it arrives. The app feeds it the stream events; it keeps what was shown."""

    def __init__(self, show_reasoning: bool):
        self.started = time.perf_counter()
        self.show_reasoning = show_reasoning
        self.thinking = st.status(":shimmer[Thinking]", type="compact", expanded=True)
        self.answer_box = st.empty()
        self.steps: list[str] = []  # the progress lines, kept for the saved message
        self.reasoning = ""
        self.answer = ""
        self.thought_seconds: float | None = None  # set when the thinking part ends
        self.from_cache = False
        self._reasoning_step = None
        self._reasoning_box = None
        self._search_step = None

    def progress(self, text: str) -> None:
        """A line from the search: it goes into the 'Searching the policies' step."""
        self.steps.append(text)
        if self._search_step is None:
            self._search_step = self.thinking.status("Searching the policies", type="step", expanded=True)
        self._search_step.markdown(f"- {text}")

    def add_reasoning(self, text: str) -> None:
        """A piece of the reasoning summary: it grows inside the 'Reasoning' step."""
        self.reasoning += text
        if not self.show_reasoning:
            return
        if self._reasoning_step is None:
            self._reasoning_step = self.thinking.status("Reasoning", type="step", expanded=True)
            self._reasoning_box = self._reasoning_step.empty()
        self._reasoning_box.markdown(self.reasoning)

    def mark_cached(self) -> None:
        """The answer is a saved one: there was nothing to think about."""
        self.from_cache = True

    def end_thinking(self) -> None:
        """Close the toggle and give it its final label. Safe to call more than once."""
        if self.thought_seconds is not None:
            return
        self.thought_seconds = time.perf_counter() - self.started
        for step in (self._reasoning_step, self._search_step):
            if step is not None:
                step.update(state="complete")
        if self.from_cache:
            label = "Found a saved answer"
        elif not self.steps and not self.reasoning:
            label = "Checked the question"
        else:
            label = thought_label(self.thought_seconds)
        self.thinking.update(label=label, state="complete", expanded=False)

    def add_text(self, text: str) -> None:
        """A piece of the answer: the toggle closes, the text is typed out with a cursor."""
        self.end_thinking()
        self.answer += text
        self.answer_box.markdown(self.answer + CURSOR)

    def replace_text(self, text: str) -> None:
        """The safety check changed the answer: this is the text to show at the end."""
        self.answer = text

    def finish(self, blocked: bool) -> None:
        """Show the final answer without the cursor. A blocked answer is a warning."""
        self.end_thinking()
        if blocked:
            self.thinking.update(label="Blocked by the safety check", state="error", expanded=False)
            self.answer_box.warning(self.answer, icon=":material/shield:")
        else:
            self.answer_box.markdown(self.answer)

    def fail(self) -> None:
        """The agent failed part-way."""
        self.thinking.update(label="Failed", state="error", expanded=False)
