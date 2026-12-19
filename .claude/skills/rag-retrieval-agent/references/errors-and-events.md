# Errors and log events (query side)

## Errors (all inherit from AppError)

| Failure | Error | Raised in |
|---|---|---|
| chat model could not be created | `LLMError` | gateway client `get_llm()` |
| rerank service call failed or answered in an unexpected shape | `RerankError` | `rerank()` |
| collection missing or empty; search failed | `VectorStoreError` | `load_vector_store()`, the search tool |
| empty query or empty question | `InvalidInputError` | `rerank()`, `ask()` |
| agent could not be built or could not answer | `AgentError` | `create_assistant_agent()`, `ask()` |
| model refused to answer | `ModelRefusalError` (from LangChain, not an `AppError`) | refusal middleware |

Add these classes to `utils/exceptions.py` (one-line docstring each). Messages are lowercase and short, with no secrets or text from the documents.

## Log events

| Module | Events |
|---|---|
| gateway client | `llm_client_ready`, `llm_client_failed` |
| reranker | `documents_reranked`, `rerank_skipped`, `rerank_query_empty`, `rerank_failed`, `rerank_response_invalid` |
| search tool | `documents_searched`, `search_failed` |
| agent | `agent_created`, `agent_create_failed`, `tool_failed` |
| retrieval pipeline | `ask_failed` |
| tracing | `tracing_on`, `tracing_off`, `tracing_off_no_key` (see the app-logging-and-exceptions skill) |

Fields are short context: counts (`candidates`, `returned`, `top_n`), `model` or `deployment`, `tool`, `thread_id`. Never the question, the answer or chunk text.
