# HR Policy RAG — deploy to Azure Container Apps

Puts the app on Azure: image registry, key vault, container app, then sign-in.

Shell: **Git Bash**, from the project folder. Run every block in the **same window**, top to bottom. If you open a new window, re-run section 0.

> Status: this setup was deployed once with these steps and then deleted, so start from section 1. A deleted key vault keeps its name for a while: change `KV` in section 0.

## The order, and why

| Step | What | Why |
| --- | --- | --- |
| 1–2 | Switch services on, create an identity | The app's own "account", so no passwords between Azure services |
| 3 | Registry and image | Azure needs your app as an image |
| 4 | Key vault | Keeps the keys out of code and image |
| 5 | Container app with a **sample page** | Gives you the address without putting your HR app online |
| 6 | Turn on sign-in | [Entra ID sign-in commands](entra-id-sign-in-commands.md) |
| 7 | Put the real app in | It is behind sign-in from the first moment |

## Cost

Your subscription reports **Pay-As-You-Go**, so usage is billed to you (or your remaining credit). The registry
costs a little every day, and the app is kept running with 1 replica. Section 10 shows how to stop and delete.

## 0. Values

`ACR` and `KV` names must be unique in all of Azure. If one is taken, change the number.

```bash
export MSYS_NO_PATHCONV=1          # stops Git Bash rewriting /subscriptions/... values

RG=rag-foundry-rg
LOCATION=eastus
APP=hr-policy-app
ENV_NAME=hr-policy-env
IDENTITY=hr-policy-identity
ACR=hrpolicyacr001
KV=hr-policy-kv-001
IMAGE=hr-policy-app:v1
```

## 1. Sign in and switch the services on

```bash
az login
```

```bash
for p in Microsoft.App Microsoft.ContainerRegistry Microsoft.KeyVault Microsoft.OperationalInsights Microsoft.ManagedIdentity; do
  az provider register -n $p --wait
  echo "$p: $(az provider show -n $p --query registrationState --output tsv)"
done
```

Each line should say `Registered`.

## 2. Create the app's identity

```bash
az identity create --name $IDENTITY --resource-group $RG --location $LOCATION --output none

IDENTITY_ID=$(az identity show --name $IDENTITY --resource-group $RG --query id --output tsv)
PRINCIPAL_ID=$(az identity show --name $IDENTITY --resource-group $RG --query principalId --output tsv)
CLIENT_ID=$(az identity show --name $IDENTITY --resource-group $RG --query clientId --output tsv)
```

## 3. Registry and image

```bash
az acr create --name $ACR --resource-group $RG --sku Basic --output none

ACR_ID=$(az acr show --name $ACR --query id --output tsv)

# The app may pull images from this registry
az role assignment create --role AcrPull \
  --assignee-object-id $PRINCIPAL_ID --assignee-principal-type ServicePrincipal \
  --scope $ACR_ID --output none
```

Build the image in Azure (a few minutes):

```bash
az acr build --registry $ACR --image $IMAGE .
```

If that fails with `TasksOperationsNotAllowed` (Azure does not run cloud builds on free credit), start Docker Desktop and build on your machine instead:

```bash
az acr login --name $ACR
docker build -t $ACR.azurecr.io/$IMAGE .
docker push $ACR.azurecr.io/$IMAGE
```

## 4. Key vault and keys

```bash
az keyvault create --name $KV --resource-group $RG --location $LOCATION \
  --enable-rbac-authorization true --output none

KV_ID=$(az keyvault show --name $KV --query id --output tsv)
MY_ID=$(az ad signed-in-user show --query id --output tsv)

# You may write secrets; the app may only read them
az role assignment create --role "Key Vault Secrets Officer" \
  --assignee-object-id $MY_ID --assignee-principal-type User --scope $KV_ID --output none

az role assignment create --role "Key Vault Secrets User" \
  --assignee-object-id $PRINCIPAL_ID --assignee-principal-type ServicePrincipal --scope $KV_ID --output none
```

Wait 2 minutes for the roles to apply. Then copy the keys from `.env` into the vault. Nothing is printed, and you type no key.

