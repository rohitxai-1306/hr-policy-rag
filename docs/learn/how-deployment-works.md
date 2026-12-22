# How our HR app is deployed, phase by phase

## The whole story in one picture

```mermaid
flowchart TB
    P1["Phase 1<br/>Get Azure ready"] --> P2["Phase 2<br/>Give the app an ID card"]
    P2 --> P3["Phase 3<br/>Pack the app into an image"]
    P3 --> P4["Phase 4<br/>Lock the keys away"]
    P4 --> P5["Phase 5<br/>Get a web address"]
    P5 --> P6["Phase 6<br/>Put a login on the door"]
    P6 --> P7["Phase 7<br/>Move the real app in"]
    P7 --> P8["Phase 8<br/>Test, update, stop"]
```

The exact commands are in [deploy-commands.md](../commands/deploy-commands.md).

## Phase 1: Get Azure ready

- **What:** sign in and switch on the services we need.
- **Why:** Azure keeps a service off until you ask for it.
- **You get:** permission to create a registry, a key vault and a container app.

## Phase 2: Give the app an ID card

- **Service:** Managed identity (`hr-policy-identity`).
- **What:** an account for the app itself, with no password.
- **Why:** the app can prove who it is to other Azure services.
- More: [01-managed-identity.md](01-managed-identity.md)

## Phase 3: Pack the app into an image

- **Service:** Container Registry (`hrpolicyacr001`).
- **What:** `az acr build` reads the `Dockerfile` and builds image `v1`.
- **Why:** the image holds code, libraries and Python, so it runs the same everywhere.
- More: [02-container-registry.md](02-container-registry.md)

## Phase 4: Lock the keys away

- **Service:** Key Vault (`hr-policy-kv-001`), the locker.
- **What:** six keys are copied from `.env` into it.
- **Why:** keys never go into the code or the image.
- The app's ID card may only **read** them.

## Phase 5: Get a web address

- **Service:** Container Apps (`hr-policy-app`).
- **What:** create the app with a Microsoft sample page first.
- **Why:** we need the address for the login, and the HR app must not be open to everyone.

## Phase 6: Put a login on the door

- **Service:** Microsoft Entra ID.
- **What:** register the app and make a list of who may enter.
- **Why:** only chosen people can open the app.
- Commands: [entra-id-sign-in-commands.md](../commands/entra-id-sign-in-commands.md)

## Phase 7: Move the real app in

```mermaid
flowchart LR
    ACR["Registry<br/>image v1"] --> APP["Container App"]
    KV["Key Vault<br/>keys"] --> APP
    ENV["deploy.env.yaml<br/>addresses and settings"] --> APP
    ID["ID card"] -.allows.-> APP
```

- The app takes the image, the keys and the settings, and starts.
- It runs as **1 copy**, because chat memory lives inside it.

## Phase 8: Test, update, stop

- **Test:** open the address, sign in and ask an HR question.
- **Update:** change code, build `v2`, update the app.
- **Stop:** set replicas to 0 to save money.

## What happens when an employee opens the app

```mermaid
sequenceDiagram
    actor E as Employee
    participant L as Entra ID login
    participant A as HR app
    E->>L: Open the address
    L->>L: Is this person on the list?
    L->>A: Yes, let them in
    E->>A: Ask an HR question
    A-->>E: Answer with sources
```

## Two doors, two keys

| Who | How they get in | What they can reach |
| --- | --- | --- |
| Employee | Entra ID login | Only the app's web page |
| The app | Managed identity | The image and the keys |

- An employee never touches the keys or the image.

## Things that are not part of deploying

- Documents are loaded into Qdrant separately, with `python -m src.cli.ingest`.
- `docker-compose.yml` is only for trying the app on your own computer.
