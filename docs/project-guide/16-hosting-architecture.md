# 16. Hosting architecture

> **Status: target design.** Today the app runs on your own machine and calls the cloud services directly.

## Picture

```mermaid
flowchart TB
    E["Employee browser"] --> ID["Microsoft Entra ID sign-in"]
    ID --> APP["Azure Container Apps: Streamlit and agent, 1 replica"]
    KV["Key Vault"] -.secrets.-> APP
    ACR["Container Registry"] -.image.-> APP
    APP --> AOAI["Azure OpenAI"]
    APP --> CS["Content Safety"]
    APP --> Q[("Qdrant Cloud")]
    APP --> OR["OpenRouter: reranker and backup model"]
    APP -.-> OBS["LangSmith and Application Insights"]
    J["Ingestion: your machine or a job"] --> BL[("Blob Storage")]
    J --> AOAI
    J --> Q
```

## Why these choices

- **Container Apps** runs a container without you managing servers, and supports built-in sign-in and WebSockets.
- **One replica** is needed because memory and saved answers are inside the process.
- **Key Vault** keeps the keys out of the code and the image.
- **A separate ingestion run** keeps document loading away from user traffic.

## What leaves Azure

- Chunks and search vectors are stored in Qdrant Cloud.
- Questions and chunks go to OpenRouter for reranking.
- If the backup model is used, the chat goes to OpenRouter too.
- Traces go to LangSmith when tracing is on.

## Before scaling past one replica

- Move chat memory to a database checkpointer.
- Move the semantic cache to a shared store.
- Turn on session affinity, which needs single revision mode.

## To build

- [x] `Dockerfile` and `.dockerignore` (not yet built)
- [ ] Key Vault secrets and a managed identity
- [ ] Container app
- [ ] Entra ID sign-in and assigned users
- [ ] Ingestion job (optional)

## Diagrams

- `HR Policy RAG.excalidraw` in the project root has the deployment and build diagrams.
