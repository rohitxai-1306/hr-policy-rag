# 17. Troubleshooting

## Where to look first

- Open `logs/app.log` and search for `ERROR`.
- The `event` field names what failed.
- Run `python -m src.cli.chat --verbose` to see the logs in the terminal.
- Open the trace in LangSmith, if tracing is on.

## Start-up

| Problem | Cause | Fix |
| --- | --- | --- |
| `Missing required settings in .env` | A value is empty. | Fill in the named values. |
| `collection ... is missing or empty` | Ingestion has not run. | Run `python -m src.cli.ingest`. |
| `ModuleNotFoundError` | Libraries are missing or the wrong Python is used. | Activate `.venv` and install `requirements.txt`. |

## Ingestion

| Problem | Cause | Fix |
| --- | --- | --- |
| Blob upload is refused | Your identity has no blob role. | Run `az login` and get Storage Blob Data Contributor. |
| Embedding fails | Wrong endpoint, key or deployment name. | Check `.env` and `settings.yaml`. |
| Old text still in answers | Not rebuilt, the old blob is still there, or a saved answer. | Delete removed blobs, run with `--force`, clear saved answers. |

## Answers

| Problem | Cause | Fix |
| --- | --- | --- |
| "I don't have that information" | Topic not in the files, or score below 0.35. | Check the file, its category line and the threshold. |
| A new PDF policy is never found | The HR collection reads only `.txt`. | Add the policy as `.txt`. |
| A repeat question is not "From cache" | It was reworded, or was a follow-up. | Ask the same words in a new chat. |
| A normal question is blocked | Content Safety flagged it, or is unreachable. | Look for `guardrail_failed` in the log. |
| Search is "unavailable" | Qdrant or the reranker failed. | Look for `policy_search_failed` or `rerank_failed`. |

## Messages seen in this project

| Message | Meaning |
| --- | --- |
| `Index required but not found` | The category index is missing; ingest again with `--force`. |
| Qdrant version warning | The server is newer than the client; the check is switched off in code. |
| Pydantic serializer warnings in CLI runs | Noise from LiteLLM responses; answers are not affected. |
| Content Safety rejects the API version | Keep `guardrails.api_version` at `2024-09-01`. |

## Expected deployment problems (not yet seen)

| Problem | Check |
| --- | --- |
| Page does not load | Ingress target port is 8501 and Streamlit listens on `0.0.0.0`. |
| Secret not read | The identity has Key Vault Secrets User. |
| Image not pulled | The identity has AcrPull. |
| `AADSTS50105` at sign-in | The user is not assigned to the app. |
| Chats forget things | More than one replica, or the app restarted. |

## Safety

- Never paste `.env` contents into a chat, ticket or commit.
- If a key is exposed, rotate it.
