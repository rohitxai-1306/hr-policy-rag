# 14. LLM routing

## What it is

- All chat model calls go through one LiteLLM `Router` in `src/gateway/client.py`.
- The router tries the Azure model first and a backup model if that fails.

| Name | Model | Where |
| --- | --- | --- |
| `main` | `gpt-5-mini` | Azure OpenAI |
| `backup` | `anthropic/claude-haiku-5.5` | OpenRouter |

```mermaid
flowchart LR
    A["Agent"] --> R["Router"] --> M["main: Azure"]
    M -->|"keeps failing"| B["backup: OpenRouter"]
```

## Settings

| Setting | Value |
| --- | --- |
| `llm.retries` | 2 |
| `llm.timeout_seconds` | 60 |
| `llm.fallback_model` | `anthropic/claude-haiku-5.5` |
| `reasoning.enabled` | true |
| `reasoning.effort` | `low` |
| `reasoning.summary` | `auto` |

## Reasoning

- When reasoning is on, the main model uses the Azure Responses API and can return a short summary of its thinking.
- When reasoning is off, it uses the normal chat API.

## Other details

- No temperature is set, because the `gpt-5` family only accepts its default.
- The exact same model request is answered from an in-memory cache, separate from the semantic cache.
- LiteLLM uses its built-in price list, to avoid a slow download at start-up.

## Not covered by the router

- Embeddings call Azure OpenAI directly and have no backup model.
- The reranker and the evaluation judge call OpenRouter directly.

## Not tested yet

- The switch to the backup model has not been tested with a real Azure outage.
- Run the red-team and evaluation against the backup before relying on it.
