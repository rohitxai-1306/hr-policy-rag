---
name: app-project-structure
description: The standard folder structure for Python applications, including web APIs, RAG and agent apps. Use whenever creating, scaffolding or reorganising a project structure, or deciding which folder a new file belongs in. Takes precedence over other layout guidance.
---

# App project structure

One layout for every Python app: a single `src/` folder with one folder per job,
so anyone can guess where a piece of code lives.

`src/` is itself the package. There is no second folder named after the project
inside it, and imports start with `src.` (`from src.core.config import ...`).

## The layout

Parts marked `[api]`, `[rag]` and `[agents]` are only for apps that have them.

```text
<project>/
├── src/
│   ├── main.py                    # entry point
│   ├── cli.py                     # [rag] command line commands
│   ├── api/                       # [api]
│   │   ├── dependencies.py
│   │   └── v1/
│   │       ├── router.py
│   │       └── endpoints/         # one file per route group
│   ├── core/
│   │   ├── config.py              # the only reader of settings.yaml and .env
│   │   └── settings.yaml          # non-secret settings
│   ├── utils/                     # exceptions.py, logging.py, retry.py
│   ├── schemas/                   # data shapes shared between layers
│   ├── services/                  # business logic
│   ├── ingestion/                 # [rag]
│   │   ├── pipeline.py            # load -> extract -> chunk -> embed -> save
│   │   ├── loader/                # find and open source files
│   │   ├── extraction/            # get text out of them
│   │   ├── chunking/              # split the text
│   │   └── embedding/             # turn chunks into vectors
│   ├── database/
│   │   └── repositories/          # all reading and writing of stored data
│   ├── gateway/
│   │   └── client.py              # the only place that creates outside clients
│   ├── agents/                    # [agents] agent.py, tools.py, prompt.py
│   └── workflow/                  # [agents]
│       ├── state.py
│       ├── graph.py
│       └── nodes/                 # one file per node
├── tests/                         # conftest.py, test_unit/, test_integration/, test_e2e/
├── evals/                         # [rag] or [agents]
├── .env.example                   # secret names only
├── pyproject.toml                 # made by `uv init`
└── README.md
```

## Create it

1. **Choose the parts.** Read the request and the repository, then pick from
   `--api`, `--rag` and `--agents`. Ask only if neither says what the app is.
2. **Existing project:** first move current code into its folder with `git mv`,
   and fix imports, tests and documented commands. Run the tests before and
   after; the same number must pass.
3. **Scaffold.** Preview, then create. The script adds only what is missing and
   never changes an existing file.

   ```bash
   python <this-skill>/scripts/scaffold.py <project> --api --rag --agents --dry-run
   python <this-skill>/scripts/scaffold.py <project> --api --rag --agents
   ```

4. **Rename the examples to fit.** `ask`, `answer_service`, `search_repository`
   and `pdf_loader` are RAG examples; use the app's own words.
5. **Record it.** Put the run commands in `README.md` (and `CLAUDE.md` if the
   project has one).

Done when every part chosen exists, each folder of code has `__init__.py`, the
tests pass, and the documented commands run.

## Where new code goes

| Adding | Folder |
| --- | --- |
| A route | `api/v1/endpoints/` |
| A request or response shape | `schemas/` |
| Business logic | `services/` |
| A database or search index query | `database/repositories/` |
| A client for a model or outside service | `gateway/` |
| A setting | `core/settings.yaml`, or `.env` and `.env.example` if secret |
| An exception class | `utils/exceptions.py` |
| A file format | `ingestion/loader/` and `ingestion/extraction/` |
| An agent tool or prompt | `agents/` |
| A step in the graph | `workflow/nodes/` |

## Rules

- **Imports point one way:** `api` → `services` → `workflow` → `agents` →
  `database`, `gateway`. Every layer may use `core`, `utils` and `schemas`.
  `ingestion` uses `database` and `gateway`.
- **Secrets live in `.env`**, which is never committed.
- **Stubs stay empty** (a one-line docstring) until real code is needed. Add a
  dependency only with the code that imports it.
- A very small script or one-off tool needs none of this; keep it one file.
