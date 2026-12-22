# 07. Re-ranking

## Why

- The first search is fast but rough.
- A reranker reads the question with each chunk and scores how well they match.
- Only the best chunks reach the model, so answers are better and cheaper.

## How it works here

| Item | Value |
| --- | --- |
| Model | `cohere/rerank-4-pro` |
| Provider | OpenRouter |
| Call | `POST {OPENROUTER_BASE_URL}/rerank` |
| In | 12 chunks |
| Out | 5 chunks with a `relevance_score` |
| Timeout | 30 seconds |

- The scores also appear in the app's **Sources** box.
- The best score decides between an answer and `NOT_FOUND` (below 0.35).

## When it fails

- A failed call raises `RerankError`.
- The agent retries the search tool up to 2 more times.
- If it still fails, the model is told the search is unavailable and asks the user to try again.
- The app does not fall back to the unranked chunks.

## Privacy

- The question and the 12 chunks are sent to OpenRouter and on to Cohere.
- Check that this is allowed before loading real company policies.

## Code

- `src/service/retrieval/reranker/reranking.py`
