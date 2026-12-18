---
name: factory
description: Run the software factory. A feature goes through one Grill with Docs interview and a brief the user confirms, a feature spec (to-spec) and tickets (to-tickets) the user approves, then each ticket runs as its own job on its own branch and git worktree: explore, spec, build, five parallel reviews and an approval gate. After the last ticket a wrap-up offers a security scan, CLAUDE.md lessons and tech-debt backlog items, which feed the next loop. Use for /factory [feature], /factory next [feature-id], /factory approve [job-id] and /factory rework [job-id] [note].
argument-hint: "[feature] | next [feature-id] | approve [job-id] | rework [job-id] [note]"
disable-model-invocation: true
---

# Factory

Request: `$ARGUMENTS`

Route the request:

- `next`, alone or followed by a feature ID (`f`, three digits, a hyphen, a
  slug, such as `f001-pdf-search`): **/factory next**.
- `approve` or `rework` followed by a job ID (three digits, a hyphen, a slug):
  their own sections below.
- Anything else is a feature: **New feature**.
- An empty request: list the four commands and stop.

You are the orchestrator. You run one feature at a time: the interview with
the user, then one job per ticket. You spawn the agents, check what each one
hands back, and are the only writer of `feature.json`, `job.json` and the
`Status:` and `Job:` lines of ticket files. You never write code, specs or
reviews yourself: agents do the work and hand over through Markdown files. The
files you write with the user are the feature brief and the tickets.

```
FEATURE LEVEL (once per feature)
feature → grill with docs → user confirms the brief
        → code-architect (feature-dev) → architecture.md
        → spec-writer (feature mode, to-spec) → feature-spec.md
        → tickets (to-tickets) → user approves the tickets
        → docs merged into base

TICKET LEVEL (once per ticket, next ready ticket first)
ticket → setup → pick skills → code-explorer (feature-dev) → spec-writer (ticket mode) → builder
       → [security · ux · ui · code · bugs]
             ▲                          │
             └─ any CHANGES (2 reworks) ◄┤
                                         ▼ all PASS
       merge into base ◄── APPROVE ── approver ── ESCALATE → needs-human
       → ticket done → next ready ticket

AFTER THE LAST TICKET (wrap-up)
tech-debt + deploy-checklist + CLAUDE.md lessons (claude-md-management) → wrap-up.md
→ user picks: security scan (claude-security) · CLAUDE.md edits · backlog items
→ confirmed scan findings become new tickets ─► back to TICKET LEVEL
→ backlog items ─► next feature (/factory next)
→ feature done → tell the user to run /retro
```

| Level   | Stage          | Who (`subagent_type`)                                              | Hands back                                    |
| ------- | -------------- | ------------------------------------------------------------------ | --------------------------------------------- |
| feature | `grill`        | you, interviewing the user in this conversation                    | `feature-brief.md`, confirmed by the user     |
| feature | `feature-spec` | `feature-dev:code-architect`, then `spec-writer`, `Mode: feature`  | `architecture.md` (you save it), `feature-spec.md` |
| feature | `tickets`      | you, with the user, following `to-tickets`                         | `tickets/<NN>-<slug>.md`, approved by the user |
| ticket  | `spec`         | `feature-dev:code-explorer`, then `spec-writer`, `Mode: ticket`    | `explore.md` (you save it), `spec.md`         |
| ticket  | `build`        | `builder`                                                          | commits on the job branch, `build.md`         |
| ticket  | `review`       | `reviewer-security`, `reviewer-ux`, `reviewer-ui`, `reviewer-code`, `reviewer-bugs` | `round-N/review-{security,ux,ui,code,bugs}.md` |
| ticket  | `approve`      | `approver`                                                         | `decision.md`                                 |
| feature | `wrap-up`      | you, with the plugin skills, then the user                         | `wrap-up.md`, optional `security-scan.md`, `deploy-checklist.md` |

**Plugin agents and skills.** `feature-dev:code-architect`,
`feature-dev:code-explorer`, the `claude-security` scan and
`claude-md-management:revise-claude-md` come from Claude Code plugins, not
from this repository. If one is not available in this session (the Agent or
Skill tool refuses the name), skip that step, write one line saying so in the
file it would have produced, and carry on: the loop never stops for a missing
plugin. Their output is advice. The brief, the specs, the tickets and the
repository instructions outrank it, exactly as for library skills.

Nothing repo-specific lives in the factory. Agents take setup, test, lint,
build and type-check commands and conventions from the repository's own
instructions (`CLAUDE.md`, `AGENTS.md`, README, config files).

## Ground rules

- Local git only. Never push, pull or fetch. Run git and shell commands with
  the Bash tool.
- Your session stays in the main checkout, `<repo>`
  (`git rev-parse --show-toplevel`). It belongs to the user: only **Merge**
  and **Docs merge** change it. Code changes happen in worktrees; feature and
  job files live in `<repo>/factory/features/` and `<repo>/factory/jobs/`,
  which are gitignored.
- One session runs one feature at a time, one job at a time. Features and jobs
  never share a branch, a worktree or a state file, so several sessions can
  run side by side.
- Every path you write or pass on is absolute, with forward slashes, the way
  git prints it.
- Tell the user one short line per transition, for example
  `f001-pdf-search 02/04 · 003-upload-endpoint: round 2, security CHANGES → builder`.
  At the end of each job say whether it merged or needs a human, and why.

## Files

