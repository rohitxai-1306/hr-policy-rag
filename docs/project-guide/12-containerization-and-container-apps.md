# 12. Containerization and Container Apps

> **Status: plan.** The project has no Dockerfile and nothing is deployed, so the steps below are untested.

## Idea

- A container image packs the app and its libraries, so it runs the same everywhere.
- Azure Container Apps runs that image and gives it an HTTPS address.

## Suggested `Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV FASTEMBED_CACHE_PATH=/app/.fastembed
RUN python -c "from langchain_qdrant import FastEmbedSparse; FastEmbedSparse(model_name='Qdrant/bm25')"
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "src/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
```

- The `FastEmbedSparse` line downloads the keyword model into the image, so the first start is faster.

## Suggested `.dockerignore`

```text
.env
.env.*
.venv
.git
logs
results
__pycache__
```

- This keeps your secrets out of the image.

## Deploy

```powershell
az containerapp up --name hr-policy-app --resource-group <group> --location <region> --source . --ingress external --target-port 8501
```

- With `--source`, Azure builds the image from the `Dockerfile` and pushes it to a registry.
- The command creates missing resources, such as the environment and the registry.
- It does not set up Key Vault, sign-in or your environment variables for you.

## Settings in Azure

- Put secrets in Key Vault: the Azure OpenAI, OpenRouter, Qdrant and LangSmith keys.
- A Container Apps secret can point to Key Vault with `keyvaultref:<secret-uri>,identityref:<identity-id>`.
- An environment variable reads that secret with `secretref:<secret-name>`.
- Plain values, such as endpoints, can be normal environment variables.
- Change `langsmith.agent_environment` from `local` for the deployed app.

## Scale

- Use exactly 1 replica: `--min-replicas 1 --max-replicas 1`.
- Chat memory and saved answers live inside one process and are not shared between replicas.
- A restart or a new revision clears both.

## Ingestion in Azure

- The web app never ingests.
- Run `python -m src.cli.ingest` from your machine, or as a manual Container Apps job from the same image.

## Health

- Streamlit answers health checks at `/_stcore/health`.

## Logs

```powershell
az containerapp logs show --name hr-policy-app --resource-group <group> --follow
```

- The web app writes its JSON logs to a file inside the container, which is lost on restart.
- So set `APPLICATION_INSIGHTS_CONNECTION_STRING` to keep them.
