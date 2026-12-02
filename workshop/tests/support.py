"""Small builders shared by tests that write a feature's tasks and plan."""

# The smallest plan that passes the plan check for tasks TASK-001-1 and TASK-001-2.
PLAN = (
    "---\nfeat: FEAT-001\ntype: plan\nstatus: draft\ntasks: [TASK-001-1, TASK-001-2]\n---\n\n"
    "## Context\n\nApproach: implement the criteria in the existing module.\n"
    "Read first: None — new module\nCommands: test `make test` · gate `make check`\n\n"
    "## Feature DoD\n\n- Every criterion has a passing test; `make check` is green.\n\n"
    "## Open Dev questions\n\nNone\n"
    + "".join(
        f"\n### TASK-001-{n} — [backend] Criterion\n\nFiles: src/criterion_{n}.py (changed)\n"
        f"Change: meet criterion {n}.\nTests: criterion {n} input → verified\n"
        for n in (1, 2)
    )
)


def task_block(n: int, title: str = "[backend] Criterion", done: str = "criterion verified") -> str:
    """One task in the current shape: traces, one Do step, Done when."""
    return (
        f"### TASK-001-{n} — {title}\nTraces to: AC-001-{n}\nDo:\n  1. Meet the criterion.\n"
        f"Done when: {done}\n"
    )
