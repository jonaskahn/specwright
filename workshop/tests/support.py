"""Small helpers shared by tests that write item files."""

from pathlib import Path


def put(path: Path, text: str) -> Path:
    """Write a file, creating the item folder it lives in."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


# The smallest plan that passes the plan check while every task is still not-started.
PLAN = (
    "---\nfeat: FEAT-001\ntype: plan\nstatus: draft\ntasks: []\n---\n\n"
    "## Context\n\nApproach: implement the criteria in the existing module.\n"
    "Read first: None — new module\nCommands: test `make test` · gate `make check`\n\n"
    "## Feature DoD\n\n- Every criterion has a passing test; `make check` is green.\n\n"
    "## Open Dev questions\n\nNone\n"
)


def task_block(n: int, title: str = "[backend] Criterion", done: str = "criterion verified") -> str:
    """One task in the current shape: traces, one Do step, Done when."""
    return (
        f"### TASK-001-{n} — {title}\nTraces to: AC-001-{n}\nDo:\n  1. Meet the criterion.\n"
        f"Done when: {done}\n"
    )
