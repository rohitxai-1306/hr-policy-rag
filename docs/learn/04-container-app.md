# Container App, in simple words

**Think of it as the office where your app works.** Azure gives it a desk and a web address.

```mermaid
flowchart LR
    ACR["Store room<br/>image v1"] --> APP["Container App<br/>hr-policy-app"]
    KV["Locker<br/>keys"] --> APP
    E["Employee"] -->|"web address"| APP
```

## Words you see in the portal

| Menu | Simple meaning |
| --- | --- |
| Overview | Is it running, and what is its address |
| Revisions and replicas | A saved copy of each version, and how many are running |
| Scale | The smallest and largest number of copies (ours: 1 and 1) |
| Secrets | Pointers to the keys in Key Vault |
| Authentication | The login door |
| Log stream (under Monitoring) | What the app is saying right now, including errors |

## Why only 1 copy

- Chat memory and saved answers live inside the running copy.

## Stop and Delete

- **Stop** switches the app off.
- **Delete** removes it for good.

## See it in the portal

- **Container Apps** > `hr-policy-app`
