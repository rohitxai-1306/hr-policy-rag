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
- 💭 A **Thinking** toggle like Claude and ChatGPT: steps for the model's reasoning summary and the search, then it closes as "Thought for 12 seconds"
- ⚡ The answer is typed out as it is written
- 📄 **Sources** box under each answer: the policy file, the passage and its match score
- 🏷️ Labels: **From cache** for a saved answer, **Blocked by safety check** for a blocked one
- 📊 Time and token counts per answer, reasoning tokens included
- 👍 / 👎 **Feedback** under each answer, logged and attached to the LangSmith trace
- 🗂️ **Sidebar**: new chat and recent chats (each with its own memory), download or delete a chat, this session's numbers,
  the safeguards in use, the models behind the answers, and settings (reasoning summary, debug mode, clear saved answers)
- 🌗 Light and dark theme

**Safeguards**
- 🎯 **Scope:** only the HR policy categories are searched, and a weak match is reported as "not found" instead of guessed
- 🛡️ **Azure AI Content Safety** checks every question (prompt attacks, also across your last questions, and harmful content) and every answer.
  A blocked question is forgotten; a blocked answer is swapped for a warning
- ⚡ **Semantic cache:** a repeated first question gets the saved answer, with its sources, and skips the search and the model
- 🔁 **LiteLLM gateway:** retries, then a backup model (OpenRouter Claude Haiku) if the Azure model keeps failing
- Emails and card numbers you type are hidden from the model
- Model calls and searches per question are capped, and a refusal from the model is handled, not shown as an answer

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
        U["Employee question"] --> G1["Safety check<br/>Azure Content Safety"]
        G1 --> CA{"Saved answer?<br/>semantic cache"}
        CA -->|"yes"| UI["Chat screen<br/>thinking steps, answer, sources,<br/>labels, token counts"]
        CA -->|"no"| AG["LangChain agent<br/>gpt-5-mini via LiteLLM<br/>(backup: Claude Haiku)"]
        AG -->|"calls search tool"| S["Hybrid search<br/>top 12 chunks"]
        S --> R["Rerank<br/>keep best 5"]
        R --> AG
        AG --> G2["Safety check<br/>on the answer"]
        G2 -->|"streams events"| UI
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
    participant Safety as Azure Content Safety
    participant Cache as Semantic cache
    participant Search as Qdrant + reranker
    User->>App: How many leave days do I get?
    App->>Agent: question + chat id
    Agent->>Safety: check the question and your last questions
    Safety-->>Agent: allowed
    Agent->>Cache: any saved answer for this question?
    Cache-->>Agent: no
    Agent-->>App: thinking steps: Looking up leave days
    Agent->>Search: search the policies, keep the best 5
    Search-->>Agent: 5 passages
    Agent-->>App: sources: the 5 passages
    Agent-->>App: reasoning summary, then the answer text as it is written
    Agent->>Safety: check the answer
    Safety-->>Agent: allowed (if blocked, the app swaps the text for a warning)
    Agent->>Cache: save the answer and its sources
    Agent-->>App: token counts
    App-->>User: answer, sources, thumbs up / down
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
| Agent | LangChain (agent middleware) + LangGraph |
| Model gateway | LiteLLM router: Azure OpenAI first, OpenRouter Claude Haiku as backup |
| Safety | Azure AI Content Safety (Prompt Shields and harm categories) |
| File storage | Azure Blob Storage |
| Tracing and feedback | LangSmith |
| UI | Streamlit (chat, sidebar, light and dark theme), terminal chat, LangGraph Studio |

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

**5. Check that it works and stays safe**

```bash
python -m src.cli.demo                # 5-step walkthrough: answer, attack blocked, out of scope, cache, memory
python -m src.cli.redteam             # 18 attacks, each reported as PASS or FAIL
python -m src.cli.redteam --only multi_turn   # only the attacks whose name contains this text
python -m src.cli.evaluate            # score the answers with a judge model and upload to LangSmith
```

- **demo** shows each safeguard working, with the time each answer took and a "from cache" note.
- **redteam** tries prompt injection, role-play, encoded text, a fake conversation, system prompt extraction, a poisoned
  policy passage, a multi-turn escalation, another language, harmful requests, personal data and made-up facts. It
  saves the answers to `results/redteam_results.json`. The PASS or FAIL is a quick word check, so read the answers too.
