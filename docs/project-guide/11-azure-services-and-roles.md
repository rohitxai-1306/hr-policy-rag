# 11. Azure services and roles

## Services the app uses today

| Service | Needed for |
| --- | --- |
| Azure OpenAI | A `gpt-5-mini` deployment and a `text-embedding-3-small` deployment |
| Azure Blob Storage | Containers `raw-documents` and `cleaned-documents` |
| Azure AI Content Safety | Safety checks |
| Application Insights | Logs (optional) |

## Services needed only to deploy (not set up yet)

| Service | Needed for |
| --- | --- |
| Azure Container Registry | Storing the app image |
| Azure Container Apps | Running the app |
| Azure Key Vault | Keeping the secrets |
| Microsoft Entra ID | Sign-in |
| Log Analytics | Container logs |

## How the code signs in

| Service | Sign-in today |
| --- | --- |
| Azure OpenAI | API key only |
| Blob Storage | Connection string, or else your Azure identity |
| Content Safety | Key, or else your Azure identity |
| Application Insights | Connection string |

- "Your Azure identity" means `DefaultAzureCredential`: `az login` on your machine, a managed identity in Azure.

## Roles to give the identity

| Who | Role | On |
| --- | --- | --- |
| Ingestion (you or a job) | Storage Blob Data Contributor | Storage account |
| App and ingestion | Cognitive Services User | Content Safety resource |
| Container app | AcrPull | Container registry |
| Container app | Key Vault Secrets User | Key vault |

- The running app does not read Blob Storage, although it still requires `AZURE_STORAGE_ACCOUNT_URL` to be set.
- Azure OpenAI needs no role while the code uses an API key.
- With a user-assigned identity, set `AZURE_CLIENT_ID` to its client ID.
- Role changes can take a few minutes to apply.

## Setup commands

- The Azure CLI commands used so far are in [docs/commands](../commands/hr-policy-rag-commands.md).