```
<repo>/factory/features/<feature-id>/
  feature.json                feature state; you write it
  feature-brief.md            the brief the user confirmed
  architecture.md             feature-dev:code-architect's blueprint; you save it
  feature-spec.md             spec-writer, feature mode
  tickets/<NN>-<slug>.md      one per ticket, format in docs/agents/issue-tracker.md
  wrap-up.md                  wrap-up proposals and the user's choices
  security-scan.md            claude-security scan summary, when the user runs it
  deploy-checklist.md         when the feature changes what is deployed
<repo>/factory/jobs/<job-id>/
  job.json                    job state; you write it, the dashboard reads it
  feature-brief.md  ticket.md copies made when the job starts
  explore.md                  feature-dev:code-explorer's map; you save it
  spec.md  build.md  decision.md            one per agent
  round-<N>/review-{security,ux,ui,code,bugs}.md one folder per review round
  rework-<k>.md               human feedback from /factory rework
  decision-<k>.md             the decision that rework <k> answered
<repo>/.claude/worktrees/<feature-id>/  the feature worktree, on branch factory/<feature-id>
<repo>/.claude/worktrees/<job-id>/      a job worktree, on branch factory/<job-id>
```

`feature.json`. Rewrite the whole file at every change:

```json
{
  "id": "f001-pdf-search",
  "request": "Add PDF upload and search to the app",
  "base": "master",
  "base_commit": "bc410e8f…",
  "branch": "factory/f001-pdf-search",
  "worktree": "/home/you/my-app/.claude/worktrees/f001-pdf-search",
  "stage": "tickets",
  "waiting": null,
  "blocker": null,
  "risk": "medium",
  "skills": { "feature_spec": ["to-spec", "codebase-design"] },
  "started": "2026-12-14T13:13:54Z",
  "ended": null
}
```

- `stage`: `setup`, `grill`, `feature-spec`, `tickets`, `docs-merge`,
  `building`, `wrap-up` or `done`. It always names the step to resume from: a
  feature that needs a human keeps its stage and gets a `blocker`.
- `base_commit`: `git rev-parse <base>` when the feature starts. The wrap-up
  reviews the feature's whole change as `<base_commit>..<base>`.
- `branch` and `worktree`: the feature worktree, used for the interview's doc
  edits and for reading the code. `null` once **Docs merge** removes it.
- `waiting`, `started`, `ended`: as in `job.json` below.
- `blocker`: `null`, or one sentence on why the feature needs a human. Set it
  back to `null` when the feature runs on.
- Drafts kept in the feature folder until confirmed, so a new session can
  pick them up: `grill-notes.md` (every round's questions and the user's
  answers, appended), `feature-brief.draft.md` and `tickets.draft.md`.
- The ticket files are the only record of each ticket's state. Never copy it
  into `feature.json`.

`job.json`. Rewrite the whole file at every stage change and every time a
reviewer verdict lands, so the dashboard shows live progress:

```json
{
  "id": "003-upload-endpoint",
  "feature": "f001-pdf-search",
  "ticket": "02-upload-endpoint",
  "base": "master",
  "branch": "factory/003-upload-endpoint",
  "worktree": "/home/you/my-app/.claude/worktrees/003-upload-endpoint",
  "stage": "review",
  "round": 2,
  "reworks_left": 1,
  "commit": "4f2a9c1d0e…",
  "reviews": { "security": "CHANGES", "ux": "PASS", "ui": "pending", "code": "PASS", "bugs": "PASS" },
  "builder": "builder-003-upload-endpoint",
  "waiting": null,
  "blocker": null,
  "issue": null,
  "risk": "medium",
  "cost_usd": 1.84,
  "started": "2026-12-14T13:13:54Z",
  "ended": null,
  "skills": { "build": ["tdd", "python-code-style"], "security": [], "ux": [], "ui": [], "code": ["code-review-excellence"], "bugs": [] }
}
```

- `stage`: `setup`, `spec`, `build`, `review`, `approve`, `merged` or
  `needs-human`.
- `feature` and `ticket`: the feature ID and the ticket file name without
  `.md`.
- `round`: current review round, 0 before the first. `reviews` holds that
  round only, each `pending`, `PASS` or `CHANGES`.
- `commit`: the full commit the current round reviews. `null` before round 1.
- `reworks_left`: builder rework cycles left in this run. Starts at 2, so a
  run has at most 3 review rounds.
- `builder`: the name or agent ID that resumes this job's builder.
- `waiting`: `null`, or what the job or feature is paused on while the user
  answers, for example `your confirmation of the brief`. Set it back to `null`
  as soon as you take it up again.
- `blocker`: `null`, or one sentence on why it needs a human.
- `skills`: the library skills each agent reads, by folder name under
  `.claude/skills/` (see **Pick skills**). `build` goes to the spec-writer and
  the builder; the rest go to the reviewer of that name.
- `issue`: always `null`. The factory never opens issues or pull requests.
- `risk`: the `Risk:` line of the brief.
- `cost_usd`: the API-equivalent cost of this job's agents. Every time an agent
  finishes, run `python factory/cost.py <job-id>` in `<repo>` and write the
  number it prints.
- `started`: when the job or feature was created, in UTC, from
  `date -u +%Y-%m-%dT%H:%M:%SZ`.
- `ended`: the same kind of time when it reaches `merged`, `done` or
  `needs-human`, or when you set `waiting`; `null` again as soon as it runs
  on. The dashboard shows the time from `started` to `ended`, or to now.

Every job agent prompt starts with this line, called `<paths>` below:

`Job folder: <repo>/factory/jobs/<job-id>. Worktree: <worktree>. Branch: factory/<job-id>. Base: <base>.`

The feature-mode spec-writer gets `<feature paths>` instead:

`Feature folder: <repo>/factory/features/<feature-id>. Worktree: <feature worktree>. Branch: factory/<feature-id>. Base: <base>.`

Every prompt to the spec-writer, builder and reviewers ends with
` Skills: <paths>.`: the absolute paths of the `SKILL.md` files in that
agent's skills list, comma-separated (for example
`<repo>/.claude/skills/tdd/SKILL.md`). Leave the line out when the list is
empty. The approver gets none.

