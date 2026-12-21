# 🧑‍💼 HR Policy RAG

Ask questions about company HR policies in plain English and get a **short answer you can check**.
The assistant only answers from the policy documents you give it, and shows the passages it used.

## ✨ What it does

**Answers**
- 📄 Reads HR policy files (PDF, Word, PowerPoint, text)
- 🔎 Finds the most relevant passages with hybrid search (keyword + meaning)
- 🎯 Re-ranks them so only the best 5 are used
- 🤖 An AI agent writes the answer from those passages
- 💬 Remembers the conversation, so follow-up questions work

**Chat screen**
- ⚡ Streams the answer as it is written
- 🔄 Shows live progress ("Searching the policy documents...", "Found 12 passages...")
- 💭 Shows a short summary of the model's reasoning (optional, see Settings)
- 📊 Shows how many tokens each answer used, reasoning tokens included
- 📄 **Sources** box under each answer: the policy file, the passage and its match score
- 👍 / 👎 **Feedback** under each answer, logged and attached to the LangSmith trace

**Safeguards**
- Emails and card numbers you type are hidden from the model
- Failed model and search calls are retried; model calls and searches per question are capped
- A refusal from the model is handled, not shown as an answer
- Repeated identical questions are answered from a cache

## 🗺️ How it works

```mermaid
flowchart LR
    subgraph A["1. Ingestion (run once)"]
        D["HR policy files<br/>PDF / DOCX / PPTX / TXT"] --> B["Azure Blob Storage"]
        B --> P["Parse and clean"]
        P --> C["Chunk text"]
        C --> E["Embed<br/>text-embedding-3-small"]
        E --> Q[("Qdrant<br/>vector store")]
    end
    subgraph B2["2. Question answering"]
        U["Employee question"] --> AG["LangChain agent<br/>gpt-5-mini"]
        AG -->|"calls search tool"| S["Hybrid search<br/>top 12 chunks"]
        S --> R["Rerank<br/>keep best 5"]
        R --> AG
        AG -->|"streams events"| UI["Chat screen<br/>answer, progress, reasoning,<br/>sources, token counts"]
    end
    Q -.-> S
    UI -->|"thumbs up / down"| LS["App log and<br/>LangSmith trace"]
```

### One question, step by step

```mermaid
sequenceDiagram
    actor User as Employee
    participant App as Streamlit / CLI
    participant Agent as HR agent
    participant Search as Qdrant hybrid search
    participant Rerank as Reranker
    User->>App: How many leave days do I get?
    App->>Agent: question + conversation id
    Agent-->>App: progress: Looking up leave days
    Agent->>Search: search policies
    Search-->>Agent: 12 candidate chunks
    Agent->>Rerank: score the 12 chunks
    Rerank-->>Agent: best 5
    Agent-->>App: sources: the 5 passages
    Agent-->>App: reasoning summary, then the checked answer
    Agent-->>App: token counts
    App-->>User: streamed answer, sources, thumbs up / down
    User->>App: thumbs up
    App->>App: log it and attach it to the LangSmith trace
```

## 🧰 Tech stack

| Part | Tool |
| --- | --- |
| Language model | Azure OpenAI `gpt-5-mini` |
| Embeddings | Azure OpenAI `text-embedding-3-small` |
| Vector store | Qdrant Cloud (hybrid search) |
| Reranker | Cohere `rerank-4-pro` via OpenRouter |
| Agent | LangChain + LangGraph |
| File storage | Azure Blob Storage |
| Tracing and feedback | LangSmith |
| UI | Streamlit, terminal chat, LangGraph Studio |

## 🚀 Quick start

**1. Install** (Python 3.12)

```bash
uv venv
uv pip install -r requirements.txt
```

**2. Add your keys**: copy `.env.example` to `.env` and fill it in.

```bash
cp .env.example .env
```

**3. Load the documents into Qdrant** (once)

```bash
python -m src.cli.ingest
```

**4. Ask questions**

```bash
streamlit run src/app.py              # web chat
python -m src.cli.chat                # terminal chat, streams the answer
python -m src.cli.chat --reasoning    # also show the reasoning summary
python -m src.main                    # demo with sample questions
langgraph dev                         # LangGraph Studio
```

## 📁 Project layout

```
src/
├── agent/hr_assistant/   the agent: prompts, search tool, middleware
├── ingestion/            load, parse, chunk, embed
├── service/retrieval/    Qdrant search, reranker, pipeline, streaming
├── core/                 settings (config.py + settings.yaml)
├── gateway/              model client
├── cli/                  ingest and chat commands
├── utils/                logging, tracing, feedback, errors
├── app.py                Streamlit chat page
├── ui/                   Streamlit sidebar, messages and chat state
└── studio.py             LangGraph Studio graph
data/                     sample HR policies (+ unrelated "noise" files)
docs/commands/            Azure setup commands
.streamlit/config.toml    app theme (light and dark)
```

How a streamed answer is built: the agent runs as usual, and `service/retrieval/streaming.py` turns
its stream into seven simple events (`progress`, `reasoning`, `token`, `cached`, `replace`, `sources`, `usage`). The
Streamlit app and the terminal chat each draw those events their own way.

## ⚙️ Settings

- **Secrets** (API keys, endpoints) live only in `.env`, which is never committed.
- **Tunable values** live in `src/core/settings.yaml`:

| Setting | Default | What it does |
| --- | --- | --- |
| `chunking.chunk_size` / `chunk_overlap` | 500 / 60 | How documents are split |
| `retrieval.rerank_candidate_k` / `top_k` | 12 / 5 | Passages searched, then kept after reranking |
| `reasoning.enabled` | `true` | Shows the reasoning summary. Switches the model to the Azure Responses API. Set `false` for the normal chat API |
| `reasoning.effort` | `low` | How hard the model thinks: low, medium or high |
| `langsmith.tracing` | `true` | Sends traces (and thumbs feedback) to LangSmith when `LANGSMITH_API_KEY` is set |
| `llm.fallback_model` | `anthropic/claude-haiku-5.5` | OpenRouter model used as the backup when the Azure model keeps failing |
| `llm.retries` / `llm.timeout_seconds` | 2 / 60 | Retries and wait time for one model call |
| `scope.categories` / `scope.relevance_threshold` | 10 HR categories / 0.35 | Categories the search may return, and the rerank score below which it says "not found" |
| `guardrails.provider` | `azure_content_safety` | `none` turns the guardrails off; otherwise needs `CONTENT_SAFETY_ENDPOINT` in `.env` |
| `guardrails.api_version` | `2024-09-01` | Content Safety API version. The beta SDK's default is rejected by the service, so it is pinned |
| `guardrails.fail_open_input` / `fail_open_output` | `false` / `true` | What happens when the screening service itself fails |
| `semantic_cache.*` | 0.93 / 500 / 3600 s | Similarity threshold, size and lifetime of the semantic cache (only first questions are cached) |
| `evals.judge_model` | `anthropic/claude-sonnet-5.5` | Model that grades answers in the evaluations *(config only for now)* |

## 📝 Notes

- Feedback is always written to `logs/app.log`. It reaches LangSmith only when tracing is on.
- The token counts include reasoning tokens. Azure reports that number per call, so it can vary from run to run.
- The sample documents in `data/` are fictional.
- The `data/noise/` files are unrelated company documents, used to show that retrieval ignores off-topic content.
