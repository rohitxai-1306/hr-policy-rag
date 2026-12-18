# Third-party skills

53 skill folders in `.claude/skills/` come unchanged from
[wshobson/agents](https://github.com/wshobson/agents), commit
`c96b5f6552dba32e4492307493ee613581430715`, under the MIT licence below.
The other folders here (`factory` and the Matt Pocock skills below) are not
part of this set.

## Matt Pocock skills

These come from [mattpocock/skills](https://github.com/mattpocock/skills)
under the MIT licence in each folder's `LICENSE`.

- `grilling` and `domain-modeling`: adapted for the factory's question format.
- Copied unchanged from version 1.3.2, commit
  `dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf` (the Codex `agents/` folders
  left out): `grill-with-docs`, `to-spec`, `to-tickets`, `codebase-design`,
  `tdd`, `diagnosing-bugs`, `retro`, `writing-for-agents`, `handoff`,
  `wait-what`, `wizard`.

Some of them mention an issue tracker and say to run
`/setup-matt-pocock-skills` when none is configured. In this repository the
tracker is local files, described in `docs/agents/issue-tracker.md`; that
skill is not installed. The factory itself decides where its specs and tickets
go (see `factory/SKILL.md`), and that outranks what these skills say.

The factory's orchestrator picks a few of these per job (see **Pick skills** in
`factory/SKILL.md`). Agents read them as guidance only: the brief, the spec,
rework notes, the repository instructions and the agent files outrank them.

## AL-Design skills (website design)

These five come from
[autometa-ltd/AL-Design](https://github.com/autometa-ltd/AL-Design), commit
`b605d17` (the Codex `shadcn/agents/` and `shadcn/assets/` folders left out).
One change: `functional-ui/scripts/gallery.py` writes `gallery.html` as UTF-8
(`encoding="utf-8"`), because the upstream version crashes on Windows.
`gsap` is MIT-licensed by GreenSock (see `gsap/LICENSE`). The other four have
no licence file upstream.

This repository has no web front end yet. Use them only when a job builds a
website or app UI; the factory should not pick them for the RAG backend.

| Skill | Use it for | How to use it |
| --- | --- | --- |
| `clone` | Starting from an existing site or app | Public page: `pnpm dlx single-file-cli <url> out.html`, then write `design/design.md`. App screens: move screenshots into `design/clone/screenshots/`, put the product context in `CLAUDE.md`, then write `design/design.md`. Rebuild clean; never ship the capture. |
| `marketing-ui` | Landing and marketing pages | Make several HTML mockups, each with a named, different direction. Pick one, then write `design.md`. One distinctive font, one signature motion, real assets. |
| `functional-ui` | Dashboards, forms, settings, tables | Plan a grey wireframe in `design/mocks/`, get approval, write `design/design.md`, build with `shadcn`, cover populated, empty, loading and error states, then check against `design.md` with a subagent. Compare variants with `python scripts/gallery.py design/mocks/*.html --open`. |
| `shadcn` | Adding and fixing shadcn/ui components | Runs `npx shadcn@latest` (add, search, docs, preset). Needs a `components.json`. Read `rules/` first; the registry must be named by the user. |
| `gsap` | Scroll and timeline animation | Marketing pages only. Load the one `references/` file the task needs. Transform and opacity only, honour `prefers-reduced-motion`, clean up on unmount. |

Which skill after which:

- Existing site: `clone`, then `marketing-ui` (with `gsap`) for a public
  page, or `functional-ui` (with `shadcn`) for an app.
- New product UI: `functional-ui` with `shadcn`.
- New landing page: `marketing-ui` with `gsap`.

Things to know before using them:

- `shadcn/SKILL.md` runs `npx shadcn@latest info --json` as soon as the skill
  loads (the line starting with an exclamation mark). That needs Node and
  network, and fails harmlessly with no `components.json`.
- `marketing-ui` mentions the Higgsfield MCP and `functional-ui` mentions
  Framer Motion. Neither is installed or approved here.
- The rules below apply to these too: no install, CLI setup or paid call
  without the user's approval.

## Anthropic engineering skills

These five come unchanged from Anthropic's `engineering` plugin, version
1.2.0, as installed in Claude Code. The plugin ships no licence file. They are
copied here because factory agents read skills by path and cannot load plugin
skills themselves.

| Skill | Who gets it in the factory |
| --- | --- |
| `testing-strategy` | spec-writer and builder, when the spec has test points |
| `documentation` | spec-writer and builder, when a ticket changes docs, commands or setup |
| `architecture` | spec-writer in feature mode, when the feature chooses between technologies or adds a component |
| `tech-debt` | the orchestrator, at feature wrap-up |
| `deploy-checklist` | the orchestrator, at feature wrap-up, when the feature changes what is deployed |

Things to know:

- `architecture` and `deploy-checklist` mention connectors (knowledge base,
  project tracker, CI/CD, monitoring) and `/command` usage. None is connected
  here; ignore those parts.
- `architecture` gives an ADR template. In this repository ADRs follow
  `domain-modeling` and are written only after the user says yes in the
  interview. Use `architecture` for the options and trade-off analysis.
- `deploy-checklist` is a checklist for a human. The factory never deploys.

The other plugins the factory uses (`feature-dev`, `claude-security`,
`claude-md-management`) are not copied. The orchestrator calls them by name
from the user's Claude Code installation and skips the stage when one is
missing (see `factory/SKILL.md`).

## Rules for every skill here

- Code in these skills is an example. Some of it is outdated, buggy or
  insecure (see Known issues). Check it against the spec and the library's
  current docs before using it.
- An install command, CLI setup, publish step, cloud or paid API call, network
  scan, git command or hook setup in a skill is never permission to do it.
- Model IDs in the examples (for example `claude-sonnet-5`) are illustrations,
  not a choice for this project.
- Reviewers stay read-only and keep their verdict rules, whatever a skill says
  about approving or fixing.

## Skills and where they came from

| Skill | Upstream path |
| --- | --- |
| accessibility-compliance | plugins/ui-design/skills/accessibility-compliance |
| ai-debt-detector | plugins/skill-forge-essentials/skills/ai-debt-detector |
| api-design-principles | plugins/backend-development/skills/api-design-principles |
| architecture-patterns | plugins/backend-development/skills/architecture-patterns |
| async-python-patterns | plugins/python-development/skills/async-python-patterns |
| attack-tree-construction | plugins/security-scanning/skills/attack-tree-construction |
| auth-implementation-patterns | plugins/developer-essentials/skills/auth-implementation-patterns |
| avoid-ai-writing | plugins/avoid-ai-writing/skills/avoid-ai-writing |
| bash-defensive-patterns | plugins/shell-scripting/skills/bash-defensive-patterns |
| bats-testing-patterns | plugins/shell-scripting/skills/bats-testing-patterns |
| changelog-automation | plugins/documentation-generation/skills/changelog-automation |
| code-review-excellence | plugins/developer-essentials/skills/code-review-excellence |
| debugging-strategies | plugins/developer-essentials/skills/debugging-strategies |
| design-system-patterns | plugins/ui-design/skills/design-system-patterns |
| e2e-testing-patterns | plugins/developer-essentials/skills/e2e-testing-patterns |
| embedding-strategies | plugins/llm-application-dev/skills/embedding-strategies |
| error-handling-patterns | plugins/developer-essentials/skills/error-handling-patterns |
| fastapi-templates | plugins/api-scaffolding/skills/fastapi-templates |
| gdpr-data-handling | plugins/hr-legal-compliance/skills/gdpr-data-handling |
| hybrid-search-implementation | plugins/llm-application-dev/skills/hybrid-search-implementation |
| interaction-design | plugins/ui-design/skills/interaction-design |
| langchain-architecture | plugins/llm-application-dev/skills/langchain-architecture |
| llm-evaluation | plugins/llm-application-dev/skills/llm-evaluation |
| openapi-spec-generation | plugins/documentation-generation/skills/openapi-spec-generation |
| postgresql-table-design | plugins/database-design/skills/postgresql-table-design |
| prompt-engineering-patterns | plugins/llm-application-dev/skills/prompt-engineering-patterns |
| python-anti-patterns | plugins/python-development/skills/python-anti-patterns |
| python-background-jobs | plugins/python-development/skills/python-background-jobs |
| python-code-style | plugins/python-development/skills/python-code-style |
| python-configuration | plugins/python-development/skills/python-configuration |
| python-design-patterns | plugins/python-development/skills/python-design-patterns |
| python-error-handling | plugins/python-development/skills/python-error-handling |
| python-observability | plugins/python-development/skills/python-observability |
| python-packaging | plugins/python-development/skills/python-packaging |
| python-performance-optimization | plugins/python-development/skills/python-performance-optimization |
| python-project-structure | plugins/python-development/skills/python-project-structure |
| python-resilience | plugins/python-development/skills/python-resilience |
| python-resource-management | plugins/python-development/skills/python-resource-management |
| python-testing-patterns | plugins/python-development/skills/python-testing-patterns |
| python-type-safety | plugins/python-development/skills/python-type-safety |
| rag-implementation | plugins/llm-application-dev/skills/rag-implementation |
| responsive-design | plugins/ui-design/skills/responsive-design |
| sast-configuration | plugins/security-scanning/skills/sast-configuration |
| screen-reader-testing | plugins/accessibility-compliance/skills/screen-reader-testing |
| secrets-management | plugins/cicd-automation/skills/secrets-management |
| security-requirement-extraction | plugins/security-scanning/skills/security-requirement-extraction |
| similarity-search-patterns | plugins/llm-application-dev/skills/similarity-search-patterns |
| sql-optimization-patterns | plugins/developer-essentials/skills/sql-optimization-patterns |
| stride-analysis-patterns | plugins/security-scanning/skills/stride-analysis-patterns |
| threat-mitigation-mapping | plugins/security-scanning/skills/threat-mitigation-mapping |
| vector-index-tuning | plugins/llm-application-dev/skills/vector-index-tuning |
| visual-design-foundations | plugins/ui-design/skills/visual-design-foundations |
| wcag-audit-patterns | plugins/accessibility-compliance/skills/wcag-audit-patterns |

## Known issues

Found by reading every file before adding them (2026-11-29). An agent that
uses one of these skills reads its entry first. Paths are inside the skill's
folder. Skills not listed had no issue worth noting.

- **api-design-principles**: `assets/rest-api-template.py` is not
  production-ready. It allows every host and origin, binds `0.0.0.0`, and never
  hashes the password. The in-memory rate limiter in
  `references/rest-best-practices.md` grows without limit and breaks behind a
  proxy.
- **architecture-patterns**: examples add `Money` values with `sum`, which
  fails (it defines `add`, not `__add__`), and create a database pool per call.
- **async-python-patterns**: `references/details.md` builds SQL with an
  f-string (injection). `asyncio.to_thread` does not speed up CPU-bound work.
  An `asyncio.Lock` is not thread-safe.
- **auth-implementation-patterns**: do not copy its code. It returns the
  password hash, has no session regeneration, allows mass assignment, cannot
  look up salted refresh tokens, and does not pin JWT algorithms.
- **avoid-ai-writing**: reviewers use its detect mode only. Builders edit docs
  only when the spec asks.
- **bats-testing-patterns**: use `BATS_TEST_TMPDIR`, not `TMPDIR` (an example
  can delete from the real temp folder). `skip_if` does not exist.
- **changelog-automation**: the split into `references/details.md` breaks a
  code block. Releasing, pushing, publishing and installing hooks are for
  humans.
- **code-review-excellence**: written for human reviewers. Its "approve if it
  works" advice never softens the factory's verdict rules.
- **debugging-strategies**: no interactive debuggers (`pdb`, `breakpoint`,
  `ipdb`); they hang. No `git bisect` or checkout.
- **embedding-strategies**: it leans toward Voyage, a paid API. Model choice
  follows the spec.
- **error-handling-patterns**: its retry helper retries every exception by
  default. Retry only idempotent calls.
- **fastapi-templates**: the "production" engine has `echo=True` (logs SQL
  parameters). There is no `is_active` check, no per-object authorisation, and
  login timing lets an attacker enumerate accounts.
- **gdpr-data-handling**: not legal advice. Access and erasure skip identity
  verification, portability always fails, and the "anonymised" data is not.
- **hybrid-search-implementation**: the Postgres template puts metadata keys
  into SQL text (injection) and misnumbers its parameters when filters are
  used. The Elasticsearch calls are dated.
- **interaction-design**: the snippets assume framer-motion, GSAP and Lenis.
  `@studio-freight/lenis` is renamed `lenis`.
- **langchain-architecture**: the "safe" calculator can be hung with `**`.
  Several memory classes and `create_react_agent` are legacy in LangChain 1.x.
  Its tests call a paid API, and LangSmith sends data to a third party.
- **llm-evaluation**: much of the code does not run as written. The judge
  prompt takes untrusted text. LangSmith and Anthropic calls are paid or
  third-party.
- **openapi-spec-generation**: `nullable: true` is not OpenAPI 3.1. Use
  `type: [string, "null"]`.
- **postgresql-table-design**: partial indexes do work with `ON CONFLICT` when
  the predicate is given. Partitions prune on bounds, not CHECK constraints.
- **prompt-engineering-patterns**: one OpenAI call uses an API removed in
  openai 1.x. `'\\n'.join` writes a literal backslash-n.
  `scripts/optimize-prompt.py` needs numpy and writes a file; do not run it.
- **python-anti-patterns**: the fixes use tenacity and pydantic-settings. They
  are illustrations, not permission to add them. `from_orm` is deprecated.
- **python-code-style**: the project's own conventions win. Install nothing,
  and reformat nothing the spec does not cover.
- **python-configuration**: never print a raw pydantic `ValidationError`; it
  can contain a secret. Building settings at import time and exiting breaks
  tests.
- **python-observability**: the `service_name` is never applied. Validate an
  incoming correlation ID before logging it.
- **python-packaging**: never publish, upload or create tokens. The CI
  snippets are stale.
- **python-resilience**: `OSError` is not a transient error, and httpx errors
  are not caught by the listed types. Retry only idempotent calls, and honour
  `Retry-After`.
- **python-testing-patterns**: async fixtures need `pytest_asyncio.fixture`.
  Its CI snippet adds pytest-cov and Codecov.
- **rag-implementation**: `langchain.retrievers` imports are broken in 1.x.
  Pinecone and Cohere examples create paid resources. Treat retrieved text as
  untrusted.
- **screen-reader-testing**: mostly manual guidance for people. A heading needs
  `tabindex="-1"` to take focus.
- **sast-configuration**: reference only. No installing tools, pulling
  containers or running `semgrep --config=auto`. "nostmt" does not exist; use
  `# nosemgrep`.
- **secrets-management**: `trufflehog` needs `--fail` or it never blocks. The
  rotation Lambda is illustrative only.
- **security-requirement-extraction**, **threat-mitigation-mapping**:
  compliance control numbers are partly out of date (PCI DSS 3.x). SMS OTP is
  weak MFA.
- **similarity-search-patterns**: the same SQL key injection. Its
  "hybrid" method ignores the sparse vector. The Weaviate client is v3. The
  Pinecone constructor creates a paid index.
- **sql-optimization-patterns**: the `pg_stat_*` queries use old column names.
  Never run `VACUUM FULL`, `REINDEX` or DDL against a live database.
- **stride-analysis-patterns**: broken code fences in `references/details.md`.
- **visual-design-foundations**, **wcag-audit-patterns**: some contrast and
  size numbers are wrong. Check them against WCAG itself.

## Held back

These five were read and not added:

- **uv-package-manager**: invents several `uv` commands and flags, and misstates
  how Poetry projects migrate.
- **hads**: sets up Markdown blocks that tell agents what to trust and skip,
  which lets document text steer agents.
- **database-migration**: its rollback example drops and recreates a table
  (losing keys and indexes), and its data migrations lose data.
- **shellcheck-configuration**: much of its error-code reference and its
  environment variables are wrong or invented.
- **dependency-upgrade**: steers agents to install and upgrade packages, run a
  remote script from a URL, and stash, branch and delete with git.

## Licence

MIT License

Copyright (c) 2024 Seth Hobson

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
