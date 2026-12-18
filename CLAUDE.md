# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Current state

The application is **designed but not built**. `main.py` is the `uv init` stub, `pyproject.toml` has no dependencies, there is no `tests/` directory, and `README.md` is empty. What exists is the design (`HR Policy RAG.excalidraw`), the Azure runbook (`docs/commands/hr-policy-rag-commands.md`), the sample corpus (`data/`) and the software-factory tooling (`factory/`, `.claude/`).

`ingest.py`, `app.py`, `langgraph.json` and a real `main.py` are referenced by the runbook but do not exist yet. Do not assume they do.

## Commands

Python 3.12, managed with `uv`. The runbook is written for **Git Bash** (it uses `source`, heredocs and `MSYS_NO_PATHCONV=1`).

```bash
uv sync                                   # create/refresh .venv
uv run pytest                             # all tests (pytest and ruff are not added yet: uv add --dev pytest ruff)
uv run pytest tests/test_x.py::test_name  # a single test
uv run ruff check .                       # lint
```

Planned entry points (once written):

```bash
python ingest.py [--force | --hr-only | --noisy-only]   # build the Qdrant collections
python main.py                                          # CLI demo through the agent
streamlit run app.py                                    # chat UI on :8501
langgraph dev                                           # LangGraph Studio (needs langgraph.json)
```

Factory dashboard: `python -m http.server 8000 --directory factory`, then `http://localhost:8000/dashboard.html` (also the `factory-dashboard` entry in `.claude/launch.json`).

The dependency list to install is in section 5 of the runbook.

## Target architecture (stage 1: plain RAG)

Two pipelines, described in `HR Policy RAG.excalidraw` and the runbook. Stage 1 deliberately has **no guardrails, no cache and no fallback model**; do not add them unless asked.

**Ingestion (`ingest.py`, run once, idempotent, the only writer to Qdrant)**

1. Upload local `data/` to the Blob raw container: `hr-policies/<file>` for the 10 policy `.txt` files, `other-data/<file>` for `data/noise/`.
2. Parse pdf/docx/pptx with `pypdf`, `python-docx`, `python-pptx` and write one `<document>.json` per file (text + `policy_category`) to the cleaned container.
3. Chunk at 500 characters with 60 overlap.
4. Embed with Azure OpenAI `text-embedding-3-small` (1536 dimensions).
5. Upsert to Qdrant Cloud as hybrid points (dense + BM25 sparse) into two collections: `hr_policies` (clean HR only) and `hr_policies_noisy_demo` (HR plus the non-HR noise documents, for demonstrating retrieval quality).

**Query (`main.py` CLI or `app.py` Streamlit, both through `pipeline.ask()`)**

1. A LangChain `create_agent` agent with `InMemorySaver` (per-thread history) receives the question.
2. It calls the `search_hr_policy` tool: hybrid retrieve of the top 12 candidates from `hr_policies`, then rerank to the top 5 with `Cohere-rerank-v4.0-fast`.
3. The tool returns chunks as `[Source: filename]` + text; the `gpt-5-mini` deployment answers **only** from those cited chunks.
4. LangSmith and Application Insights tracing are optional.

## Azure and configuration

- Configuration comes from `.env` (gitignored). The variable names the code should read are listed in section 5 of the runbook; Qdrant URL/key are entered by hand.
- All Azure resources already exist in a shared resource group that also serves other projects. **Never delete the resource group**, and leave the deployments and services the runbook marks as unused alone. The reranker deployment is the only resource this project adds.
- Azure AI Search and Document Intelligence exist in that group but are **not used here**: Qdrant is the vector store and parsing is done with the Python libraries above. `.env` still carries commented-out variables for them from other notebooks; ignore those.
- The reranker speaks Cohere's rerank API (`.../providers/cohere/v2/rerank`), not the OpenAI-style API, so it has its own endpoint variable (`AZURE_RERANK_ENDPOINT`) while sharing the Foundry key. If the portal's Target URI differs, the portal wins.
- In Git Bash, prefix `az` commands that take a `/subscriptions/...` scope with `MSYS_NO_PATHCONV=1`.

## Software factory

`/factory <feature>` drives feature work: interview → feature spec → tickets → per-ticket jobs (spec, build, five parallel reviews, approver). See `factory/README.md` for the full flow; the workflow itself is `.claude/skills/factory/SKILL.md` and each agent is one file in `.claude/agents/`.

- Each job runs on a `factory/<job-id>` branch in a worktree at `.claude/worktrees/<job-id>/`. The main checkout is touched only by merges, and nothing is ever pushed.
- The orchestrating session is the only writer of `feature.json`, `job.json` and ticket status lines.
- `factory/features/` and `factory/jobs/` hold run state and are gitignored.
- The factory agents carry nothing repo-specific: they read the setup, test, lint, build and type-check commands from this file, so keep the Commands section current as the project gains real ones.
- `.claude/skills/` is a vendored skill library (see `.claude/skills/THIRD_PARTY.md`). For project layout and settings, `app-project-structure` and `settings-class-config` are the house conventions.
