# 15. Content guardrails

## What is checked

| Check | Question | Answer |
| --- | --- | --- |
| Prompt Shields (attacks) | Yes | No |
| Hate, sexual, violence, self-harm | Yes | Yes |

- Prompt Shields also checks up to 5 earlier questions, to catch an attack spread over turns.
- Harm levels are 0, 2, 4 and 6, and 4 or higher is blocked.
- The question check sends up to 10,000 characters, and each earlier question up to 2,000.

## What the user sees

- A blocked question shows a warning and is removed from the chat memory.
- A blocked answer is replaced with a warning.
- The answer is typed on screen before its check finishes, so a blocked one is visible for a moment.

## If Content Safety is unreachable

| Setting | Value | Meaning |
| --- | --- | --- |
| `fail_open_input` | false | Block the question. |
| `fail_open_output` | true | Show the answer. |

## Settings

| Setting | Value |
| --- | --- |
| `guardrails.provider` | `azure_content_safety` (or `none` to switch off) |
| `guardrails.api_version` | `2024-09-01` |
| `guardrails.history_turns` | 5 |
| `guardrails.harm_severity_block_at` | 4 |

- `.env` needs `CONTENT_SAFETY_ENDPOINT`; `CONTENT_SAFETY_KEY` is optional.
- Keep the API version pinned, because a newer default was rejected by the service.

## What it does not do

- It does not check the retrieved passages for hidden instructions; the prompt tells the model to ignore them.
- It does not check whether an answer is correct.
- Its attack detection is mainly trained on English, so test other languages yourself.

## Other protections

- The search is limited to HR categories.
- Emails and card numbers are redacted before the model call.
- Model calls and searches are capped.

## Code

- `src/gateway/guardrails.py` calls Azure.
- `src/agent/hr_assistant/guardrail_middleware.py` plugs it into the agent.
