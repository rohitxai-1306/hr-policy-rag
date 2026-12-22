# 02. Tech stack

## Services

| Job | Service | Why |
| --- | --- | --- |
| Chat model | Azure OpenAI `gpt-5-mini` | Writes the answers. |
| Embeddings | Azure OpenAI `text-embedding-3-small` | Turns text into 1,536 numbers. |
| Backup chat model | `anthropic/claude-haiku-5.5` on OpenRouter | Used when the Azure model keeps failing. |
| Reranker | `cohere/rerank-4-pro` on OpenRouter | Picks the best chunks. |
| Vector database | Qdrant Cloud | Stores and searches the chunks. |
| File storage | Azure Blob Storage | Keeps raw and cleaned documents. |
| Safety | Azure AI Content Safety | Checks questions and answers. |
| Tracing | LangSmith (optional) | Shows every step of a question. |
| Logs | Application Insights (optional) | Collects the app's own log lines. |

## Libraries

| Job | Library |
| --- | --- |
| Agent | LangChain `create_agent` and its middleware |
| Agent runtime and chat memory | LangGraph |
| Model gateway | LiteLLM `Router` and `langchain-litellm` |
| Vector search | `langchain-qdrant`, `qdrant-client` |
| Keyword vectors | `fastembed` (model `Qdrant/bm25`) |
| File parsing | `pypdf`, `python-docx`, `python-pptx` |
| Chunking | `langchain-text-splitters` |
| Web screen | Streamlit |
| Evaluation judge | `openevals` |

## Setup

- The project needs Python 3.12 or newer.
- `uv venv` creates the virtual environment.
- `uv pip install -r requirements.txt` installs the libraries.
- `pyproject.toml` and `requirements.txt` must list the same libraries.

## Configuration

- Keys and endpoints live in `.env`, which git ignores.
- `.env.example` lists the names you need.
- Everything that is not secret lives in `src/core/settings.yaml`.
- Only `src/core/config.py` reads `.env` and `settings.yaml`.
- The app stops at start-up and names any required value that is missing.

## Required values in `.env`

- `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_API_KEY`
- `OPENROUTER_API_KEY` and `OPENROUTER_BASE_URL`
- `AZURE_STORAGE_ACCOUNT_URL`
- `QDRANT_URL` and `QDRANT_API_KEY`
- `CONTENT_SAFETY_ENDPOINT` (only while the guardrails are on)
