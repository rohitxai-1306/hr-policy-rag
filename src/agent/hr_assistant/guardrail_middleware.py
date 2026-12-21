"""Guardrail middleware: the safety checks, run inside the agent.

  screen_question  runs before the agent starts. A blocked question gets a refusal and is
                   removed from the conversation memory, so it never reaches the model.
  screen_answer    runs on the final answer. A blocked answer is replaced by a refusal,
                   in memory too, so the next turn does not see it.

The checks themselves are in src/gateway/guardrails.py (Azure AI Content Safety).
"""

from langchain.agents.middleware import after_agent, before_agent
from langchain.messages import AIMessage, RemoveMessage

from src.gateway.guardrails import check_input, check_output

INPUT_BLOCKED_MESSAGE = "I can't process that request. It was flagged by the safety check."
OUTPUT_BLOCKED_MESSAGE = "I can't share that answer. It was flagged by the safety check."


@before_agent(can_jump_to=["end"])
def screen_question(state, runtime):
    """Check the new question, and the earlier ones, before the agent does anything."""
    *earlier, question = [message for message in state["messages"] if message.type == "human"]
    allowed, reason = check_input(question.text, [message.text for message in earlier])
    if allowed:
        return None
    return {
        "messages": [RemoveMessage(id=question.id), AIMessage(content=INPUT_BLOCKED_MESSAGE)],  # forget the question
        "jump_to": "end",
    }


@after_agent
def screen_answer(state, runtime):
    """Check the final answer. A blocked answer is swapped for the refusal."""
    answer = state["messages"][-1]
    if answer.text == INPUT_BLOCKED_MESSAGE:  # already a refusal
        return None
    allowed, reason = check_output(answer.text)
    if allowed:
        return None
    return {"messages": [AIMessage(id=answer.id, content=OUTPUT_BLOCKED_MESSAGE)]}  # same id replaces the answer
