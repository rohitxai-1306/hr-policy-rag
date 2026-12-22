# Key Vault, in simple words

**Think of it as a locker.** Your app's passwords stay inside it.

```mermaid
flowchart LR
    ENV[".env on your PC"] -->|"copied once"| KV["Locker<br/>(hr-policy-kv-001)"]
    APP["Your HR app"] -->|"shows its ID card,<br/>reads only"| KV
```

## A secret has a name and a value

| Part | Meaning | Example |
| --- | --- | --- |
| Name | The label on the box | `qdrant-api-key` |
| Value | What is inside the box | the real password, kept hidden |

## The three things under "Objects"

| Item | Simple meaning | Do we use it? |
| --- | --- | --- |
| **Secrets** | Text you must hide, such as a password or API key. You can read it back. | **Yes**, all six |
| **Keys** | A special lock-and-key kept inside the locker, used to scramble (encrypt) data. The locker uses it for you and never hands it out. | No |
| **Certificates** | An identity proof for a website, used for HTTPS. | No |

## "API key" is not the same as "Keys"

- An **API key** (for Qdrant or OpenRouter) is just a long password, so we store it under **Secrets**.
- The **Keys** menu is only for encryption keys.

## Our six secrets

`azure-openai-api-key`, `openrouter-api-key`, `qdrant-api-key`, `content-safety-key`, `langsmith-api-key`, `appinsights-connection-string`

## See it in the portal

- **Key vaults** > `hr-policy-kv-001` > **Objects** > **Secrets**
