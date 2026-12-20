# 🧑‍💼 HR Policy RAG

Ask questions about company HR policies in plain English and get a **short answer with sources**.
The assistant only answers from the policy documents you give it.

## ✨ What it does

- 📄 Reads HR policy files (PDF, Word, PowerPoint, text)
- 🔎 Finds the most relevant passages with hybrid search (keyword + meaning)
- 🎯 Re-ranks them so only the best 5 are used
- 🤖 An AI agent writes the answer and cites where it came from
- 💬 Remembers the conversation, so follow-up questions work
- 📄 Shows the policy passages behind each answer (Sources) and has 👍 / 👎 feedback, sent to LangSmith when tracing is on
- ⚡ Streams the answer as it is written, with live progress, a reasoning summary and token counts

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
        AG --> ANS["Answer with sources"]
    end
    Q -.-> S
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
    Agent->>Search: search policies
    Search-->>Agent: 12 candidate chunks
    Agent->>Rerank: score the 12 chunks
    Rerank-->>Agent: best 5
    Agent-->>App: grounded answer with sources
    App-->>User: show answer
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
| Tracing | LangSmith |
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
streamlit run src/app.py      # web chat
python -m src.cli.chat        # terminal chat (streams the answer; add --reasoning to see the summary)
python -m src.main            # demo with sample questions
langgraph dev                 # LangGraph Studio
```

## 📁 Project layout

```
src/
├── agent/hr_assistant/   the agent: prompts and search tool
├── ingestion/            load, parse, chunk, embed
├── service/retrieval/    Qdrant search, reranker, pipeline
├── core/                 settings (config.py + settings.yaml)
├── gateway/              model client
├── cli/                  ingest and chat commands
├── utils/                logging, tracing, errors
├── app.py                Streamlit UI
└── studio.py             LangGraph Studio graph
data/                     sample HR policies (+ unrelated "noise" files)
docs/commands/            Azure setup commands
```

## ⚙️ Settings

- **Secrets** (API keys, endpoints) live only in `.env`, which is never committed.
- **Tunable values** (chunk size 500, overlap 60, retrieve 12, keep 5) live in `src/core/settings.yaml`.
- **Reasoning summary:** `reasoning.enabled` in `settings.yaml` switches the model to the Azure Responses API so the chat can show a short summary of its thinking. Set it to `false` for the normal chat API.

## 📝 Notes

- The sample documents in `data/` are fictional.
- The `data/noise/` files are unrelated company documents, used to show that retrieval ignores off-topic content.