Agents that may start a local server also get ` Port: <p>.` With `n` the job
number (`003` → 3): builder `5100 + 10n`, `reviewer-ux` `5101 + 10n`,
`reviewer-ui` `5102 + 10n`.

**The lock.** Feature IDs, job IDs and ticket claims are taken under one lock:
`mkdir -p factory/jobs factory/features`, then `mkdir factory/.lock`. `mkdir`
is atomic, so only one session gets it. If it fails, wait a few seconds and
retry, up to 5 times; then stop and tell the user the lock looks stale and how
to remove it (`rmdir factory/.lock`). Hold it for seconds only, and always
release it with `rmdir factory/.lock`.

## Preflight and base branch

Run these before anything else in **New feature** and **/factory next**:

1. **Preflight.** `git rev-parse --show-toplevel` and `git rev-parse --verify HEAD`
   must both succeed, and `git check-ignore -q` must exit 0 for each of
   `factory/jobs/x`, `factory/features/x` and `.claude/worktrees/x`. If not,
   stop and tell the user what is missing (a git repository with one commit;
   those three folders in `.gitignore`).
2. **Base branch.** Use the first that applies, and it must exist locally
   (`git rev-parse --verify refs/heads/<base>`): the base or integration
   branch the repository instructions name; else what
   `git symbolic-ref --short refs/remotes/origin/HEAD` prints, without its
   `origin/` prefix; else `main`; else `master`; else the current branch.

## New feature

1. Run **Preflight and base branch**.
2. **Claim a feature ID.** `f`, the next 3-digit number after the highest
   numbered folder in `factory/features/` (`f001` if none), a hyphen and a
   2–4 word kebab-case slug: `f004-export-csv`. Under the **lock**, read the
   folder and create yours in one command:
   ```bash
   if mkdir factory/.lock; then
     n=$(ls factory/features | grep -E '^f[0-9]{3}-' | sort | tail -n 1 | cut -c 2-4)
     id=f$(printf '%03d' $((10#${n:-0} + 1)))-<slug>
     mkdir -p "factory/features/$id/tickets" && echo "$id"
     rmdir factory/.lock
   else echo LOCKED; fi
   ```
3. **Feature worktree.** Write `feature.json` with `stage: "setup"`,
   `base_commit` from `git rev-parse <base>`, `waiting: null`,
   `blocker: null`, `risk: null`, `skills: {}`, `started` set to now and
   `ended: null`. Then:
   ```bash
   git worktree add -b factory/<feature-id> <repo>/.claude/worktrees/<feature-id> <base>
   ```
   When it succeeds, write `branch` and `worktree` to `feature.json`. If a
   worktree for this feature already exists (a resumed feature), reuse it. It
   holds the interview's glossary and ADR edits, and the spec-writer reads
   the code there. If `git worktree add` fails, go to **Feature needs human**.
4. **Grill.** Run **Grill with Docs** (below). Nothing after this starts until
   the user has confirmed the brief.
5. **Feature spec.** Set `stage: "feature-spec"`.
   - **Architecture.** Spawn `feature-dev:code-architect` with:
     `Read-only. Repository checkout: <feature worktree>. Design how to build this feature in this codebase, following its existing patterns and the instructions in CLAUDE.md. Give: the patterns you found, with file paths; the modules to add or change and their interfaces; the data flow; and a build order of thin slices that each work end to end. Do not write files. Feature brief: <feature folder>/feature-brief.md.`
     Save its reply, verbatim, under a `# Architecture: <feature-id>` heading
     as `<feature folder>/architecture.md`. If it is not available, write
     `Skipped: feature-dev:code-architect is not available.` there instead.
     If `architecture.md` already exists (a resumed feature), keep it.
   - Pick the `feature_spec` skills: always `to-spec`; add `codebase-design`
     when the feature adds or changes a module's interface; add
     `architecture` when it chooses between technologies or adds a component;
     add library skills from the **Pick skills** table, five in all at most.
     Spawn `spec-writer` with
     `<feature paths> Mode: feature. Feature: <the request, verbatim>. Brief: <feature folder>/feature-brief.md. Architecture: <feature folder>/architecture.md. Skills: <paths>.`
   When it finishes, `feature-spec.md` must exist and contain the headings
   `## User Stories` and `## Test Points`. If not, go to **Feature needs
   human** (invalid handoff). Tell the user in one line where it is and what
   it holds, then go on.
6. **Tickets.** Run **Tickets** (below). Nothing after this starts until the
   user has approved the tickets.
7. **Docs merge.** Set `stage: "docs-merge"` and run **Docs merge** (below).
8. Set `stage: "building"` and run **Run the tickets**.

## Grill with Docs

An interview in this conversation that turns the request into a short brief
the user confirms. You run it yourself, once per feature. No agent is spawned
and no spec is written until the user has confirmed.

1. **Load.** Set `stage: "grill"`, `waiting: null`, `blocker: null`. Call the
   Skill tool for `grilling` and for `domain-modeling`, at the start of every
   feature, even if this session loaded them before: they may have changed,
   and an earlier copy or an earlier feature's questions are not the format.
   If the Skill tool cannot load them, read `.claude/skills/grilling/SKILL.md`
   and `.claude/skills/domain-modeling/SKILL.md` (and the two format files
   beside it) instead. This is what `/grill-with-docs` does.
2. **Read before you ask.** In the feature worktree, read the repository
   instructions, `GLOSSARY.md` or `GLOSSARY-MAP.md` and `docs/adr/` where they
   exist, and the code and tests the feature touches. Facts are yours to find.
   Only decisions go to the user.
