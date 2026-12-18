"""Small helpers shared by tests that write item files."""

from pathlib import Path


def put(path: Path, text: str) -> Path:
    """Write a file, creating the item folder it lives in."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


# The smallest plan that passes the plan check while every task is still not-started; it ends
# with the quality gate (kitlib/verify.py), as every new plan does.
VERIFY = (
    "## Verify\n\nFormat: `make fmt-check`\nLint: `make lint`\nTest: `make test`\n"
    "Coverage: `make coverage` · floor 80%\nGate: `make check`\n\n"
)
# What a builder reports for a task (TASK_CHECKS) and for the whole feature.
TASK_CHECKS = ("--check", "format=0", "--check", "lint=0", "--check", "test=0")
FEATURE_CHECKS = (*TASK_CHECKS, "--check", "coverage=0", "--check", "gate=0")
PLAN = (
    "---\nfeat: FEAT-001\ntype: plan\nstatus: draft\ntasks: []\n---\n\n"
    "## Context\n\nApproach: implement the criteria in the existing module.\n"
    "Read first: None — new module\nCommands: test `make test` · gate `make check`\n\n"
    "## Feature DoD\n\n- Every criterion has a passing test; `make check` is green.\n\n"
    + VERIFY
    + "## Open Dev questions\n\nNone\n"
)


def task_block(n: int, title: str = "[backend] Criterion", done: str = "criterion verified") -> str:
    """One task in the current shape: traces, one Do step, Done when."""
    return (
        f"### TASK-001-{n} — {title}\nTraces to: AC-001-{n}\nDo:\n  1. Meet the criterion.\n"
        f"Done when: {done}\n"
    )


def _tasks_home(path: Path) -> tuple[Path, str]:
    """(scope base, feature) for a feature folder path `work/<group>/FEAT-NNN/...`."""
    feat = path.name.split(".")[0]
    return path.parents[3], feat


def put_tasks(path: Path, text: str) -> Path:
    """Write a tasks document into its feature's Tasks section (kitlib/taskdoc.py).

    `path` names the feature folder's `FEAT-NNN` file; a feature with no file yet gets a
    minimal one to hold the section.
    """
    from kitlib import paths, taskdoc

    base, feat = _tasks_home(path)
    if not paths.feature_doc(base, feat).is_file():
        put(path.parent / f"{feat}.feature.md", f"---\nid: {feat}\n---\n\n# Feature\n")
    return taskdoc.write(base, feat, text)


def read_tasks(path: Path) -> str:
    """The tasks document of the feature `path` names (see put_tasks)."""
    from kitlib import taskdoc

    base, feat = _tasks_home(path)
    return taskdoc.read(base, feat)
