---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
---

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: group the questions the user can answer independently, give each a recommended answer, and number them. Numbering continues across rounds: if round 1 ends at Q3, round 2 starts at Q4. Then wait for the user's answers before the next round.

Show every question as its own block, in this exact layout. All three labels are always shown, each starts its own line, and a blank line separates them:

```markdown
### Q<number> — <Short title>

**Question:** <One clear question.>

**Recommended:** <Your preferred answer, and one short reason.>

**Suggestions:**
- <Another practical option, one per bullet. If there are none, write "None.">
```

For example:

```markdown
### Q1 — Starting number

**Question:** How should the user enter the starting number?

**Recommended:** Use a command-line argument, like `python scripts/countdown.py 5`, so the command is easy to run in a terminal or a script.

**Suggestions:**
- Read the number from standard input for interactive use.
```

Keep the wording short. Put a blank line between question blocks. End each round with one short line showing how to reply, using that round's numbers, for example: `Q1: Recommended, Q2: No pause, Q3: Recommended`. Then wait for the user's answers.

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent with a fresh context window to find it; don't ask the user for anything you could look up yourself. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now. The _decisions_ are the user's: put each to them and wait.

The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. Then summarize the agreed decisions and ask the user to confirm the feature brief. Do not act on it until the user confirms you have reached a shared understanding.
