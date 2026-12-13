"""The quality gate every plan ends with, and the evidence that it passed.

A plan's `## Verify` section names one command per check, taken from the locked stack and the
foundation (`stack.py show`, `make check`):

    ## Verify

    Format: `make format-check`
    Lint: `make lint`
    Test: `make test`
    Coverage: `make coverage` · floor 80%
    Gate: `make check`
    E2E: `make e2e`                 only when the foundation chose end-to-end tests

A check the project does not have reads `None — <reason>`; the gate never does. `E2E:` is
optional; when the plan names it, the feature is verified with it too. Done is then
proven, never just claimed, and Specwright still runs no code: the builder runs the commands
and reports each exit code.

    a task      `forge.py status TASK done --check format=0 --check lint=0 --check test=0
                --evidence "…"`: every task-level check the plan names, each exit 0
    a feature   `forge.py verify --feat FEAT-NNN --check <all five>=0 --dod --evidence "…"`
                once every task is done: the whole gate with coverage, every Feature DoD line
                met. Recorded as `verified:` in each plan; the feature reaches `done` only then.

A task that changes after the feature was verified clears the record (`clear`). A plan written
before this section existed (no `## Verify`, status past draft) keeps the older rule.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from kitlib import frontmatter, fsio, plan_doc

SECTION = "Verify"
REQUIRED = ("format", "lint", "test", "coverage", "gate")
# Optional: present only when the foundation chose end-to-end tests (`make e2e`). They need the
# running app, so they prove the feature, not each task.
OPTIONAL = ("e2e",)
CHECKS = REQUIRED + OPTIONAL
TASK_CHECKS = ("format", "lint", "test")
FIELDS = {**{name: name.capitalize() for name in REQUIRED}, "e2e": "E2E"}
VERIFIED = "verified"
_COMMAND = re.compile(r"`[^`]+`")
_FLOOR = re.compile(r"\bfloor\s+\d+(?:\.\d+)?\s*%", re.I)
_NONE = re.compile(r"^none\b\s*[—–-]+\s*\S", re.I)
_CHECK = re.compile(r"^([a-z]+)=(-?\d+)$")


def _lines(plan: plan_doc.Plan) -> dict[str, str]:
    sec = plan.sections.get(SECTION)
    out: dict[str, str] = {}
    for _, line in sec.lines if sec else []:
        head, sep, value = line.strip().lstrip("-* ").partition(":")
        if sep and head.strip() in FIELDS.values():
            out[head.strip().lower()] = value.strip()
    return out


def commands(plan: plan_doc.Plan) -> dict[str, str | None]:
    """Each check the section names: its command line, or None for `None — reason`."""
    return {name: (None if _NONE.match(value) else value) for name, value in _lines(plan).items()}


def has_section(plan: plan_doc.Plan | None) -> bool:
    return plan is not None and SECTION in plan.sections


def section_findings(feat: str, plan: plan_doc.Plan) -> list[str]:
    """What keeps the Verify section from being run as written."""
    if not has_section(plan):
        return [f"{feat}: plan section '{SECTION}' is missing"]
    lines = _lines(plan)
    out = []
    for name in CHECKS:
        value = lines.get(name)
        label = FIELDS[name]
        if value is None:
            if name in REQUIRED:
                out.append(f"{feat}: Verify has no {label}: line")
        elif _NONE.match(value):
            if name == "gate":
                out.append(f"{feat}: Verify Gate cannot be None: the gate is the one command")
        elif not _COMMAND.search(value):
            out.append(f"{feat}: Verify {label}: needs the command in backticks, or None — why")
        elif name == "coverage" and not _FLOOR.search(value):
            out.append(f"{feat}: Verify Coverage: names no floor, e.g. `make coverage` · floor 80%")
    return out


def needed(plan: plan_doc.Plan, level: str) -> list[str]:
    """The checks done needs at this level (`task` or `feature`): the ones with a command."""
    names = TASK_CHECKS if level == "task" else CHECKS
    found = commands(plan)
    return [n for n in names if found.get(n)]


def parse_checks(values: list[str] | None) -> dict[str, int]:
    """`["test=0", "lint=0"]` → {"test": 0, "lint": 0}."""
    out: dict[str, int] = {}
    for raw in values or []:
        match = _CHECK.match(raw.strip().lower())
        if not match or match.group(1) not in CHECKS:
            raise ValueError(f"--check takes NAME=EXIT with NAME one of {', '.join(CHECKS)}: {raw}")
        out[match.group(1)] = int(match.group(2))
    return out


def check_findings(plan: plan_doc.Plan, given: dict[str, int], level: str) -> list[str]:
    """Why the reported checks do not prove done: one missing or failing, one per line."""
    out = []
    for name in needed(plan, level):
        if name not in given:
            out.append(f"{name}: not reported (`{_first_command(plan, name)}`, --check {name}=0)")
        elif given[name] != 0:
            out.append(f"{name}: exit {given[name]}; fix it and run it again")
    return out


def _first_command(plan: plan_doc.Plan, name: str) -> str:
    value = commands(plan).get(name) or ""
    found = _COMMAND.search(value)
    return found.group(0).strip("`") if found else name


def render(given: dict[str, int]) -> str:
    """`format 0 · lint 0 · test 0`, in check order."""
    return " · ".join(f"{n} {given[n]}" for n in CHECKS if n in given)


def record(base: Path, feat: str, given: dict[str, int], evidence: str) -> list[str]:
    """Write `verified:` into each plan of the feature that has a Verify section."""
    written = []
    line = f"{date.today().isoformat()} | {render(given)} | dod met | {evidence.strip()}"
    for plan in plan_doc.load_all(base, feat):
        if has_section(plan):
            text = plan.path.read_text(encoding="utf-8")
            fsio.atomic_write(plan.path, frontmatter.update(text, {VERIFIED: line}))
            written.append(plan.path.name)
    return written


def clear(base: Path, feat: str) -> None:
    """A task changed after the feature was verified: the record no longer holds."""
    for plan in plan_doc.load_all(base, feat):
        if plan.fm.get(VERIFIED):
            text = plan.path.read_text(encoding="utf-8")
            fm, body = frontmatter.split(text)
            fm = {k: v for k, v in (fm or {}).items() if k != VERIFIED}
            fsio.atomic_write(plan.path, frontmatter.render(fm, body))


def is_verified(base: Path, feat: str) -> bool:
    """Every plan with a Verify section carries a record; a plan without one needs none."""
    return all(p.fm.get(VERIFIED) for p in plan_doc.load_all(base, feat) if has_section(p))


def required(plan: plan_doc.Plan) -> bool:
    """New and draft plans need the section; an older plan already past draft keeps its rule."""
    return has_section(plan) or str(plan.fm.get("status", "draft")) == "draft"
