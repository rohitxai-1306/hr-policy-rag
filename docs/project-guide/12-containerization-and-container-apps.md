# 12. Containerization and Container Apps

> **Status: not tested.** The `Dockerfile` is written, but the image has not been built and nothing is deployed.

## Idea

- A container image packs the app and its libraries, so it runs the same everywhere.
- Azure Container Apps runs that image and gives it an HTTPS address.

## The files

- `Dockerfile` in the project root builds the image, and its comments explain each step.
- It installs the libraries, downloads the keyword model, and runs the app as a normal user on port 8501.
- `.dockerignore` keeps `.env`, logs and local folders out of the build.

## Run it on your machine

```powershell
docker build -t hr-policy-app .
```

```powershell
docker run --env-file .env -p 8501:8501 hr-policy-app
```

- Then open `http://localhost:8501`.
- Docker reads `.env` literally, so write the values without quotes.
- Inside a container there is no `az login`, so set `CONTENT_SAFETY_KEY` for a local run.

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
- `deploy.env.yaml` in the project root lists them all, with the command that sends them to the app.
- Set `LANGSMITH_AGENT_ENVIRONMENT` (for example `production`), so deployed traces are kept apart from `local` ones.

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
