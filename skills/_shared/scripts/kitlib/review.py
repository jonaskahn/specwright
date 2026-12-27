"""Verify human approval evidence and promote only a current, reviewed draft."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from kitlib import audience, frontmatter, hashing, markdown, miniyaml, schema

MARKER = re.compile(r"\[sw:approve ([A-Z]{2,5}:FEAT-\d{3}) sha256:([0-9a-f]{12})\]")
SAFE_URL = re.compile(r"^https://[^\s]+$")
# The owner's plain-words acceptance, bound to the draft hash:
# `self | accept | sha256:<12> | <date>`.
ACCEPT_LINE = re.compile(
    r"^self \| accept \| sha256:([0-9a-f]{12}) \| \d{4}-\d{2}-\d{2}(?: #\d+)?$"
)
TERMINAL = {"withdrawn", "superseded", "published", "ready-for-dev"}


class ApprovalError(ValueError):
    """Evidence is absent, unverifiable or bound to another draft."""


KINDS = {"comment", "transition", "pr", "chat", "meeting"}
# Chat and meeting evidence is the weakest: a project opts in and the reference must be auditable.
OPT_IN = {"chat", "meeting"}


@dataclass
class Evidence:
    kind: str  # comment, transition, pr, chat or meeting
    author: str  # the approver's account ID
    url: str
    body: str = ""
    verified: bool = True
    role: str = ""
    name: str = ""
    session_ref: str = ""


def approver_records(manifest: Path) -> list[dict]:
    data = miniyaml.loads(manifest.read_text(encoding="utf-8"))
    return [dict(person) for person in data.get("approvers") or []]


def approvers(manifest: Path) -> set[str]:
    return {str(person.get("account_id")) for person in approver_records(manifest)}


def allowed_kinds(manifest: Path) -> list[str]:
    data = miniyaml.loads(manifest.read_text(encoding="utf-8"))
    kinds = (data.get("evidence") or {}).get("allowed_kinds")
    return [str(k) for k in kinds] if kinds else list(schema.DEFAULT_EVIDENCE_KINDS)


def marker_for(draft: str, scope_id: str) -> str:
    return f"[sw:approve {scope_id} sha256:{hashing.short(hashing.draft_hash(draft))}]"


def verify_evidence(draft: str, scope_id: str, manifest: Path, evidence: Evidence) -> dict:
    """Accept only a configured approver, an HTTPS reference and a matching draft hash."""
    if not evidence.verified:
        raise ApprovalError("evidence identity has not been verified")
    if evidence.kind not in KINDS:
        raise ApprovalError("unknown evidence kind")
    if not SAFE_URL.match(evidence.url):
        raise ApprovalError("evidence URL must be https")
    person = next(
        (p for p in approver_records(manifest) if str(p.get("account_id")) == evidence.author),
        None,
    )
    if person is None:
        raise ApprovalError("author is not a configured approver")
    for field, given in (("role", evidence.role), ("name", evidence.name)):
        if given and str(person.get(field, "")).casefold() != given.strip().casefold():
            raise ApprovalError(f"{field} does not match the configured approver")
    if evidence.kind in OPT_IN:
        if evidence.kind not in allowed_kinds(manifest):
            raise ApprovalError(f"this project does not accept {evidence.kind} evidence")
        if not evidence.session_ref.strip():
            raise ApprovalError(
                f"{evidence.kind} evidence needs a session reference to audit later"
            )
    if evidence.kind in ("comment", *OPT_IN):
        match = MARKER.search(evidence.body)
        if not match:
            raise ApprovalError("comment lacks an approval marker")
        if match.group(1) != scope_id:
            raise ApprovalError("approval marker refers to another feature")
        if match.group(2) != hashing.short(hashing.draft_hash(draft)):
            raise ApprovalError("approval marker hash does not match the current draft")
    elif evidence.kind == "pr" and not re.search(r"/pull/\d+", evidence.url):
        raise ApprovalError("PR evidence must name a pull request")
    elif evidence.kind == "transition" and "transition" not in evidence.body.lower():
        raise ApprovalError("transition evidence must name the transition")
    digest = hashing.short(hashing.draft_hash(draft))
    signoff = f"{evidence.author} | {evidence.kind} | sha256:{digest} | {evidence.url}"
    if evidence.kind in OPT_IN:
        signoff += f" | session:{' '.join(evidence.session_ref.split())}"
    return {"status": "accepted", "signoff": signoff, "verified": evidence.verified}


def _guard(manifest: Path, scope_id: str) -> dict | None:
    """Shared checks before a draft becomes accepted; returns (history, latest invalidation)."""
    from kitlib import lifecycle

    history = lifecycle.decisions(manifest.parent, scope_id)
    latest = next((r for r in reversed(history) if r["action"] != "set-destination"), {})
    if latest.get("action") == "reopen-shape":
        raise ApprovalError("accept the reopened feature slice before review")
    if lifecycle.pending_blocks(manifest.parent, scope_id):
        raise ApprovalError("incomplete lifecycle transaction requires recovery")
    invalidation = next(
        (r for r in reversed(history) if r["action"] in lifecycle.INVALIDATES), None
    )
    return invalidation


def _record(text: str, line: str, invalidation: dict | None) -> str:
    fm, body = frontmatter.split(text)
    if invalidation:
        fm["approval_after"] = invalidation["id"]
    fm["status"] = "accepted"
    fm["signoffs"] = [*(fm.get("signoffs") or []), line]
    return frontmatter.render(fm, body)


def promote(draft_path: Path, scope_id: str, manifest: Path, evidence: Evidence) -> str:
    """Write status and signoff only after evidence passes; keep the body and hash stable."""
    original = draft_path.read_text(encoding="utf-8")
    result = verify_evidence(original, scope_id, manifest, evidence)
    invalidation = _guard(manifest, scope_id)
    if invalidation and result["signoff"] in (invalidation.get("signoffs") or []):
        raise ApprovalError("approval was invalidated; provide fresh evidence")
    return _record(original, result["signoff"], invalidation)


UI_STATES = ("default", "empty", "loading", "error")
MIN_CRITERIA = 2


def rules_without_example(rules: str, criteria: str) -> list[str]:
    """Rules nobody can check by example: no `Example:` on the rule, and no criterion, table row
    or table heading that names it. Each is returned as its first words."""
    found = []
    for item in re.split(r"\n(?=\s*[-*] (?:\*\*)?BR-)", rules):
        text = item.strip().lstrip("-* ").replace("**", "")
        if not text or text.lower().startswith("none") or re.search(r"\bExample:\s*\S", text, re.I):
            continue
        rule = re.match(r"BR-\d{3}", text)
        if rule is None or not re.search(rf"\b{rule.group(0)}\b", criteria):
            found.append(" ".join(text.split()[:6]))
    return found


def ui_ready(ui: str) -> bool:
    """UI/UX names the four states, or the section itself starts with None."""
    return all(word in ui.lower() for word in UI_STATES) or ui.strip().lower().startswith("none")


def _write_dor(draft_path: Path, text: str) -> None:
    """Write the readiness checklist beside the feature and refuse when a check fails."""
    _, body = frontmatter.split(text)
    sections = markdown.sections(body)

    def section(name: str) -> str:
        # Only Goal and Acceptance criteria are required; an absent section reads as None.
        return sections[name].text if name in sections else "None — not written"

    goal, rules, nfr = section("Goal"), section("Business rules"), section("Non-functional")
    ui, questions = section("UI/UX"), section("Open questions")
    ac = markdown.ac_blocks(sections.get("Acceptance criteria"))
    # A business objective is checked at publish (L-005), not here.
    checks = [
        ("At least two acceptance criteria", len(ac) >= MIN_CRITERIA),
        (
            "Rules have a worked example, a criterion that names them or an explicit none",
            not rules_without_example(rules, section("Acceptance criteria")),
        ),
        (
            "Non-functional states a measure or an explicit none",
            any(char.isdigit() for char in nfr) or nfr.strip().lower().startswith("none"),
        ),
        ("UI names the four states or an explicit none", ui_ready(ui)),
        (
            "Open questions are resolved or explicitly none",
            questions.strip() == "None" or questions.strip().lower().startswith("none"),
        ),
        ("Goal has no placeholder brackets", "<" not in goal),
    ]
    lines = ["# Definition of ready", ""]
    lines += [f"- [{'x' if ok else ' '}] {name}" for name, ok in checks]
    if audience.profile(audience.near(draft_path))["dor_file"]:
        folder = draft_path.parent / "review"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "dor.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    failed = [name for name, ok in checks if not ok]
    if failed:
        raise ApprovalError("definition of ready failed: " + ", ".join(failed))


def accept(draft_path: Path, scope_id: str, manifest: Path, today: date | None = None) -> str:
    """The owner's plain-words acceptance, bound to the current draft hash.

    It needs no approver and no URL. The line goes stale the moment the content changes,
    exactly like a formal sign-off.
    """
    original = draft_path.read_text(encoding="utf-8")
    fm, _ = frontmatter.split(original)
    if str(fm.get("status")) in TERMINAL:
        raise ApprovalError(
            f"a {fm.get('status')} feature changes only through a change request, not an accept"
        )
    report = manifest.parent / ".metadata/generated/lint-report.md"
    if not report.is_file() or "0 blocking error(s)" not in report.read_text(encoding="utf-8"):
        raise ApprovalError("a passing lint gate is required before accepting")
    _write_dor(draft_path, original)
    invalidation = _guard(manifest, scope_id)
    digest = hashing.short(hashing.draft_hash(original))
    line = f"self | accept | sha256:{digest} | {(today or date.today()).isoformat()}"
    spent = {*(fm.get("signoffs") or []), *((invalidation or {}).get("signoffs") or [])}
    n = 1
    candidate = line
    while candidate in spent:  # a fresh confirmation after a return is never the old line again
        n += 1
        candidate = f"{line} #{n}"
    return _record(original, candidate, invalidation)


def line_counts(line: object, digest: str) -> bool:
    """True when one signoffs entry (an accept line or a formal sign-off) binds this content."""
    text = str(line)
    if digest in text and "https://" in text:
        return True
    match = ACCEPT_LINE.match(text)
    return bool(match) and match.group(1) == digest


def approval_label(text: str, signoffs: list) -> str:
    """`signed-off`, `accepted`, `stale` or `unknown` for one draft's lines."""
    if not signoffs:
        return "unknown"
    digest = hashing.short(hashing.draft_hash(text))
    if any(digest in str(s) and "https://" in str(s) for s in signoffs):
        return "signed-off"
    accepted = any((m := ACCEPT_LINE.match(str(s))) and m.group(1) == digest for s in signoffs)
    if accepted:
        return "accepted"
    return "stale"


def stale(draft: str, signoffs: list[str]) -> bool:
    expected = hashing.short(hashing.draft_hash(draft))
    return not any(line_counts(line, expected) for line in signoffs)
