# HR Policy RAG — Microsoft Entra ID sign-in commands

Puts a Microsoft sign-in in front of the app, so only the people you choose can open it. **No code changes.**
Written for a **first time** and a **free account**: follow the steps in order.

Shell: **Git Bash**. Run every block in the **same window**, top to bottom. If you open a new window, re-run section 0.

> Status: sign-in was set up once with these steps and later deleted with the app. Section 1 checks that the container app exists; if it does not, deploy the app first ([guide 12](../project-guide/12-containerization-and-container-apps.md)).

## Understand it first

When an employee opens the app:

```text
Employee opens the app address
   -> Azure Container Apps says "sign in first"
   -> Microsoft sign-in page
   -> Entra ID checks: is this person on the app's list?
        yes -> the HR app opens
        no  -> refused (error AADSTS50105)
```

| Word | Simple meaning |
| --- | --- |
| Microsoft Entra ID | Microsoft's user directory: who the people are and how they sign in. |
| Tenant | **Your** directory. A free Azure account already has one. |
| App registration | Your app's ID card: its name and the address it may return to. |
| Enterprise app (service principal) | The list of **who** may use that card. |
| Client secret | The app's password for talking to Entra ID. |
| Redirect URI | Where Microsoft sends the user after sign-in. |

## Free account: what works

| Feature | Free? |
| --- | --- |
| App registration and Microsoft sign-in | yes |
| Allow only assigned **people** | yes |
| Allow a whole **group** | **no** — needs Entra ID P1 |
| Extra sign-in step with the Microsoft Authenticator app (security defaults) | yes, and new users are asked to set it up |

- Entra ID sign-in itself costs nothing here. The container app and registry it protects can use your Azure credit.
- If you created the Azure account, you are the **Global Administrator** of your tenant, so you have the rights for every step.
- The "assigned people only" rule does **not** apply to a Global Administrator. You will always get in, so test with a second user (section 7).

## 0. Values (edit nothing, just paste)

```bash
RG=rag-foundry-rg
APP=hr-policy-app
SIGNIN_NAME=hr-policy-app-signin
```

## 1. Sign in and check the app exists

```bash
az login
```

**Switch on the Azure services first** (once per subscription, free, a few minutes). Without this you get
`Subscription ... is not registered for the Microsoft.App resource provider`.

```bash
az provider register -n Microsoft.App --wait                 # Azure Container Apps
```

```bash
az provider register -n Microsoft.ContainerRegistry --wait   # stores the app image
```

```bash
az provider register -n Microsoft.KeyVault --wait            # keeps the keys
```

```bash
# Check: each line should say "Registered"
for p in Microsoft.App Microsoft.ContainerRegistry Microsoft.KeyVault; do
  echo "$p: $(az provider show -n $p --query registrationState --output tsv)"
done
```

```bash
# Your tenant ID: the number of your directory
TENANT_ID=$(az account show --query tenantId --output tsv)

# The public address of your app
FQDN=$(az containerapp show --name $APP --resource-group $RG \
  --query properties.configuration.ingress.fqdn --output tsv)

echo "Tenant: $TENANT_ID"
echo "App:    https://$FQDN"
```

You should see a tenant ID and an address. **If the address is empty, stop:** the app is not deployed yet. Registering the
services above does not create it. Deploy it first, then run this block again.

## 2. Create the app registration (the ID card)

Run this **once**. Running it again creates a second card.

```bash
# AzureADMyOrg = only accounts from your own directory
APP_ID=$(az ad app create \
  --display-name "$SIGNIN_NAME" \
  --sign-in-audience AzureADMyOrg \
  --web-redirect-uris "https://$FQDN/.auth/login/aad/callback" \
  --enable-id-token-issuance true \
  --query appId --output tsv)

echo "App ID: $APP_ID"
```

## 3. Allow only the people on the list

```bash
# Create the enterprise app (the list)
az ad sp create --id $APP_ID
```

```bash
# Turn the list on. Without this, everyone in your directory can sign in.
az ad sp update --id $APP_ID --set appRoleAssignmentRequired=true
```

## 4. Approve reading the user's profile

With a list turned on, users cannot approve permissions themselves, so you approve once for everyone.

```bash
# 00000003-... = Microsoft Graph, e1fe6dd8-... = "User.Read" (read the signed-in user's profile)
az ad app permission add --id $APP_ID \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions e1fe6dd8-ba31-4d61-89e7-88639da4683d=Scope
```

