# 08. The agent

## What it is

- The agent is a chat model that can call one tool, built with LangChain's `create_agent`.
- The tool is `search_hr_policy`.
- The system prompt tells it to search first, answer only from the results and name the file.

## Middleware, in the order it is listed

| Step | What it does |
| --- | --- |
| `screen_question` | Blocks attacks and harmful questions. |
| `cache_lookup` | Replies with a saved answer. |
| `cache_store` | Saves a checked answer. |
| `screen_answer` | Replaces a harmful answer. |
| `ModelRefusalMiddleware` | Turns a model refusal into an error. |
| `PIIMiddleware` (twice) | Redacts emails and card numbers. |
| `ModelRetryMiddleware` | Retries a failed model call. |
| `ModelCallLimitMiddleware` | Allows 6 model calls per question. |
| `ToolErrorMiddleware` | Gives the model a plain message when the search fails. |
| `ToolRetryMiddleware` | Retries a failed search. |
| `ToolCallLimitMiddleware` | Allows 3 searches per question. |

- After-agent steps run in reverse order, so the answer is checked before it is saved.
- Redaction happens before the model call, so the safety check and the cache still see the original text.

## Memory

- Each chat has its own ID, and the agent remembers that chat.
- Memory is kept in the app's process (`InMemorySaver`), so a restart clears it.
- LangGraph Studio keeps its own memory.

## Semantic cache

- Only the first question of a chat is looked up or saved.
- A match needs a similarity of 0.93 or more.
- An answer is kept for 1 hour, and at most 500 answers are kept.
- Refusals, blocked answers and "not found" results are not saved.
- A reworded question often scores below 0.93, so it is answered fresh.
- All users of one running app share the cache.

## Streaming

- The screens receive seven events: `progress`, `reasoning`, `token`, `cached`, `replace`, `sources` and `usage`.

## Code

- `src/agent/hr_assistant/` holds the agent, prompts, tool and middleware.
- `src/service/retrieval/streaming.py` turns the agent's stream into the events.