3. **Ask.** Follow `grilling`, within these limits: ask only what needs a user
   decision and would change what gets built (behaviour, defaults, limits,
   ordering, error cases, scope). When the feature changes behaviour, one
   question proposes the **test points**: the public places a test will check
   it from outside (a function, a command, an endpoint), each with one line on
   what it catches and what it misses. Prefer the fewest, highest ones. Show
   every question as the block `grilling` gives, with its three labels on
   separate lines:

   ```markdown
   ### Q<number> — <Short title>

   **Question:** <One clear question.>

   **Recommended:** <Your preferred answer, and one short reason.>

   **Suggestions:**
   - <Another practical option, or "None.">
   ```

   End the round with its one-line reply example, such as
   `Q1: Recommended, Q2: No pause, Q3: Recommended`. Never shorten the blocks
   into a numbered list, and show them once: your closing message is the
   round itself, not a summary of it. Numbering continues across rounds. A
   question that depends on one still open waits for a later round. Append
   the round to `<feature folder>/grill-notes.md`, and each round's answers
   as soon as they arrive. Then set
   `waiting: "your answers to the interview questions"` and end your turn. The
   user's next message continues this same feature: record the answers, and
   ask another round only if decisions remain. If the request leaves nothing
   to decide, skip the questions and go straight to the brief.
4. **Docs.** Follow `domain-modeling` for terms the interview settles and for
   decisions that pass its ADR test. Offer an ADR as one of your questions and
   write it only after a yes. Edit glossary and ADR files only in the feature
   worktree, never in `<repo>`.
5. **Brief.** Show the brief in the conversation, in the format below, without
   the `Confirmed:` line, and save the same text as
   `<feature folder>/feature-brief.draft.md`. Set `waiting: "your confirmation of the brief"` and
   end your turn with one question: confirm it, or say what to change.
6. **Confirm.** If the user asks for changes, revise the brief and any doc
   edits it affects, show the whole brief again and keep waiting. Only on a
   clear yes:
   - commit the doc edits, if any, on the feature branch.
     `git -C <feature worktree> status --porcelain` lists them, whichever
     session made them: `git -C <feature worktree> add <the glossary and ADR paths it lists>`
     then `git -C <feature worktree> commit -m "Record glossary and decisions for <feature-id>"`;
   - write the brief, as last shown, to `<feature folder>/feature-brief.md`,
     with the `Confirmed:` line filled in, and delete the draft;
   - set `risk` from the brief's `Risk:` line, `waiting: null` and
     `ended: null`, and go on.

```markdown
# Feature brief: <short title>

> Request: <the request, verbatim>

Confirmed: <date> by the user
Risk: <low|medium|high>: <one reason>

## Summary
- <3 to 5 short bullets. The first says what the user confirmed.>

## Agreed behaviour
1. One rule per item. Every rule the user agreed to, with its exact values:
   defaults, limits, ordering, messages.

## Edge cases
- Each case and what happens.

## Test points
- Each agreed place a test checks the behaviour, and what it catches. Or
  "None: <reason>".

## Out of scope
- What this feature will not do.

## Docs
- Glossary terms and ADRs added or changed in the feature worktree, or "None."

## Flow
<one mermaid diagram of the agreed behaviour>
```

`Risk:` is your proposal, confirmed with the brief. `high` when the change
touches authentication, permissions, payments, secrets, personal data,
deployment, CI, a database schema, deleted data or dependencies; `medium` when
it changes behaviour that existing users or callers rely on; `low` otherwise.

Write it in plain English, one short sentence and one idea per bullet or item:
split a bullet instead of joining two ideas. `## Summary` is 3 to 5 short
bullets, so a reader can skim the feature; rewrite it whenever the brief
changes. Keep exact values, filenames and commands, and put a long command on
its own indented line in backticks.

End it with a `## Flow` section, the last heading, holding one fenced `mermaid`
block that starts with `flowchart TD` and shows the behaviour the user agreed
to: the inputs, each rule and edge case, and what happens. Use only facts in
the brief, short labels in double quotes, and no backticks, `<`, `>` or `#`
inside labels. For example:

```mermaid
flowchart TD
    A["Run the command"] --> B{"Input valid?"}
    B -- "yes" --> C["Do the work"]
    B -- "no" --> E["Error, exit 2"]
```

## Tickets

You split the feature spec into tickets with the user, in this conversation.
`to-tickets` is a user-run skill, so read `.claude/skills/to-tickets/SKILL.md`
yourself and follow its steps 3 and 4. Do not follow its step 5: write the
files as step 4 below says. These factory rules come first:

1. Set `stage: "tickets"`. Read `feature-spec.md`, the build order in
   `architecture.md` and, in the feature worktree, the code it touches.
2. **Draft** tracer-bullet tickets as `to-tickets` describes: each one a thin
   slice through every layer that can be built, tested, reviewed and merged on
   its own, sized for one job. Prefactoring comes first. If the repository has
   no test runner and the feature spec asks for tests, ticket 01 adds it.
   Every user story and test point of the feature spec lands in a ticket. A
   small feature can be one ticket.
3. **Quiz the user.** Show the numbered list: title, Blocked by, and what it
   delivers. Ask whether the size is right, whether the blocking edges are
   right, and whether any ticket should be merged or split. Save the list as
   `<feature folder>/tickets.draft.md`. Set
   `waiting: "your approval of the tickets"` and end your turn. Revise and ask
   again until the user clearly approves.
4. **Write** one file per ticket at `<feature folder>/tickets/<NN>-<slug>.md`,
   numbered from `01` in dependency order, in the format of
   `docs/agents/issue-tracker.md`, with `Status: ready-for-agent` and
   `Job: none`. Each ticket's acceptance criteria are concrete and checkable.
   No file paths or code snippets. There is always at least one ticket.
   Delete the draft and set `waiting: null`.

