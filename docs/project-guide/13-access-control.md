# 13. Access control

## Today

- The app has **no sign-in**: anyone who can open its address can use it.
- Do not put it on a public address until sign-in is added.
- The app does not know who the user is.
- Each browser session has its own chats, which are lost on page refresh.
- All users see answers from the same policy set.

## Plan: Container Apps built-in sign-in (not set up yet)

- Container Apps can require a Microsoft Entra ID sign-in before a request reaches the app.
- This needs no login code in the project.

```mermaid
flowchart LR
    E["Employee"] --> C["Container Apps sign-in"] --> D{"Assigned?"}
    D -->|yes| A["HR app"]
    D -->|no| X["Refused"]
```

## Steps

1. In the container app, open **Authentication** and add the Microsoft identity provider.
2. Set **Restrict access** to **Require authentication**.
3. In Entra ID, open the app under **Enterprise apps** > **Properties** and set **Assignment required?** to **Yes**.
4. Under **Users and groups**, add the employees or their group.
5. Grant admin consent for the app.

## Things to know

- The redirect address is `https://<app-address>/.auth/login/aad/callback`.
- Assigning a group needs Microsoft Entra ID P1 or P2.
- Global Administrators are not blocked by the assignment setting, so test with a normal account.
- A user who is not assigned sees error `AADSTS50105`.
- Keep `allowInsecure` off, so only HTTPS is accepted.
- The signed-in name arrives in the `X-MS-CLIENT-PRINCIPAL-NAME` request header, which the app does not read yet.

## Protect the other doors

- Sign-in protects only the web page, not your keys.
- Limit who can open Key Vault, the storage account, Qdrant and LangSmith.
