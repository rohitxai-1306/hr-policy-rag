# Software Factory

One Claude Code skill, eight subagents (plus two from the `feature-dev` plugin), Markdown handoffs and one HTML
dashboard. You type `/factory <feature>`. Claude interviews you once until you
confirm a short brief, writes a spec for the whole feature, and splits it into
small tickets you approve. Then each ticket runs as its own job: a spec, a
build on its own branch, five reviews, and a merge or a hand-back to you.
After the last ticket a wrap-up looks back over the whole feature and feeds
what it finds into the next loop.

```
FEATURE LEVEL (once per feature)
feature → grill with docs → you confirm the brief
        → code-architect (feature-dev) → architecture.md
        → spec-writer, feature mode (to-spec) → feature-spec.md
        → tickets (to-tickets) → you approve the tickets
        → glossary and ADR edits merged into base

TICKET LEVEL (once per ticket, next ready ticket first)
ticket → setup → pick skills → code-explorer (feature-dev) → spec-writer, ticket mode → builder (tdd)
       → [security · ux · ui · code · bugs]
             ▲                          │
             └─ any CHANGES (2 reworks) ◄┤
                                         ▼ all PASS
       merge into base ◄── APPROVE ── approver ── ESCALATE → needs-human
       → ticket done → next ready ticket

AFTER THE LAST TICKET (wrap-up)
tech-debt, deploy-checklist and CLAUDE.md lessons (claude-md-management) → wrap-up.md
you pick: a claude-security scan · CLAUDE.md lines · backlog items
scan findings → new tickets → back to TICKET LEVEL
backlog items → a later feature (/factory next)
then you run /retro, and the fixes it suggests (writing-for-agents)
```

## How it works

- The Claude Code session that runs `/factory` is the **orchestrator**. It
  spawns the agents, checks each handoff, and is the only writer of
  `feature.json`, `job.json` and the status lines of the tickets.
- **Feature level.** Every feature starts with **Grill with Docs** in the
  conversation, using the `grilling` and `domain-modeling` skills. The
  orchestrator reads the code and docs, asks only what needs your decision
  (each question with a recommended answer), agrees the **test points** with
  you, and shows a short brief. Nothing else runs until you confirm it.
- The `spec-writer` agent then writes `feature-spec.md` in **feature mode**,
  following the `to-spec` skill: user stories, decisions, test points and
  scope for the whole feature.
- The orchestrator follows `to-tickets` with you: thin slices that each work
  end to end, in order, each naming the tickets that block it. You approve
  them, and they are written to `factory/features/<feature-id>/tickets/`.
- Glossary and ADR edits from the interview are committed on the feature
  branch and merged into the base branch before the first job.
- **Ticket level.** The orchestrator takes the next ready ticket (every ticket
  it is blocked by is done) and runs it as a job on a `factory/<job-id>`
  branch in its own git worktree at `.claude/worktrees/<job-id>/`, cut from
  the base branch. Your checkout is only touched by merges.
- The `spec-writer` writes the job's `spec.md` in **ticket mode**. The
  `builder` builds it test first (`tdd`), or reproduces a bug first
  (`diagnosing-bugs`), runs the checks and commits.
- Before the spec, the `feature-dev:code-explorer` agent maps the code the
  ticket touches into `explore.md`, which the spec-writer and builder start
  from. At feature level, `feature-dev:code-architect` writes
  `architecture.md` the same way.
- The five reviewers run in parallel against the same commit. `reviewer-bugs`
  hunts only for correctness bugs and reports a finding only when it can show
  the failing input and is at least 80% sure. If any asks for
  changes, the builder is resumed and a new round starts: at most two reworks,
  so three review rounds per job.
- When all five pass, the approver checks the evidence, the brief, the ticket
  and the commit. `APPROVE` merges locally if your checkout is clean and on the
  base branch, and the next ticket starts. Anything else becomes
  `needs-human`, with the branch and worktree left in place, and the feature
  pauses there. Nothing is ever pushed.
- **Wrap-up.** When the last ticket is merged, the orchestrator drafts
  tech-debt items (`tech-debt`), CLAUDE.md lessons
  (`claude-md-management:revise-claude-md`) and, when the feature changes
  what is deployed, `deploy-checklist.md`. It asks you once: run a
  `claude-security` scan of the feature's change, which lines to add to
  `CLAUDE.md`, and which items to add to `factory/backlog.md`. Confirmed scan
  findings become new tickets of the same feature, so the loop runs again.
- Plugin stages (`feature-dev`, `claude-security`, `claude-md-management`)
  come from your Claude Code plugins. If one is missing, the factory writes a
  `Skipped:` line and carries on.
- **Learn.** When the wrap-up is done, run `/retro` in the same session.
  It suggests changes to the agents' environment (checks, rules, `CLAUDE.md`)
  so the next feature goes better; `writing-for-agents` is its style guide.
- A library of skills lives in `.claude/skills/` (see `THIRD_PARTY.md`
  there). The orchestrator picks a few for each job, records them in
  `job.json` under `skills`, and passes their paths in each prompt. They are
  guidance; the brief, the specs and the ticket come first.
- Every report opens with a `## Summary` of 3 to 5 short bullets and ends with
  a `## Flow` section: a Mermaid flowchart that the dashboard draws.