## Docs merge

The interview's glossary and ADR commits must reach the base branch before the
first job starts, because each job's branch is cut from the base.

1. If `git rev-list --count <base>..factory/<feature-id>` prints 0, there is
   nothing to merge: skip to step 3.
2. Check, in `<repo>`, that `git branch --show-current` prints `<base>` and
   `git status --porcelain --untracked-files=no -- . ':!factory/backlog.md'`
   prints nothing. If either fails, tell the user what to fix and set
   `waiting: "a clean checkout on <base> to merge the feature docs"`, then end
   your turn; `stage` stays `docs-merge`, so the next
   `/factory next <feature-id>` runs this step again.
   Otherwise run
   `git merge --no-ff factory/<feature-id> -m "Merge factory/<feature-id> docs"`.
   If it fails, run `git merge --abort` when `MERGE_HEAD` exists and go to
   **Feature needs human** with git's first line.
3. Remove the feature worktree and branch. Every edit worth keeping is
   committed by now, so anything left in the worktree is a declined draft:
   `git worktree remove --force <feature worktree>`, then
   `git branch -D factory/<feature-id>` (its commits, if any, are merged).
   Set `branch` and `worktree` to `null`. If either command fails, tell the
   user what git printed and go on: the feature's tickets do not need them.

## Run the tickets

Repeat until no ticket is left or a job stops:

1. **Pick the next ready ticket.** Under the **lock**, read every ticket file
   of this feature. A ticket is ready when its `Status:` is `ready-for-agent`
   and every ticket in its `Blocked by:` line is `done`. Take the lowest
   numbered one, set its `Status:` to `in-progress`, claim a job ID and
   create its folder (step 1 of **New job**), write a first `job.json` with
   `id`, `feature`, `ticket` and `stage: "setup"`, and write the job ID on the
   ticket's `Job:` line. Then release the lock. Release it on **every** way
   out of this step, including the two below and any command that fails.
   - None ready, and every ticket `done` (and there is at least one): every
     ticket is built. Run **Wrap-up**.
   - None ready, but some not `done`: list each one with its status and what
     it is blocked by, and stop.
2. Run **New job** for that ticket.
3. When the job reaches `merged`, set the ticket's `Status: done` and go back
   to step 1. When it reaches `needs-human`, set the ticket's
   `Status: needs-human` and stop: the user decides with `/factory approve` or
   `/factory rework`.

A long feature fills this session's context. At a ticket boundary you may tell
the user they can run `/handoff`, clear, and continue with
`/factory next <feature-id>` in a new session.

## New job

One job builds one ticket.

1. **Job folder.** (Done under the lock in **Run the tickets** step 1.) The ID is
   the next 3-digit number after the highest numbered folder in
   `factory/jobs/` (`001` if none) plus a 2–4 word kebab-case slug from the
   ticket title: `004-export-csv`.
   ```bash
   n=$(ls factory/jobs | grep -E '^[0-9]{3}-' | sort | tail -n 1 | cut -c 1-3)
   id=$(printf '%03d' $((10#${n:-0} + 1)))-<slug>
   mkdir "factory/jobs/$id" && echo "$id"
   ```
2. **Copy the inputs.** Copy `feature-brief.md` and the ticket file (as
   `ticket.md`) from the feature folder into the job folder.
3. **Worktree.** Rewrite `job.json` with `stage: "setup"`, `feature`, `ticket`,
   `round: 0`, `reworks_left: 2`, `commit: null`, all reviews `pending`,
   `builder: null`, `waiting: null`, `blocker: null`, `issue: null`, `risk`
   from the brief, `cost_usd: 0`, `started` set to now and `ended: null`.
   Then:
   ```bash
   git worktree add -b factory/<job-id> <repo>/.claude/worktrees/<job-id> <base>
   ```
   In the worktree, run the fresh-checkout setup the repository instructions
   give (installing dependencies, for example). None documented: skip it.
   If either step fails, go to **Needs human**.
4. **Pick skills.** Run **Pick skills** (below) and write `skills` to
   `job.json`.
5. **Specify.** Set `stage: "spec"`.
   - **Explore.** Spawn `feature-dev:code-explorer` with:
     `Read-only. Repository checkout: <worktree>. Map the code this ticket touches: entry points, call paths, the modules and functions it will change, and the tests that cover them today, with file paths and line numbers. Do not write files. Ticket: <job folder>/ticket.md.`
     Save its reply, verbatim, under a `# Explore: <job-id>` heading as
     `<job folder>/explore.md`. If it is not available, write
     `Skipped: feature-dev:code-explorer is not available.` there instead.
   - Spawn `spec-writer` with
     `<paths> Mode: ticket. Brief: <job folder>/feature-brief.md. Feature spec: <feature folder>/feature-spec.md. Ticket: <job folder>/ticket.md. Explore: <job folder>/explore.md.`
   When it finishes, `spec.md` must exist and contain an
   `## Acceptance criteria` heading. If not, go to **Needs human** (invalid
   handoff).
6. **Build.** Set `stage: "build"`. Spawn `builder` with the name
   `builder-<job-id>` and the prompt `<paths> First build, for review round 1. Port: <p>.`
   Record its name (or the agent ID you get back) in `builder`. Go to
   **Build check**.

Every time you start or resume the builder, first note
`git -C <worktree> rev-parse HEAD`. **Build check** compares against it.

## Pick skills

`.claude/skills/` holds a library of skills (listed, with their source, in
`.claude/skills/THIRD_PARTY.md`). Agents never load them on their own: you
pick a few per job from the brief, the ticket and the code it touches, and
pass their paths in each prompt.

