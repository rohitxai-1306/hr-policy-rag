---
name: rag-retrieval-agent
description: >-
  House pattern for the query side of a RAG app in Python (LangChain, any vector store and model provider) - a src/service/retrieval package with a vector_store folder, a reranker folder and a retrieval_pipeline.py (build_agent and ask), a src/agent/<name> package with agent.py (create_agent with inline retry, call-limit, PII, refusal and tool-error middleware, memory, name, debug), prompts.py and tools.py (the retriever-as-a-tool), a src/gateway/client.py that returns the one chat model, and a thin cli/chat.py and main.py demo. Use whenever building, extending or reviewing a RAG chatbot or assistant, the retrieval or reranking step, an agent with tools and memory, create_agent parameters or middleware, the system prompt or tool description, the model client, "ask" or chat entry points, or when the user says "retrieval pipeline", "reranker", "agent", "search tool", "chat with my documents", "answer from the documents", even if they name no pattern. Generic and independent of any domain; the ingestion side is the rag-ingestion-pipeline skill.
---

# RAG retrieval and agent pipeline

The query side of a RAG app. It **only reads** what ingestion already stored: a question goes to an agent, the agent calls a search tool (wide vector search, then rerank to a few cited chunks), and the chat model writes the answer from those chunks only. The same layout and the same try / log / raise habit as the other house skills, so a new project gets the same shape every time.

```
question -> ask() -> agent (system prompt + memory + safety middleware)
                       |-> search tool: vector store (RERANK_CANDIDATE_K) -> reranker (TOP_K) -> "[Source: file] text"
                       '-> chat model (gateway client) writes the answer from the tool result
```

## Layout

```
src/
├── gateway/
│   └── client.py                 -> references/gateway-client.md      (llm: the one chat model, via a LiteLLM router)
├── agent/
│   └── <name>/                   (one folder per agent, for example assistant)
│       ├── agent.py              -> references/agent.md               (create_agent + middleware)
│       ├── prompts.py            -> references/agent-prompts.md
│       └── tools.py              -> references/agent-tools.md         (the search tool)
├── service/
│   └── retrieval/
│       ├── vector_store/         <store>_service.py   -> references/vector-store-query-side.md
│       ├── reranker/             reranking.py         -> references/reranker.md
│       └── retrieval_pipeline.py                      -> references/retrieval-pipeline.md
├── cli/                          chat.py              -> references/cli-chat-and-demo.md
├── main.py                       scripted demo         -> references/cli-chat-and-demo.md
└── utils/                        exceptions.py, logging.py, tracing.py   (app-logging-and-exceptions skill)
```

Every folder has an empty `__init__.py`. Folders are singular nouns by role. The vector store service is written once (ingestion skill) and shared; the reranker and the pipeline belong to the query side only. Errors and log events: `references/errors-and-events.md`.

## Build order

1. `utils/exceptions.py`, `logging.py`, `tracing.py` and `core/config.py` + `settings.yaml` (other skills). Add the query-side errors: `RerankError`, `AgentError` (the gateway client raises the library's own error, so no `LLMError`).
2. `gateway/client.py` - `model_list`, `router`, `llm`.
3. `retrieval/reranker/reranking.py` - `rerank(query, candidates, top_n)`.
4. `retrieval/vector_store/<store>_service.py` - already exists from ingestion; the query side uses `load_vector_store` and `get_retriever`.
5. `agent/<name>/prompts.py`, `tools.py`, `agent.py`.
6. `retrieval/retrieval_pipeline.py` - `build_agent()` and `ask()`.
7. `cli/chat.py` and `main.py`.

Read the reference file for each step; copy it and change only the swap points (names, topics, provider, settings).

## Rules that make it work (and why)

- **Retrieve wide, rerank narrow.** Search for `RERANK_CANDIDATE_K` chunks (about 12), keep `TOP_K` (about 5) after reranking. Vector similarity is a rough first pass; the reranker reads question and chunk together and is the biggest single quality gain.
- **Retriever as a tool.** The agent decides when to search; the tool returns `[Source: file]` blocks so answers can cite. The tool's docstring is what the model reads to decide whether to call it, so it names the subjects in the user's words.
- **The agent is assembled from parts, not from settings.** `create_assistant_agent(llm, tools, checkpointer, debug)` knows nothing about the vector store or provider; `build_agent()` does the wiring. This keeps the agent testable with a fake model.
- **Middleware is written inline, in a fixed order,** each item with a one-line comment: refusal, PII, model retry, model-call limit, tool-error handler, tool retry, tool-call limit. The order matters (the error handler must be outside the tool retry).
- **Build the agent once, pass it to `ask`.** A missing collection stops the program at start-up; a new `thread_id` is a new conversation; memory is an in-memory checkpointer (use a database-backed one if conversations must survive a restart).
- **The query side never ingests.** An empty collection is an error with a clear message, not a trigger for ingestion.
- **One place for the model** (`llm` from the gateway): provider, timeout, retries, backup model, reply cache. No temperature for reasoning-model families.
- **Safe failures.** The tool's failure becomes a plain message to the model, not a crash and not a stack trace. Real bugs (not `AppError`) still raise.
- **Privacy.** Never log the question, the answer or chunk text, only counts and ids. Tracing uploads all of them: turn it off (`settings.TRACING_ENABLED = False` before the first model call) in tests that use real questions.

## Settings used

`.env`: model endpoint and key, the rerank provider's key and base URL, vector store URL and key, tracing key and endpoint. `settings.yaml`: chat deployment and API version, rerank model, `retrieval.top_k`, `retrieval.rerank_candidate_k`, collection name, tracing flag and names, log settings. `check_settings()` requires every key and URL the query side cannot run without. Dependencies in both `requirements.txt` and `pyproject.toml`: `langchain`, `langchain-core`, `langchain-openai` (or the provider's package), `langchain-qdrant` (or the store's), `langgraph`, `requests`.

## Testing

- **Reranker:** replace `requests.post` with a fake; check the URL and body, the order, the added `relevance_score`, untouched originals, and each failure (HTTP error, bad JSON, no `results`, bad index, empty query, empty candidates).
- **Tool:** a fake vector store whose `as_retriever` returns a fake retriever; check `k`, the `[Source: ...]` text, the empty-result sentence, and that a search failure raises `VectorStoreError`.
- **Agent and middleware:** a fake chat model (`GenericFakeChatModel` with a `bind_tools` that returns itself) that calls the tool: a tool that fails twice then works succeeds on the third try; a tool that always fails gives the model the plain message and leaks no detail; a model that loops is stopped at the model and tool limits; an email in the question reaches the model as `[REDACTED_EMAIL]`; a bad model raises `AgentError`. Use tiny retry delays in tests.
- **Pipeline:** a fake agent for `ask` (same `thread_id` passed, `InvalidInputError`, `AgentError`); a missing collection makes `build_agent` raise `VectorStoreError`.
- **Live smoke test:** build the real agent, ask a narrow question and a follow-up, then an off-topic one. Disable tracing for it. Rate-limited providers can fail an otherwise correct run; check the provider's limits before blaming the code.

## Working rules

1. Copy the reference code, then change only names, topics, provider and settings; do not redesign the shape.
2. Add no middleware, parameters or options the app does not need; each is something to maintain.
3. When reviewing: flag a tool without a useful docstring, a prompt that does not force searching or citing, logging of question or answer text, `ask` building the agent, ingestion called from the query side, an unbounded agent loop, and a retry layer inside the error handler instead of outside it.
