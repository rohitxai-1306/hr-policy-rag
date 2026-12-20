# HR Policy RAG

An HR-policy assistant that answers employee questions from company documents, with grounded, cited answers.
Built on Azure OpenAI, Qdrant hybrid search, a Cohere reranker and a LangChain agent.

## How it works

```
data/ → Azure Blob (raw → cleaned) → parse → chunk → embed → Qdrant (hybrid)
                                                                    │
question → LangChain agent → retriever tool → wide search → rerank → cited answer
```

- **Ingestion** (`src/ingestion`): loads files from Blob Storage, parses PDF / DOCX / PPTX / text, chunks (500 / 60 overlap), embeds with `text-embedding-3-small` and upserts to Qdrant.
- **Retrieval** (`src/service/retrieval`): retrieves 12 candidates with hybrid search, reranks with OpenRouter `cohere/rerank-4-pro`, keeps the top 5.
- **Agent** (`src/agent/hr_assistant`): LangChain `create_agent` with the retriever as a tool, in-memory conversation memory and guardrail middleware.
- **Interfaces:** Streamlit chat UI, CLI chat, and LangGraph Studio.
- **Observability:** structured logging, LangSmith tracing, optional Application Insights.

## Stack

Python 3.12 · LangChain · LangGraph · LangSmith · Azure OpenAI (`gpt-5-mini`) · Azure Blob Storage · Qdrant Cloud · OpenRouter (Cohere rerank) · Streamlit

## Project layout

```
src/
├── agent/hr_assistant/   agent, prompts, tools
├── cli/                  chat and ingest commands
├── core/                 settings (config.py + settings.yaml)
├── gateway/              model client
├── ingestion/            loader, parsers, chunking, embedding, pipeline
├── service/retrieval/    vector store, reranker, retrieval pipeline
├── utils/                exceptions, logging, tracing
├── app.py                Streamlit UI
├── studio.py             LangGraph Studio graph
└── main.py               demo
data/                     sample HR policies (+ unrelated "noise" documents)
docs/commands/            Azure setup commands
```

## Setup

```powershell
uv venv
uv pip install -r requirements.txt
copy .env.example .env   # then fill in your own keys
```

Tunable, non-secret values live in `src/core/settings.yaml`.

## Run

```powershell
python -m src.cli.ingest          # ingest documents into Qdrant
python -m src.main                # demo questions
python -m src.cli.chat            # terminal chat
streamlit run src/app.py          # web UI
langgraph dev                     # LangGraph Studio (API on :2024)
```

See `docs/commands/hr-policy-rag-commands.md` for the Azure resource setup.

## Notes

- Secrets are read only from `.env` (git-ignored). Use `.env.example` as the template.
- The sample documents in `data/` are fictional.