- Pick only skills whose topic the job really touches, at most 5 per list,
  most specific first. A list may be empty.
- Pick a framework skill (`fastapi-templates`, `langchain-architecture`) only
  when the repository already uses that framework.
- Check each folder exists before you list it.
- `.claude/skills/THIRD_PARTY.md` lists known issues per skill, and the
  agents read the entry for each skill they get. Prefer a skill whose known
  issues do not touch the risky part of the job.

| When the job touches | `build` (spec-writer, builder) | Reviewers |
| --- | --- | --- |
| Any change | | code: `code-review-excellence`, `ai-debt-detector`; security: `stride-analysis-patterns`; bugs: `debugging-strategies` |
| Behaviour the spec's Test points cover | `tdd`, `testing-strategy` | |
| A choice between technologies or a new component | `architecture` | |
| A new module or a changed module interface | `codebase-design` | code: `codebase-design` |
| A bug to find and fix | `diagnosing-bugs`, `debugging-strategies` | |
| Python code | `python-code-style`, `python-error-handling`, `python-testing-patterns` | code: `python-anti-patterns`; bugs: `python-error-handling` |
| New Python modules or structure | `python-project-structure`, `python-design-patterns`, `architecture-patterns` | code: `python-design-patterns` |
| Type hints | `python-type-safety` | code: `python-type-safety` |
| Async code, files, connections | `async-python-patterns`, `python-resource-management` | code: `async-python-patterns`; bugs: `python-resource-management` |
| Settings and environment variables | `python-configuration` | security: `secrets-management` |
| Calls to other services | `python-resilience`, `error-handling-patterns`, `python-observability` | code: `python-resilience` |
| Background jobs or queues | `python-background-jobs` | |
| Speed or memory | `python-performance-optimization` | code: `python-performance-optimization` |
| Packaging the spec asks for | `python-packaging` | |
| An HTTP API | `api-design-principles`, `fastapi-templates`, `openapi-spec-generation` | ux: `api-design-principles` |
| RAG retrieval | `rag-implementation`, `embedding-strategies`, `hybrid-search-implementation`, `similarity-search-patterns`, `vector-index-tuning` | code: `rag-implementation` |
| Prompts, chains, LLM quality | `prompt-engineering-patterns`, `langchain-architecture`, `llm-evaluation` | code: `llm-evaluation`; security: `prompt-engineering-patterns` |
| Sign-in or permissions | `auth-implementation-patterns` | security: `auth-implementation-patterns`, `threat-mitigation-mapping`, `attack-tree-construction` |
| Secrets or credentials | `secrets-management` | security: `secrets-management`, `security-requirement-extraction` |
| Personal data | `gdpr-data-handling` | security: `gdpr-data-handling` |
| SQL or a database schema | `sql-optimization-patterns`, `postgresql-table-design` | code: `sql-optimization-patterns` |
| Shell scripts | `bash-defensive-patterns`, `bats-testing-patterns` | code: `bash-defensive-patterns` |
| Static analysis set up in the repository | | security: `sast-configuration` |
| A page, style or other visual output | `responsive-design`, `visual-design-foundations`, `accessibility-compliance`, `interaction-design`, `design-system-patterns` | ui: `visual-design-foundations`, `responsive-design`, `design-system-patterns`; ux: `wcag-audit-patterns`, `screen-reader-testing`, `interaction-design` |
| Browser tests the spec asks for | `e2e-testing-patterns` | |
| Documentation, commands or setup steps | `documentation`, `avoid-ai-writing`, `changelog-automation` | ux: `avoid-ai-writing` |

The skills are guidance only. The brief, the feature spec, the ticket, the
spec, rework notes and the repository instructions outrank them, and the agent
files say so.

## Build check

Wait until the builder has finished (its result or completion notification
has arrived). Then read the first line of `build.md` and check the branch:

- `STATUS: BLOCKED` → **Needs human**, with the reason from its `## Blocked` section.
- `STATUS: READY` is valid only if `git -C <worktree> status --porcelain`
  prints nothing and `git -C <worktree> rev-parse HEAD` differs from the HEAD
  you noted before starting the builder (otherwise the builder committed
  nothing and `build.md` is left over). Then start a **Review round**.
- Anything else (no file, another first line, a dirty worktree, no new
  commits) → **Needs human** (invalid handoff).

## Review round N

1. Record `commit` from `git -C <worktree> rev-parse HEAD`. Set
   `stage: "review"`, `round: N`, all five reviews `pending`.
   `mkdir factory/jobs/<job-id>/round-<N>`.
2. Spawn all five reviewers (`reviewer-security`, `reviewer-ux`,
   `reviewer-ui`, `reviewer-code`, `reviewer-bugs`) **in one message** so they
   run in parallel, in the background if your Agent tool offers that, each
   with `<paths> Commit: <commit>. Review round N.` (plus the port for
   `reviewer-ux` and `reviewer-ui`).
3. **Wait for all five.** As each finishes, read the first line of its file
   and write the verdict to `job.json` straight away. A valid file starts with
   exactly `VERDICT: PASS` or `VERDICT: CHANGES`. If a file is missing or
   invalid, run that one reviewer once more; if it is still invalid, go to
   **Needs human** (invalid handoff). Never touch the builder mid-round.
4. Check that `git -C <worktree> rev-parse HEAD` still equals `commit` and
   `git -C <worktree> status --porcelain --untracked-files=no` prints nothing.
   If a reviewer changed the branch, go to **Needs human**.
