# 09. Reliability

## Retries

| What | Tries again | Then |
| --- | --- | --- |
| Model call in the gateway | 2 times | Backup model |
| Model call in the agent | 2 times, waiting about 2 s and 4 s | Error message |
| Search tool | 2 times, waiting about 2 s and 4 s | "Search is unavailable" |
| Safety check | No extra app retry | Block or allow (see [15](15-content-guardrails.md)) |

- The gateway and agent retries stack, so a full outage can take a while to report.

## Limits

- One model reply is given 60 seconds.
- One rerank call is given 30 seconds.
- One question gets at most 6 model calls and 3 searches.

## Errors

- The app's own errors inherit from `AppError` in `src/utils/exceptions.py`.
- The chat screens show a short message and stay open.
- A bug that is not an `AppError` inside the search tool is not hidden.

## Logs

- Every log line is one line of JSON with an `event` name and a run ID.
- Logs go to `logs/app.log`, which rotates at 5 MB and keeps 3 old files.
- Times in the logs are Indian Standard Time.
- Code must not log question text, document text or keys.
- Set `APPLICATION_INSIGHTS_CONNECTION_STRING` to also send the app's logs to Azure.

## Tracing and feedback

- LangSmith tracing is on when `langsmith.tracing` is true and `LANGSMITH_API_KEY` is set.
- Traces go to the project `hr-policy-agent-local`.
- Traces contain the questions and answers, so limit who can open them.
- Thumbs up and down are logged and attached to the trace.

## Known limits

- Chat memory, chat history and saved answers are lost on restart.
- The project has no automated unit tests yet.