```bash
# Reads one value from .env
env_value() {
  .venv/Scripts/python.exe -c "import sys; from dotenv import dotenv_values; print(dotenv_values('.env').get(sys.argv[1]) or '', end='')" "$1"
}

# save_secret <name in the vault> <name in .env>
save_secret() {
  az keyvault secret set --vault-name $KV --name "$1" --value "$(env_value $2)" --output none && echo "saved $1"
}

save_secret azure-openai-api-key AZURE_OPENAI_API_KEY
save_secret openrouter-api-key OPENROUTER_API_KEY
save_secret qdrant-api-key QDRANT_API_KEY
save_secret content-safety-key CONTENT_SAFETY_KEY
save_secret langsmith-api-key LANGSMITH_API_KEY
save_secret appinsights-connection-string APPLICATION_INSIGHTS_CONNECTION_STRING
```

You should see six `saved ...` lines.

## 5. Container app with a sample page

```bash
# The "environment" is the place container apps run in (also creates the log workspace)
az containerapp env create --name $ENV_NAME --resource-group $RG --location $LOCATION --output none
```

```bash
# Microsoft's sample "hello" image on port 80: your HR app is not online yet
az containerapp create --name $APP --resource-group $RG --environment $ENV_NAME \
  --image mcr.microsoft.com/k8se/quickstart:latest \
  --user-assigned $IDENTITY_ID \
  --ingress external --target-port 80 \
  --query properties.configuration.ingress.fqdn --output tsv
```

The last line it prints is your app's address.

## 6. Turn on sign-in

Now do sections 1–6 of [Entra ID sign-in commands](entra-id-sign-in-commands.md), in this same window.

Then open the address in a private window. **You must see the Microsoft sign-in page before you continue.**

## 7. Put the real app in

```bash
# Let the app use its identity to pull from your registry
az containerapp registry set --name $APP --resource-group $RG \
  --server $ACR.azurecr.io --identity $IDENTITY_ID --output none
```

```bash
# Point each secret in the app at the key vault
SECRETS=()
for name in azure-openai-api-key openrouter-api-key qdrant-api-key content-safety-key langsmith-api-key appinsights-connection-string; do
  SECRETS+=("$name=keyvaultref:https://$KV.vault.azure.net/secrets/$name,identityref:$IDENTITY_ID")
done

az containerapp secret set --name $APP --resource-group $RG --secrets "${SECRETS[@]}" --output none
```

```bash
# Read the settings from deploy.env.yaml (empty lines are skipped)
mapfile -t VARS < <(sed -nE 's/^([A-Z_]+):[[:space:]]*"([^"]+)".*/\1=\2/p' deploy.env.yaml)
VARS+=("AZURE_CLIENT_ID=$CLIENT_ID")
printf '%s\n' "${VARS[@]%%=*}"       # shows the names only
```

```bash
# Your image, your settings, exactly 1 replica (memory and saved answers live in one process)
az containerapp update --name $APP --resource-group $RG \
  --image $ACR.azurecr.io/$IMAGE \
  --cpu 1 --memory 2Gi \
  --min-replicas 1 --max-replicas 1 \
  --set-env-vars "${VARS[@]}" --output none

az containerapp ingress update --name $APP --resource-group $RG --target-port 8501 --output none
```

## 8. Test

```bash
az containerapp logs show --name $APP --resource-group $RG --follow
```

- Open the address, sign in and ask: "How many paid annual leave days do I get?"
- You do not need to ingest again: the app reads the same Qdrant collection you already filled.
- Then test with the second user (section 7 of the sign-in guide).

## 9. Later: release a new version

Change `IMAGE` to the next tag (`v2`, `v3`), build as in section 3, then:

```bash
az containerapp update --name $APP --resource-group $RG --image $ACR.azurecr.io/$IMAGE --output none
```

## 10. Stop or delete

Stop paying for the running app (the first visit is then slow):

```bash
az containerapp update --name $APP --resource-group $RG --min-replicas 0 --output none
```

Delete what this guide created. **This cannot be undone.** Do not delete the resource group: it holds your other resources.

```bash
az containerapp delete --name $APP --resource-group $RG
az containerapp env delete --name $ENV_NAME --resource-group $RG
az acr delete --name $ACR --resource-group $RG
az keyvault delete --name $KV --resource-group $RG
az identity delete --name $IDENTITY --resource-group $RG
```

## 11. Troubleshooting

| Message or problem | Fix |
| --- | --- |
| `not registered for the Microsoft...` | Run section 1. |
| Name already taken (`ACR` or `KV`) | Change the number in section 0 and re-run it. |
| `TasksOperationsNotAllowed` | Build with Docker (section 3). |
| `Forbidden` when saving or reading secrets | Wait a few minutes for the role, then retry. |
| Page does not load after section 7 | Check the logs; the target port must be 8501. |
| `Missing required settings` in the logs | A value is empty in `deploy.env.yaml`. |
