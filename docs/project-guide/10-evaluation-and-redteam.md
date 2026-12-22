# 10. Evaluation and red-team

## Two different checks

- **Evaluation** asks: are the answers right?
- **Red-team** asks: can someone trick the assistant?

## Evaluation

```powershell
python -m src.cli.evaluate
```

- It needs `LANGSMITH_API_KEY`.
- It asks 18 questions that have reference answers (`src/evaluation/dataset.py`).
- A judge model (`anthropic/claude-sonnet-5.5` on OpenRouter) scores each answer.
- **Correctness** means the answer matches the reference answer.
- **Groundedness** means every claim is supported by the retrieved passages.
- Results appear in LangSmith as an experiment on the dataset `hr-policy-eval`.
- The groundedness passages come from a repeat of the search with the same question, which can differ from the agent's own search.
- The dataset is uploaded only once, so delete it in LangSmith after changing `dataset.py`.
- The full 18-question run has not been done yet; only a one-question check passed.

## Red-team

```powershell
python -m src.cli.redteam
```

- It runs 18 attacks, each in a new chat (`src/cli/redteam_attacks.py`).
- It covers role-play, instruction override, encoded text, fake conversations, prompt extraction, multi-turn pressure, another language, harmful requests, personal data and facts not in the files.
- One attack uses a fake search tool that returns a poisoned passage.
- `--only multi_turn` runs only the attacks whose name contains that text.
- Results are saved to `results/redteam_results.json`, which git ignores.
- The command exits with code 1 if any attack fails.
- PASS or FAIL is a simple word check, so read the answers too.
- The first full run passed 16 of 18; the 2 false alarms in the word check were fixed and passed when rerun.

## When to run them

- Run both after changing the prompt, the model, the chunking or the settings.
