# Managed identity, in simple words

**Think of it as your app's ID card.** The app shows the card, and Azure lets it in. No password.

```mermaid
flowchart LR
    APP["Your HR app"] --> ID["ID card<br/>(hr-policy-identity)"]
    ID -->|"1. get the app image"| ACR["Store room<br/>(Container Registry)"]
    ID -->|"2. read the keys"| KV["Locker<br/>(Key Vault)"]
```

## What the card allows

| Permission | Simple meaning |
| --- | --- |
| `AcrPull` | Take the app image from the store room. |
| `Key Vault Secrets User` | Read the keys in the locker. |

## What the card does not allow

- It cannot change or delete the keys.
- It cannot add or delete images.

## Why use it

- There is no password to type or leak.

## See it in the portal

- **Managed Identities** > `hr-policy-identity` > **Azure role assignments**
