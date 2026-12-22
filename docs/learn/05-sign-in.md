# Sign-in (Entra ID), in simple words

**Think of it as the watchman at the door.** He checks who you are and whether your name is on the list.

```mermaid
flowchart LR
    E["Employee"] --> W["Watchman<br/>(Entra ID)"]
    W -->|"name on the list"| APP["HR app"]
    W -->|"not on the list"| NO["Refused"]
```

## Words you see in the portal

| Word | Simple meaning |
| --- | --- |
| App registration | The app's card with the watchman |
| Users and groups | The list of who may enter |
| Assignment required | "Only people on the list" is switched on |
| Authentication (on the Container App) | The switch that puts the watchman at the door |

## Add a new employee

- Open **Users and groups** and choose **Add user/group**.

## Remember

- A Global Administrator always gets in, even if not on the list.
- So test with a second, normal user.

## See it in the portal

- **Entra ID** > **Enterprise applications** > `hr-policy-app-signin` > **Users and groups**
