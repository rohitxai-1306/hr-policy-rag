# 01. Overview

## What it is

- The HR Policy Assistant answers employees' questions about company HR policy.
- It answers only from the policy files you load, and shows the passages it used.
- It is a RAG app: it searches the documents first, then the model writes the answer.
- It covers 10 topics: Leave, Work From Home, Probation, Notice Period, Reimbursement, Code of Conduct, Holidays, Maternity Paternity, Travel Expense and Exit Process.
- The sample policies in `data/` are fictional.

## Two stages

- **Ingestion** is run once by a person: it loads the documents into the search database.
- **Question answering** runs for every question: it searches that database and writes the answer.

```mermaid
flowchart LR
    F["data/ files"] --> B["Azure Blob Storage"] --> C["Parse and chunk"] --> E["Embed"] --> Q[("Qdrant")]
    U["Question"] --> S["Safety check"] --> K{"Saved answer?"}
    K -->|yes| A["Answer and sources"]
    K -->|no| G["Agent"] --> Q
    G --> O["Answer check"] --> A
```

## What one question goes through

1. Azure AI Content Safety checks the question for attacks and harmful content.
2. The semantic cache looks for a saved answer to a very similar first question.
3. The agent calls the search tool.
4. Qdrant returns the 12 closest chunks using meaning and keywords.
5. A reranker keeps the best 5.
6. The chat model writes the answer from those 5 chunks.
7. Content Safety checks the answer.
8. The screen shows the answer, its sources and the token counts.

## Ways to use it

| Command | What you get |
| --- | --- |
| `streamlit run src/app.py` | Web chat |
| `python -m src.cli.chat` | Terminal chat |
| `python -m src.main` | Five sample questions |
| `langgraph dev` | LangGraph Studio |
| `python -m src.cli.demo` | Walkthrough of the safeguards |

## Where the project stands

- The app runs on your own machine today.
- It has a `Dockerfile` (not yet built), but no sign-in and no Azure deployment.
- Documents 11, 12, 13 and 16 describe how to deploy it, and mark what is only a plan.

## Reading order

| Doc | Topic |
| --- | --- |
| [02](02-tech-stack.md) | Tech stack |
| [03](03-document-processing.md) | Document processing |
| [04](04-chunking-and-embeddings.md) | Chunking and embeddings |
| [05](05-retrieval-and-vector-storage.md) | Retrieval and vector storage |
| [06](06-filtering-and-hybrid-search.md) | Filtering and hybrid search |
| [07](07-re-ranking.md) | Re-ranking |
| [08](08-the-agent.md) | The agent |
| [09](09-reliability.md) | Reliability |
| [10](10-evaluation-and-redteam.md) | Evaluation and red-team |
| [11](11-azure-services-and-roles.md) | Azure services and roles |
| [12](12-containerization-and-container-apps.md) | Containerization and Container Apps |
| [13](13-access-control.md) | Access control |
| [14](14-llm-routing.md) | LLM routing |
| [15](15-content-guardrails.md) | Content guardrails |
| [16](16-hosting-architecture.md) | Hosting architecture |
| [17](17-troubleshooting.md) | Troubleshooting |