- **evaluate** asks 18 questions that have reference answers, and a judge model scores each answer for correctness and
  groundedness. The scores appear in LangSmith as an experiment. It needs `LANGSMITH_API_KEY`.

## 🐳 Run with Docker

Needs Docker Desktop and a filled `.env`. A container cannot use your `az login`, so `.env` also needs
`AZURE_STORAGE_CONNECTION_STRING` (for ingest) and `CONTENT_SAFETY_KEY` (for the app and the evaluation).

```bash
docker compose run --rm ingest   # load the documents into Qdrant (once)
docker compose up --build        # chat app at http://localhost:8501
docker compose run --rm eval     # score the answers in LangSmith
```

The port is open to your own computer only, because the app has no sign-in of its own.

## ☁️ Deploy to Azure

The app runs on **Azure Container Apps** behind **Microsoft Entra ID** sign-in. The image lives in Azure Container
Registry, the keys in Key Vault, and a managed identity lets the app read both.

1. [Deploy commands](docs/commands/deploy-commands.md): registry, key vault, container app, new versions, delete.
2. [Sign-in commands](docs/commands/entra-id-sign-in-commands.md): turn on sign-in and choose who can use the app.
3. [How deployment works](docs/learn/how-deployment-works.md): the same steps in simple words, with diagrams.

- Non-secret settings for Azure go in `deploy.env.yaml`, which is not committed.
- The container registry charges every day, even when the app is stopped. Delete what you do not use.
- The web app writes its per-question logs to Application Insights, not to the Container Apps log stream.

## 📚 Documentation

| Folder | What is inside |
| --- | --- |
| [`docs/project-guide/`](docs/project-guide/01-overview.md) | 17 short pages that explain each part of the project |
| [`docs/commands/`](docs/commands/) | Commands for Azure setup, deployment and sign-in |
| [`docs/learn/`](docs/learn/how-deployment-works.md) | Beginner notes on each Azure service used to deploy |

## 📁 Project layout

```
src/
├── agent/hr_assistant/   the agent: prompts, search tool, guardrail and cache middleware
├── ingestion/            load, parse, chunk, embed
├── service/retrieval/    Qdrant search, reranker, pipeline, streaming
├── core/                 settings (config.py + settings.yaml)
├── gateway/              LiteLLM model client and Azure Content Safety guardrails
├── cli/                  commands: ingest, chat, demo, redteam (+ its attack list), evaluate
├── evaluation/           test questions with reference answers, and the judge that scores the answers
├── utils/                logging, tracing, feedback, errors
├── app.py                Streamlit chat page
├── ui/                   Streamlit sidebar, live answer, messages and chat state
└── studio.py             LangGraph Studio graph
data/                     sample HR policies (+ unrelated "noise" files)
docs/                     project guide, commands and learning notes
.streamlit/config.toml    app theme (light and dark)
Dockerfile                the app's container image
docker-compose.yml        run the app, ingest and evaluation in containers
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
| `guardrails.history_turns` | 5 | How many earlier questions are checked together with the new one (0 to 5) |
| `guardrails.harm_severity_block_at` | 4 | Harmful content at this level or higher is blocked (2 low, 4 medium, 6 high) |
| `evals.dataset_name` | `hr-policy-eval` | Name of the LangSmith dataset the evaluation uses |
| `semantic_cache.threshold` / `max_entries` / `ttl_seconds` | 0.93 / 500 / 3600 | Similarity needed for a hit, how many answers are kept, and how long (only first questions are cached) |
| `evals.judge_model` | `anthropic/claude-sonnet-5.5` | Model that scores the answers in `python -m src.cli.evaluate` (called through OpenRouter) |

## 📝 Notes

- Feedback is always written to `logs/app.log`. It reaches LangSmith only when tracing is on.
- The token counts include reasoning tokens. Azure reports that number per call, so it can vary from run to run.
- The semantic cache lives in memory, per running app, so a restart empties it. After the policy documents change, use
  **Settings > Clear saved answers** in the sidebar, or old answers can be shown for up to an hour.
- The answer text is shown before the output safety check has finished. If the check blocks it, the text is swapped for a warning.
- The theme is in `.streamlit/config.toml`; Streamlit's own Settings menu switches between light and dark.
- The evaluation and the red-team run clear the saved answers first, so they test the real search and not the cache.
- `results/` (red-team output) is not committed.
- The sample documents in `data/` are fictional.
- The `data/noise/` files are unrelated company documents, used to show that retrieval ignores off-topic content.
