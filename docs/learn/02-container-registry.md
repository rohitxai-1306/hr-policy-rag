# Container Registry, in simple words

**Think of it as a store room for your app's images.**

```mermaid
flowchart LR
    CODE["Your code<br/>+ Dockerfile"] -->|"az acr build"| ACR["Store room<br/>(hrpolicyacr001)"]
    ACR -->|"image v1"| APP["Your HR app<br/>(Container App)"]
```

## What is an image?

- It is one package with your code, libraries and Python inside.
- The app runs the same way wherever this package runs.

## Versions

- `v1` is the first version.
- When your code changes, build `v2`.
- `v1` stays, so you can go back if `v2` has a problem.

## Who can use it

- The app downloads images with its ID card ([managed identity](01-managed-identity.md)).

## See it in the portal

- **Container registries** > `hrpolicyacr001` > **Services** > **Repositories** > `hr-policy-app`
