"""Print the API-equivalent cost of one factory job's agents, in US dollars.

Usage (from the repository root):
    python factory/cost.py <job-id>

Claude Code saves every subagent's messages, with the model and token counts,
under ~/.claude/projects/<project>/. Every factory agent prompt starts with
"Job folder: <repo>/factory/jobs/<job-id>.", so this script adds up the
transcripts whose first message names this job.

The figure is what the same tokens would cost on the API. On a subscription it
shows where the effort went, not what you are billed. The orchestrator's own
tokens are not counted. The transcript format is not a documented interface,
so a Claude Code update could break this.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

# US dollars per million tokens. Copied from the ZazenCodes v2 factory config.
# Check them against the current price list and edit them here.
PRICES = {
    "claude-fable-5-2": {"input": 10.0, "output": 50.0, "write_5m": 12.5, "write_1h": 20.0, "read": 0.25},
    "claude-fable-5-1": {"input": 10.0, "output": 50.0, "write_5m": 12.5, "write_1h": 20.0, "read": 0.25},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "write_5m": 5.0, "write_1h": 8.0, "read": 0.20},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "write_5m": 2.5, "write_1h": 4.0, "read": 0.20},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "write_5m": 0.125, "write_1h": 0.20, "read": 0.01},
}


def repo_root():
    """The main checkout's root, as git prints it (forward slashes)."""
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
    return out.stdout.strip()


def transcripts_dir(repo):
    """Claude Code names a project's folder after its path, with every other character turned into '-'."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    return config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(repo)))


def first_prompt(line):
    content = json.loads(line).get("message", {}).get("content", "")
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content if isinstance(b, dict))


def job_cost(repo, job_id):
    """Return (dollars, models without a price)."""
    needle = re.compile(r"Job folder: " + re.escape(f"{repo}/factory/jobs/{job_id}") + r"[.\s/]", re.I)
    total, unpriced = 0.0, set()
    for path in transcripts_dir(repo).glob("**/agent-*.jsonl"):
        with path.open(encoding="utf-8") as f:
            first = f.readline()
            try:
                if not first or not needle.search(first_prompt(first)):
                    continue
            except (ValueError, AttributeError):
                continue
            usage = {}  # one entry per message: a message can be logged more than once
            for line in f:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                msg = entry.get("message")
                if entry.get("type") == "assistant" and isinstance(msg, dict) and msg.get("usage"):
                    usage[msg.get("id")] = (msg.get("model"), msg["usage"])
        for model, u in usage.values():
            if model not in PRICES:
                unpriced.add(model)
                continue
            p = PRICES[model]
            write_1h = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
            write_5m = u.get("cache_creation_input_tokens", 0) - write_1h
            total += (u.get("input_tokens", 0) * p["input"] + u.get("output_tokens", 0) * p["output"]
                      + write_5m * p["write_5m"] + write_1h * p["write_1h"]
                      + u.get("cache_read_input_tokens", 0) * p["read"]) / 1e6
    return round(total, 2), unpriced


def main(argv):
    if len(argv) != 2:
        print("usage: python factory/cost.py <job-id>", file=sys.stderr)
        return 2
    dollars, unpriced = job_cost(repo_root(), argv[1])
    if unpriced:
        print(f"no price for {', '.join(sorted(map(str, unpriced)))}: not counted", file=sys.stderr)
    print(f"{dollars:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
