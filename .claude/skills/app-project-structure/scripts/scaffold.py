"""Create the standard project folders and stub files. Existing files are never changed.

Usage:
    python scaffold.py <project-root> [--api] [--rag] [--agents] [--dry-run]
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

# Each entry is (path, one-line description). The description becomes the stub's content.
BASE = [
    ("src/main.py", "Application entry point."),
    ("src/core/config.py", "Read settings.yaml and .env into one settings object."),
    ("src/core/settings.yaml", "Non-secret settings. Secrets belong in .env."),
    ("src/utils/exceptions.py", "The application's own error types."),
    ("src/utils/logging.py", "Logging setup."),
    ("src/utils/retry.py", "Retry and timeout helpers for outside calls."),
    ("src/schemas/__init__.py", "Data shapes shared between layers."),
    ("src/services/__init__.py", "Business logic."),
    ("src/database/repositories/__init__.py", "All reading and writing of stored data."),
    ("src/gateway/client.py", "The one place that creates clients for outside services."),
    ("tests/conftest.py", "Shared test fixtures."),
    (".env.example", "Names of secret settings, with no real values."),
    (".gitignore", ""),
    ("README.md", ""),
]

# Folders that hold tests; they stay empty until the first test is written.
TEST_FOLDERS = ["tests/test_unit", "tests/test_integration", "tests/test_e2e"]

API = [
    ("src/api/dependencies.py", "Shared objects passed into the routes."),
    ("src/api/v1/router.py", "Collects the version 1 routes."),
    ("src/api/v1/endpoints/health.py", "Report whether the app is alive."),
]

RAG = [
    ("src/cli.py", "Command line commands, such as ingesting a folder."),
    ("src/ingestion/pipeline.py", "Load, extract, chunk, embed and save documents."),
    ("src/ingestion/loader/pdf_loader.py", "Find and open source files."),
    ("src/ingestion/extraction/text_extractor.py", "Get the text out of each page."),
    ("src/ingestion/chunking/chunker.py", "Split text into chunks."),
    ("src/ingestion/embedding/embedder.py", "Turn chunks into vectors."),
    ("src/services/retrieval_service.py", "Search for the chunks relevant to a question."),
    ("src/services/answer_service.py", "Answer one question."),
    ("src/database/repositories/search_repository.py", "All search index calls."),
    ("src/schemas/ask.py", "Request and response shapes for a question."),
]

AGENTS = [
    ("src/agents/agent.py", "Build the agent."),
    ("src/agents/tools.py", "Tools the agent can call."),
    ("src/agents/prompt.py", "The agent's prompt text."),
    ("src/workflow/state.py", "Data passed between the steps."),
    ("src/workflow/graph.py", "Connect the nodes into a graph."),
    ("src/workflow/nodes/__init__.py", "One module per step of the graph."),
]

EVALS = [
    ("evals/questions.jsonl", ""),
    ("evals/evaluate.py", "Score retrieval and answers against the questions."),
]

# Files that only make sense when two options are chosen together.
RAG_API = [("src/api/v1/endpoints/ask.py", "Accept a question and return an answer.")]
RAG_AGENTS = [
    ("src/workflow/nodes/retrieve_node.py", "Fetch the chunks for the question."),
    ("src/workflow/nodes/generate_node.py", "Write the answer from the chunks."),
]

GITIGNORE = "__pycache__/\n*.py[oc]\n.venv\n.env\n"


def plan_files(api: bool, rag: bool, agents: bool) -> list[tuple[str, str]]:
    """Return every (path, description) the chosen options need."""
    files = list(BASE)
    if api:
        files += API
    if rag:
        files += RAG
    if agents:
        files += AGENTS
    if rag or agents:
        files += EVALS
    if rag and api:
        files += RAG_API
    if rag and agents:
        files += RAG_AGENTS
    files += [(f"{folder}/.gitkeep", "") for folder in TEST_FOLDERS]

    # Every folder of Python code under src/ needs an __init__.py.
    listed = {path for path, _ in files}
    for path, _ in list(files):
        if not (path.startswith("src/") and path.endswith(".py")):
            continue
        for parent in Path(path).parents:
            marker = f"{parent.as_posix()}/__init__.py"
            if parent != Path(".") and marker not in listed:
                files.append((marker, ""))
                listed.add(marker)
    return sorted(files)


def stub_content(path: str, description: str) -> str:
    """Return the starting text of one stub file."""
    name = Path(path).name
    if name == ".gitignore":
        return GITIGNORE
    if name == "README.md":
        return "# Project\n"
    if not description:
        return ""
    if name.endswith(".py"):
        return f'"""{description}"""\n'
    return f"# {description}\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Create the missing files and print what was done."""
    parser = argparse.ArgumentParser(description="Create the standard project structure.")
    parser.add_argument("root", type=Path, help="the project's root folder")
    parser.add_argument("--api", action="store_true", help="add a web API")
    parser.add_argument("--rag", action="store_true", help="add document ingestion and search")
    parser.add_argument("--agents", action="store_true", help="add agents and a workflow")
    parser.add_argument("--dry-run", action="store_true", help="list the files, write nothing")
    args = parser.parse_args(argv)

    if not args.root.is_dir():
        print(f"error: {args.root} is not a folder", file=sys.stderr)
        return 1

    created = kept = 0
    for path, description in plan_files(args.api, args.rag, args.agents):
        target = args.root / path
        if target.exists():
            kept += 1
            continue
        created += 1
        print(f"create {path}")
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(stub_content(path, description), encoding="utf-8", newline="\n")
    verb = "would create" if args.dry_run else "created"
    print(f"{verb} {created} files, kept {kept} existing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