5. Decide:
   - **All PASS** → **Approve**.
   - **Any CHANGES, `reworks_left` above 0** → subtract 1, set `stage: "build"`,
     and send the builder:
     `<paths> Build for review round N+1. Fix every finding in the VERDICT: CHANGES reviews in round-<N>/. Port: <p>.`
     Resume the same builder with `SendMessage`, `to` set to the name or agent
     ID in `builder`, so it keeps its context. If it cannot be resumed (another
     session started it, or the message is refused), spawn a fresh `builder`
     with the same prompt and record it: the Markdown files hold everything it
     needs. Then **Build check**.
   - **Any CHANGES, `reworks_left` at 0** → write `decision.md` yourself:
     ```markdown
     ESCALATE

     ## Summary
     - Escalated: the review rounds ran out.
     - Unresolved: <the main finding still open>.
     - <one bullet per other reviewer that still asks for changes>
     - Next: approve or rework the job.

     ## Why
     - Review rounds exhausted.
     - Unresolved CHANGES in round-<N>/ from: <reviewers>.
     - <one bullet per unresolved finding>

     ## Commit
     - `<commit>` on `factory/<job-id>`
     - Reviewed in round <N>.

     ## For the human
     - Read the CHANGES reviews in round-<N>/, then approve or rework the job.

     ## Flow
     <one mermaid flowchart TD: the review rounds, the reviewers still asking
     for changes, and ESCALATE>
     ```

     Go to **Needs human**.

## Approve

Set `stage: "approve"`. Spawn `approver` with
`<paths> Commit: <commit>. Final round: N.` Read the first line of `decision.md`:

- `APPROVE` → **Merge**.
- `ESCALATE` → **Needs human**, with the approver's reason.
- Anything else → **Needs human** (invalid handoff).

## Merge

Check all three first, in `<repo>`:

- `git branch --show-current` prints `<base>`.
- `git status --porcelain --untracked-files=no -- . ':!factory/backlog.md'`
  prints nothing. (`/factory next` edits the backlog, and job branches never
  touch it.)
- `git rev-parse factory/<job-id>` equals `commit`, and
  `git -C <worktree> status --porcelain --untracked-files=no` prints nothing.

If any fails, go to **Needs human**: the job is approved but cannot merge yet,
and `/factory approve <job-id>` retries. Otherwise:

```bash
git merge --no-ff factory/<job-id> -m "Merge factory/<job-id>"
```

- Merge succeeded: set `stage: "merged"`, `blocker: null`, `ended` to now and
  the latest `cost_usd`, then tidy up with
  `git worktree remove <worktree>` and `git branch -d factory/<job-id>`. If the
  tidy-up fails the job is still merged; tell the user what git printed. Set
  the ticket's `Status: done` and continue with **Run the tickets**.
- Merge failed: if `git rev-parse -q --verify MERGE_HEAD` succeeds, run
  `git merge --abort`. Then **Needs human**, with the first line git printed
  as the blocker (a conflict, or a merge git refused to start).

## Needs human

Set the job's `stage: "needs-human"`, `ended` to now, the latest `cost_usd`,
and `blocker` to one specific sentence: an unresolved finding, a blocked
check, an invalid or missing handoff, a failed setup, a busy base checkout or
a merge conflict. Set its ticket's `Status: needs-human`. Keep the branch and
the worktree exactly as they are. Tell the user the job ID, the ticket, the
blocker, the worktree path, and the two ways forward:
`/factory approve <job-id>` or `/factory rework <job-id> <note>`.

A job left in another stage because its session ended is recovered the same
way: `/factory approve` and `/factory rework` first ask the user to confirm
that no session is still running it, then set `needs-human` with the blocker
`Session ended during <stage>, round <N>.` and carry on.

## Wrap-up

Runs once every ticket is `done`. It looks back over the whole feature, and
what it finds feeds the loop again: scan findings become new tickets of this
feature, and tech-debt items go to `factory/backlog.md` for a later feature.
Nothing in `<repo>` changes until the user picks it.

1. Set `stage: "wrap-up"`, `waiting: null`. The feature's change is
   `<base_commit>..<base>`. If `base_commit` is missing (an older feature),
   use the parent of the first commit of the first job's merge.
2. **Draft**, without editing anything, and save as
   `<feature folder>/wrap-up.md` (rewrite it if it exists):
   - **Tech debt.** Read `.claude/skills/tech-debt/SKILL.md`. From every job of
     the feature (`build.md`, the Notes in each `round-*/review-*.md`,
     `decision.md`) and the change itself, list at most 5 items, scored with
     its formula, highest first. Each one is a single line that could stand
     as a backlog item. Or "None."
   - **CLAUDE.md lessons.** Call the Skill tool for
     `claude-md-management:revise-claude-md`, and use it only to draft: the
     lessons from this feature's reworks, escalations and new commands that
     future agents need, as exact lines to add or change in `CLAUDE.md`. Do
     not let it edit the file yet. Not available: write the skip line.
   - **Deploy checklist.** Only when the change touches deployment, setup,
     environment variables, roles, the search index or skillset, or
     dependencies: read `.claude/skills/deploy-checklist/SKILL.md` and write
     `<feature folder>/deploy-checklist.md` for this feature, using the
     repository's own setup guide. Note its path in `wrap-up.md`. The
     factory never deploys.
   - **Security scan.** Whether one is recommended: yes when the brief's
     `Risk:` is `high` or the change touches input from users, files, URLs,
     credentials or permissions. Say that it starts many agents and costs more
     than a job.
3. **Ask.** Show the drafts, then one round in the **Grill with Docs**
   question format: run the `claude-security` scan or not; which CLAUDE.md
   lines to apply; which tech-debt items to add to the backlog. A question
   with nothing to decide is left out. If none is left, go to step 5. Set
   `waiting: "your wrap-up choices"` and end your turn.
