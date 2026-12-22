# 06. Filtering and hybrid search

## Hybrid search

- **Dense** search matches meaning, so "time off" finds "leave".
- **Sparse** search (BM25) matches exact words, such as a form name or a number.
- The project runs both and Qdrant joins the two result lists.
- The lists are joined with Reciprocal Rank Fusion, which favours chunks ranked high in either list.

```mermaid
flowchart LR
    Q["Question"] --> D["Dense: meaning"]
    Q --> S["Sparse: keywords"]
    D --> F["Fusion (RRF)"]
    S --> F
    F --> R["12 chunks"]
```

## Scope: two locks in code

1. The search only returns chunks whose category is in `scope.categories`.
2. If the best reranked chunk scores below 0.35, the tool returns `NOT_FOUND`.

- With `NOT_FOUND`, the model says it does not have the information and suggests contacting HR.
- The system prompt also tells the model to stay on HR policy, but the two locks do not depend on it.

## Adding a new topic

1. Add a file with a `Policy Category:` line to `data/`.
2. Add the same name to `scope.categories` in `settings.yaml`.
3. Add the topic to the search tool's description in `tools.py`, so the model knows to search it.
4. Ingest again (see [03](03-document-processing.md)).

## Tuning the threshold

- A higher value gives more "not found" answers.
- A lower value lets weaker matches through.
- 0.35 is a starting value and has not been tuned against the evaluation yet.