Wait about one minute, then:

```bash
az ad app permission admin-consent --id $APP_ID
```

## 5. Turn on sign-in on the app

```bash
# Create the app's password. It stays in the variable and is not shown.
SECRET=$(az ad app credential reset --id $APP_ID \
  --display-name containerapp --years 1 --query password --output tsv)

# Give the container app the ID, the password and your directory
az containerapp auth microsoft update \
  --name $APP --resource-group $RG \
  --client-id $APP_ID \
  --client-secret "$SECRET" \
  --issuer "https://login.microsoftonline.com/$TENANT_ID/v2.0" \
  --yes

unset SECRET
```

```bash
# Send anyone who is not signed in to the Microsoft sign-in page
az containerapp auth update \
  --name $APP --resource-group $RG \
  --enabled true \
  --action RedirectToLoginPage \
  --redirect-provider azureactivedirectory \
  --require-https true
```

## 6. Put yourself on the list

```bash
# The list's ID, and your own user ID
SP_ID=$(az ad sp show --id $APP_ID --query id --output tsv)
WHO=$(az ad signed-in-user show --query id --output tsv)
```

```bash
# The row of zeros means "normal access"
az rest --method post \
  --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignedTo" \
  --body "{\"principalId\":\"$WHO\",\"resourceId\":\"$SP_ID\",\"appRoleId\":\"00000000-0000-0000-0000-000000000000\"}"
```

## 7. Test with a second user

Create a practice employee in your directory.

```bash
# Your directory's domain, for example yourname.onmicrosoft.com
DOMAIN=$(az rest --method get --uri https://graph.microsoft.com/v1.0/domains \
  --query "value[?isDefault].id" --output tsv)
echo $DOMAIN
```

```bash
# Type a temporary password and press Enter. Nothing shows while you type.
read -s -p "Temporary password: " TEST_PASSWORD; echo
```

```bash
az ad user create \
  --display-name "Test Employee" \
  --user-principal-name "test.employee@$DOMAIN" \
  --password "$TEST_PASSWORD" \
  --force-change-password-next-sign-in true

unset TEST_PASSWORD
```

Now check, using a **private browser window** each time:

1. Open `https://<your app address>` and sign in as `test.employee@...`. It should be **refused**, because they are not on the list.
2. Add them to the list:

```bash
WHO=$(az ad user show --id "test.employee@$DOMAIN" --query id --output tsv)

az rest --method post \
  --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignedTo" \
  --body "{\"principalId\":\"$WHO\",\"resourceId\":\"$SP_ID\",\"appRoleId\":\"00000000-0000-0000-0000-000000000000\"}"
```

3. Sign in again. The HR app should **open**.

## 8. See who is on the list

```bash
az rest --method get \
  --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignedTo" \
  --query "value[].{name:principalDisplayName, assignmentId:id}" \
  --output table
```

## 9. Later: remove, renew, find again

Remove a person (copy the `assignmentId` from section 8):

```bash
az rest --method delete \
  --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignedTo/PASTE_ASSIGNMENT_ID"
```

Delete the practice user when you are done testing:

```bash
az ad user delete --id "test.employee@$DOMAIN"
```

The secret lasts **1 year**. Before it expires, run the first block of section 5 again.

In a new window, get the IDs back (after section 0):

```bash
APP_ID=$(az ad app list --display-name "$SIGNIN_NAME" --query "[0].appId" --output tsv)
SP_ID=$(az ad sp show --id $APP_ID --query id --output tsv)
```

## 10. Troubleshooting

| Message | Meaning | Fix |
| --- | --- | --- |
| `not registered for the Microsoft.App resource provider` | The service is off for your subscription. | Run the register commands in section 1. |
| `App: https://` with no address | The app is not deployed. | Deploy it first. |
| `AADSTS50105` | The person is not on the list. | Add them (section 7). |
| `AADSTS50011` | The redirect address does not match. | Check the address in section 2. |
| `AADSTS700054` | ID tokens are off. | `az ad app update --id $APP_ID --enable-id-token-issuance true` |
| "Need admin approval" | Section 4 was skipped. | Run section 4. |
| `Insufficient privileges` | Your account lacks the role. | Sign in as the account that created the tenant. |
| Asked to set up Microsoft Authenticator | Security defaults. | Follow the screen; it is free. |