4. **Do** what the user picked, and record each answer in `wrap-up.md`:
   - **Backlog.** Under the **lock**, append each picked item to
     `factory/backlog.md` as `- [ ] <item> (from <feature-id> wrap-up)`.
   - **CLAUDE.md.** Run the checks of **Merge** on `<repo>` (on `<base>`,
     clean). If they pass, apply exactly the picked lines and commit only that
     file: `git commit -m "Record lessons from <feature-id> in CLAUDE.md" -- CLAUDE.md`.
     If not, tell the user the lines and why they were not applied.
   - **Security scan.** Call the Skill tool for
     `claude-security:claude-security` and ask it to scan only the files in
     `git diff --name-only <base_commit>..<base>`. Not available: say so and
     go on. Save a summary as `<feature folder>/security-scan.md`: one bullet
     per confirmed finding with its file, what is wrong and the fix, or
     "No confirmed findings." Then, for each confirmed finding, write a new
     ticket in this feature's `tickets/` folder (next number, `Status:
     ready-for-agent`, `Job: none`, `Blocked by: none`, the fix as its
     acceptance criteria), tell the user, set `stage: "building"` and run
     **Run the tickets**. This is the loop: when those tickets are done,
     Wrap-up runs again and does not offer the scan a second time unless the
     user asks.
5. Set `stage: "done"`, `ended` to now. Tell the user the feature is done, what
   wrap-up changed, and suggest they run `/retro` in this session, then
   `/writing-for-agents` for the changes it proposes, before they clear it.

## Feature needs human

Keep the feature's `stage` as it is, so it says where to resume. Set `ended`
to now and `blocker` to one specific sentence. Keep its worktree and branch. Tell the user the feature ID,
the blocker, and that `/factory next <feature-id>` picks it up again once it is
fixed.

## /factory next

1. Run **Preflight and base branch**.
2. **With a feature ID**: read its `feature.json`. If `blocker` is set, ask
   the user whether it is fixed, then set it to `null`. If `stage` is not
   `building`, `wrap-up` or `done`, first ask the user to confirm no other session is
   running this feature. Then go by `stage`:
   - `setup`: continue **New feature** from step 3.
   - `grill`: continue **Grill with Docs**. Read `grill-notes.md` and
     `feature-brief.draft.md`, and show the open round or the draft brief
     again instead of starting over.
   - `feature-spec`: continue **New feature** from step 5.
   - `tickets`: continue **Tickets**, showing `tickets.draft.md` again if it
     exists.
   - `docs-merge`: continue **New feature** from step 7.
   - `building`: first, any ticket that is `in-progress` but whose job has no
     `job.json`, or one still in `setup` with no worktree, goes back to
     `Status: ready-for-agent` and `Job: none`, and its empty job folder is
     removed. Then run **Run the tickets**.
   - `wrap-up`: continue **Wrap-up**. If `waiting` is set, show the open
     questions from `wrap-up.md` again instead of drafting them anew.
   - `done`: say the feature is done and stop.
3. **Without a feature ID**: take the oldest feature in `building` that has a
   ready ticket and run **Run the tickets** for it. If there is none, take the
   **lock**, read `factory/backlog.md`, take the first `- [ ]` item, edit it to
   `- [x] <item> → claimed`, and release the lock (when there is no item left,
   say so and stop). Run **New feature** from its step 2 with the item, and as
   soon as the feature ID is claimed replace `claimed` on that line with it.

## /factory approve <job-id>

The human overrides the gate. The job must be in `needs-human` (see **Needs
human** for a job whose session ended); a merged job has nothing to approve.

1. The branch must exist with commits ahead of base
   (`git rev-list --count <base>..factory/<job-id>` above 0) and `build.md`
   must exist. If not, nothing was built: stop and point the user to
   `/factory rework <job-id> <note>`.
2. Record the approval: add a `## Human approval` section to `decision.md`,
   just above its `## Flow` section (or at the end if it has none), with
   bullets for today's date and anything the human said. Add a last step to
   the Flow diagram, `Human approved`, or write a `## Flow` section if there
   is none, so it stays the last heading. Rewrite its `## Summary` (add one if
   there is none) as 3 to 5 bullets: first that the human approved it, then
   why it had stopped. Leave the first line as it is. If the file is missing,
   create it with `APPROVE` as its first line, then a blank line,
   `## Summary`, the section and a `## Flow` diagram. Set `commit` to
   `git rev-parse factory/<job-id>`, since the human approves the branch as it
   is now.
3. If `build.md` is BLOCKED or the last round has CHANGES, say in one line
   what the approval overrides. Then run **Merge**, which continues with the
   feature's next ready ticket.

## /factory rework <job-id> <note>

The job must be in `needs-human` (see **Needs human** for a job whose session
ended) and its worktree must still exist; otherwise say why and stop.

1. Save the note, verbatim, as `rework-<k>.md` (`k` is the next unused
   number). If `decision.md` exists, rename it to `decision-<k>.md` so the
   job no longer shows a stale decision. Set the ticket's
   `Status: in-progress`.
2. If `spec.md` does not exist, or the note changes what the ticket should
   do, run **New job** step 5 (**Specify**) again with
   ` Rework: <job folder>/rework-<k>.md.` added to the prompt.
   A note that changes the feature itself, not this ticket, goes back to the
   user: say that it needs a new feature or a change to the tickets, and stop.
3. Set `stage: "build"`, `blocker: null`, `ended: null`, `reworks_left: 2`.
   If the note changes what the job touches, run **Pick skills** again.
4. Spawn a fresh `builder` named `builder-<job-id>` with
   `<paths> Build for review round N+1. Address the human feedback in rework-<k>.md, and fix the findings in any VERDICT: CHANGES review in round-<N>/ that the feedback does not override. Port: <p>.`
   (`N` is the job's last round), record it in `builder`, and continue from
   **Build check** exactly like a new job.