- `job.json` also records the risk (from the brief), start and end time, and
  `cost_usd`, which `python factory/cost.py <job-id>` adds up from the agents'
  Claude Code transcripts at API prices. On a subscription it shows where the
  effort went, not your bill.

## Files

| File | Written by | First line |
| --- | --- | --- |
| `features/<id>/feature.json` | orchestrator | stage, waiting, blocker |
| `features/<id>/feature-brief.md` | orchestrator, with you | the brief you confirmed |
| `features/<id>/architecture.md` | orchestrator, from `feature-dev:code-architect` | |
| `features/<id>/feature-spec.md` | spec-writer, feature mode | |
| `features/<id>/tickets/<NN>-<slug>.md` | orchestrator, with you | `Status:` and `Job:` near the top |
| `jobs/<id>/job.json` | orchestrator | stage, round, reviewer statuses, blocker |
| `jobs/<id>/feature-brief.md`, `ticket.md` | orchestrator | copies of the feature's |
| `features/<id>/wrap-up.md` | orchestrator | wrap-up drafts and your choices |
| `features/<id>/security-scan.md`, `deploy-checklist.md` | orchestrator | when you run them |
| `jobs/<id>/explore.md` | orchestrator, from `feature-dev:code-explorer` | |
| `jobs/<id>/spec.md` | spec-writer, ticket mode | |
| `jobs/<id>/build.md` | builder | `STATUS: READY` or `STATUS: BLOCKED` |
| `jobs/<id>/round-N/review-{security,ux,ui,code,bugs}.md` | 5 reviewers | `VERDICT: PASS` or `VERDICT: CHANGES` |
| `jobs/<id>/decision.md` | approver | `APPROVE` or `ESCALATE` |
| `jobs/<id>/rework-N.md` | you | your feedback from `/factory rework` |

`factory/features/` and `factory/jobs/` are gitignored. The workflow is
`.claude/skills/factory/SKILL.md`; each agent is one file in
`.claude/agents/`. Edit them to change the factory.

## Commands

```
/factory <feature>               grill, feature spec, tickets, then build every ticket
/factory next [feature-id]       continue a feature, or start the first unchecked item in factory/backlog.md
/factory approve <job-id>        you approve a needs-human job; merge it and continue the feature
/factory rework <job-id> <note>  send a needs-human job back through build and review
```

Skills you can run yourself at any time:

```
/grill-with-docs      the interview, without the factory
/to-spec  /to-tickets the feature spec and the tickets, without the factory
/tdd  /diagnosing-bugs  /codebase-design
/retro                after a feature, find what to improve
/handoff              save a note so a new session can continue
/wait-what            the last answer again, in simple words
/wizard               a guided script for setup only you can do
```

A long feature fills a session's context. Between tickets, run `/handoff`,
clear, and continue with `/factory next <feature-id>`.

Run several features at once by opening one Claude Code session per feature.
Jobs that touch the same files conflict once the first one merges. The
approver escalates the second; send it back with
`/factory rework <job-id> bring the branch up to date with <base> and resolve the conflicts`.
If a session ends mid-job, `/factory approve` or `/factory rework` on that job
asks you to confirm, then picks it up. If it ends during the interview or the
tickets, `/factory next <feature-id>` picks the feature up.

## Before the first feature

- The repository needs git with at least one commit, and `/factory/jobs/`,
  `/factory/features/` and `/.claude/worktrees/` in `.gitignore`.
- Commit `.claude/` and `factory/` on the base branch.
- Put the setup, test, lint, build and type-check commands in `CLAUDE.md`.
  The agents carry nothing repo-specific and read them from there.

## Dashboard

```
cd factory
python -m http.server 8000
```

Open <http://localhost:8000/dashboard.html>. (In the Claude desktop app, the
`factory-dashboard` entry in `.claude/launch.json` starts the same server.)

- One card per ticket job, in seven columns: Setup, Spec, Build, Review,
  Approve, Needs human, Merged. The feature-level steps happen in the
  conversation and have no column.
- Each card shows the job, its feature and ticket, the branch and commit, the
  reviewer chips per round (four for jobs from before the bugs lens), and the risk, cost and time.
- Click a card to read its brief, ticket, spec, build report, reviews and
  decision.

## Example

```
/factory Add PDF upload and search to the app
```

1. Claude asks, say, the largest PDF to accept and whether search returns
   pages or whole files, recommending an answer for each. It proposes test
   points such as "call `search()` with a question and check the pages it
   returns". You answer, it shows the brief, and you confirm.
2. The spec-writer writes `feature-spec.md`. Claude proposes three tickets:
   01 add pytest and a PDF loader, 02 search over loaded pages (blocked by 01),
   03 an upload command (blocked by 01). You approve them.
3. Job `001-pdf-loader` builds ticket 01: spec, a failing test, the code,
   five reviews. The approver escalates it because it adds a dependency; you
   run `/factory approve 001-pdf-loader`, it merges, and ticket 02 starts.
4. When ticket 03 has merged, the wrap-up proposes two backlog items and a
   CLAUDE.md line, and recommends a security scan. You pick them; the scan
   finds one issue, which becomes ticket 04 and runs like the others.
5. Then the feature is done. You run `/retro`, and it
   suggests, for example, a lint check for a mistake the builder made twice.
