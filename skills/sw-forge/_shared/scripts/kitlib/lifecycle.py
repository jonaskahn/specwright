"""Durable, local lifecycle decisions and a rebuildable per-item board.

Decision records never grant approval or remote permission. A lock and pending
journal make incomplete multi-file writes visible instead of reporting success.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from kitlib import (
    blockers,
    frontmatter,
    fsio,
    hashing,
    ids,
    increment,
    paths,
    review,
    tables,
    workspace,
    writelog,
)

VERSION = 1
ACTIONS = {
    "submit-review",
    "return-spec",
    "return-review",
    "reopen-shape",
    "accept-slice",
    "request-publish",
    "defer-publish",
    "set-destination",
}
INVALIDATES = {"return-spec", "return-review", "reopen-shape"}


def decisions(base: Path, key: str) -> list[dict]:
    """Read only locally executed lifecycle records; reject forks and broken chains."""
    records = []
    for path in paths.record_files(base, "DEC"):
        if path.is_symlink():
            raise ValueError("symlink decision record")
        parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
        fm = parsed.fm or {}
        if fm.get("subtype") != "lifecycle" or fm.get("target") != key:
            continue
        if (
            parsed.error
            or fm.get("schema_version") != VERSION
            or fm.get("action") not in ACTIONS
            or fm.get("origin") != "local-transition"
            or fm.get("status") != "accepted"
            or fm.get("id") != ids.id_from_name(path.name)
        ):
            raise ValueError(f"invalid lifecycle decision: {path.name}")
        records.append(fm)
    by_id = {r["id"]: r for r in records}
    chain = []
    previous = ""
    while len(chain) < len(records):
        following = [r for r in records if r.get("predecessor", "") == previous]
        if len(following) != 1:
            raise ValueError(f"conflicting lifecycle history for {key}")
        current = following[0]
        if current["id"] in {r["id"] for r in chain}:
            raise ValueError("cyclic lifecycle history")
        chain.append(current)
        previous = current["id"]
    if len(by_id) != len(chain):
        raise ValueError("duplicate lifecycle identity")
    return chain


def pending_blocks(base: Path, key: str) -> bool:
    """Whether an unfinished lifecycle transaction makes this feature's state unknowable.

    The journal names its target: only that feature is invalidated, every other feature keeps
    its approval. A journal that cannot be read, or names no target, could be about any feature,
    so it holds all of them until someone recovers it."""
    path = base / paths.LIFECYCLE_PENDING
    if not path.exists():
        return False
    try:
        target = json.loads(path.read_text(encoding="utf-8")).get("target")
    except (OSError, ValueError, AttributeError):
        return True
    return not isinstance(target, str) or not target.strip() or target == key


def approval_state(base: Path, feat: str, text: str) -> str:
    fm = frontmatter.parse(text).fm or {}
    signoffs = fm.get("signoffs") or []
    if not signoffs:
        return "unknown"
    manifest = workspace.load(base / "project.yaml")
    scope = str(manifest["scope"])
    try:
        history = decisions(base, f"{scope}:{feat}")
    except ValueError:
        return "invalidated"
    invalidation = next((r for r in reversed(history) if r["action"] in INVALIDATES), None)
    if invalidation:
        if fm.get("approval_after") != invalidation["id"]:
            return "invalidated"
        old = set(invalidation.get("signoffs") or [])
        signoffs = [s for s in signoffs if s not in old]
    if pending_blocks(base, f"{scope}:{feat}"):
        return "invalidated"
    digest = hashing.short(hashing.draft_hash(text))
    return "fresh" if any(review.line_counts(s, digest) for s in signoffs) else "stale"


def _approval_label(base: Path, text: str, state: str) -> str:
    """The plain word for the approval: accepted, signed-off, stale or unknown."""
    if not text or state in ("unknown", "invalidated"):
        return state
    fm = frontmatter.parse(text).fm or {}
    label = review.approval_label(text, fm.get("signoffs") or [])
    return label if label != "stale" or state == "stale" else state


def _registry(base: Path):
    return tables.parse((base / ".metadata/id-registry.md").read_text(encoding="utf-8")).table


def publication(base: Path, key: str) -> dict:
    registry = _registry(base)
    state = registry.get(key, "State") if registry else None
    jira = registry.get(key, "Tracker key") if registry else None
    digest = registry.get(key, "Last published draft hash") if registry else None
    return {
        "published": state == "published" and bool(digest and digest != "—"),
        "tracker": jira if jira and jira != "—" else None,
        "hash": digest,
    }


def _tasks_state(base: Path, feat: str) -> dict:
    """The tasks layer of one accepted feature: its state, decisions to take in, and what
    holds it back on the BA side (chain.tasks_gate). Never anything the Dev role does."""
    from kitlib import chain

    row = chain.feature_state(base, feat)["tasks"]
    held = chain.tasks_gate(base, feat) if row["state"] != "confirmed" else []
    return {"state": row["state"], "pending": row["pending"], "held": held}


def feature(base: Path, key: str, status: str = "reserved") -> dict:
    feat = key.split(":")[-1]
    path = paths.feature_doc(base, feat)
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    parsed = frontmatter.parse(text)
    fm = parsed.fm or {}
    status = str(fm.get("status", status))
    result = {
        "id": key,
        "status": status,
        "station": "spec",
        "condition": "not-started",
        "blockers": [],
        "available": [],
        "approval": "unknown",
        "approval_label": "unknown",
        "publication": publication(base, key),
        "planning": {"passing": False},
    }
    if status in ("withdrawn", "superseded"):
        result.update(station="inactive", condition="complete")
        return result
    try:
        history = decisions(base, key)
        if pending_blocks(base, key):
            raise ValueError("incomplete lifecycle transaction; inspect lifecycle-pending.json")
        if text and (parsed.error or not parsed.fm):
            raise ValueError("invalid feature front matter")
        result["approval"] = approval_state(base, feat, text) if text else "unknown"
        result["approval_label"] = _approval_label(base, text, result["approval"])
        latest = next((r for r in reversed(history) if r["action"] != "set-destination"), {})
        action = latest.get("action")
        destination = next(
            (r["destination"] for r in reversed(history) if r.get("destination")), None
        )
        result["destination"] = destination or workspace.output_default(base, key.split(":")[0])
        if action == "reopen-shape":
            result.update(station="shape", condition="in-progress", available=["accept-slice"])
        elif not text:
            result["available"] = ["sw-craft"]
        elif status == "draft":
            result.update(condition="in-progress", available=["sw-craft", "submit-review"])
        elif status == "in-review" or result["approval"] in ("stale", "invalidated"):
            result.update(station="review", condition="in-progress", available=["sw-craft"])
        elif status == "done":
            # Every task carries evidence: the work is finished. No further station runs, so a
            # missing plan file cannot hold a completed feature back.
            result.update(station="plan", condition="complete", available=[])
            if not result["publication"]["published"]:
                result["available"].append("request-publish")
                if action == "request-publish":
                    result.update(station="publish", condition="in-progress", available=["sw-ship"])
        elif status in ("accepted", "published", "ready-for-dev", "in-development"):
            from kitlib import task_validation

            planning = task_validation.planning(base, feat)
            result["planning"] = planning
            partial = bool(planning.get("partial"))
            # `in-development` comes from sw-forge's task ledger: the feature is accepted and
            # the tasks decide whether planning has finished. A partial plan is a deliberate
            # stop point: some tasks are planned, the rest wait just-in-time.
            result.update(
                station="plan",
                condition=(
                    "in-progress"
                    if status == "in-development" or partial
                    else "complete"
                    if planning["passing"]
                    else "blocked"
                ),
                blockers=planning["findings"] if not partial else [],
                available=["sw-forge"],
            )
            # Tasks are the BA's: an accepted feature whose tasks are missing, stale or not
            # confirmed sits at `tasks`, so a generic continue routes it to sw-craft and never
            # tells the BA to wait for the Dev role.
            tasks = _tasks_state(base, feat)
            if fm.get("origin") == "as-is" and tasks["state"] == "missing":
                # Version 1 is already built: no tasks, no plan. Its gaps and changes come
                # as nested CRs, each with its own tasks.
                result.update(station="plan", condition="complete", blockers=[], available=[])
            elif tasks["state"] != "confirmed" or tasks["pending"]:
                result.update(
                    station="tasks",
                    condition=(
                        "blocked"
                        if tasks["held"]
                        else "not-started"
                        if tasks["state"] == "missing"
                        else "in-progress"
                    ),
                    blockers=tasks["held"],
                    available=["sw-craft"],
                    tasks=tasks["state"],
                )
            # Publishing needs an accepted feature, not a plan; the level is the user's choice.
            if not result["publication"]["published"]:
                result["available"].append("request-publish")
                if action == "request-publish":
                    result.update(station="publish", condition="in-progress", available=["sw-ship"])
        else:
            raise ValueError(f"unknown feature status: {status}")
        if status in ("published", "ready-for-dev") and not result["publication"]["published"]:
            result["blockers"].append("published status lacks registry publication evidence")
            result["condition"] = "blocked"
    except (ValueError, OSError, KeyError) as exc:
        result.update(condition="unknown", blockers=[str(exc)], available=[])
    return result


def input_hash(base: Path) -> str:
    """Bind confirmation to current artifacts, decisions and mappings, not a cache."""
    files = []
    for folder in (paths.ANALYSIS, paths.WORK, paths.RECORDS, paths.SNAPSHOTS):
        files.extend(
            p
            for p in (base / folder).rglob("*.md")
            if not p.is_symlink() and not paths.is_view(p, base)
        )
    files += [
        base / "project.yaml",
        base / ".metadata/id-registry.md",
        base / ".metadata/generated/lint-report.md",
    ]
    payload = [
        (str(p.relative_to(base)), hashing.bytes_hash(p.read_bytes()))
        for p in sorted(set(files))
        if p.is_file()
    ]
    return hashing.text_hash(json.dumps(payload, sort_keys=True))


def transition(
    base: Path, key: str, action: str, *, confirm: str | None = None, destination: str | None = None
) -> dict:
    """Preview unless the exact current token is supplied. No remote operations."""
    scope = str(workspace.load(base / "project.yaml")["scope"])
    if not key.startswith(scope + ":") or not ids.matches_type("feature", key.split(":")[-1]):
        raise ValueError("transition requires a qualified feature in the resolved scope")
    if action not in ACTIONS:
        raise ValueError("unsupported lifecycle action")
    if destination is not None and destination not in ("markdown", "tracker", "both"):
        raise ValueError("invalid destination")
    log = base / ".metadata/write-log.md"
    if action in (
        "defer-publish",
        "return-spec",
        "return-review",
        "reopen-shape",
    ) and writelog.uncertain(log):
        raise ValueError("remote write uncertainty requires recovery before local rollback")
    current = feature(base, key)
    if current["condition"] == "unknown" or current["station"] == "inactive":
        raise ValueError("cannot transition unknown or inactive feature")
    if action == "request-publish" and "request-publish" not in current["available"]:
        raise ValueError("publication requires an accepted feature with a current approval")
    if action == "defer-publish" and current["station"] != "publish":
        raise ValueError("feature is not awaiting publication")
    if action in INVALIDATES:
        increment.guard(base, key.split(":")[-1], "go back a station")
    if action in ("return-spec", "return-review"):
        touched = increment.touched(base, key.split(":")[-1])
        if touched:
            raise ValueError(
                f"{key.split(':')[-1]} is touched by building ({'; '.join(touched)}): it does not "
                "go back a station. Open a change request for it: record.py change --of "
                f"{key.split(':')[-1]} --title '<the change>' (a nested CR inside the feature)"
            )
    allowed_from = {
        "return-spec": {"review", "tasks", "plan", "publish"},
        "reopen-shape": {"spec"},
    }
    if action in allowed_from and current["station"] not in allowed_from[action]:
        raise ValueError("transition does not target an earlier station")
    if action == "submit-review" and current["station"] != "spec":
        raise ValueError("only a draft in spec can be submitted")
    if action == "submit-review":
        # Every business question closes before review, blocking or not. A question that only
        # a developer can settle is recorded with `--stage dev` and waits for sw-forge.
        open_spec = blockers.open_questions(base, scope, key.split(":")[-1], stage="spec")
        if open_spec:
            names = ", ".join(q for q, _ in open_spec)
            raise ValueError(
                f"open questions are unanswered: {names}; answer them first "
                "(a question only a developer can settle is recorded with --stage dev)"
            )
    if action == "accept-slice" and current["station"] != "shape":
        raise ValueError("feature slice is not reopened")
    if action == "return-review" and current["station"] not in ("tasks", "plan"):
        raise ValueError("return-review requires an approved feature in tasks or plan")
    if (
        action in ("return-spec", "return-review", "reopen-shape")
        and current["publication"]["published"]
    ):
        raise ValueError(
            "published requirements require the baseline and change-request amendment path"
        )
    if action == "set-destination" and destination is None:
        raise ValueError("set-destination requires a destination")
    feat = key.split(":")[-1]
    feature_doc = paths.feature_doc(base, feat)
    for protected in (base / paths.RECORDS, base / ".metadata", feature_doc):
        if protected.is_symlink() or not protected.resolve().is_relative_to(base.resolve()):
            raise ValueError("transition paths must remain inside the scope and not be symlinks")
    if not feature_doc.is_file():
        raise ValueError("create the reserved feature feature before transitioning")
    if action == "submit-review":
        report = base / ".metadata/generated/lint-report.md"
        if not report.is_file() or "0 blocking error(s)" not in report.read_text(encoding="utf-8"):
            raise ValueError("a passing lint gate is required before submission")
    history = decisions(base, key)
    fingerprint = input_hash(base)
    payload = {"target": key, "action": action, "destination": destination, "inputs": fingerprint}
    digest = hashing.short(hashing.text_hash(json.dumps(payload, sort_keys=True)))
    token = f"TRANSITION {key} {action} {digest}"
    result = {**payload, "confirm": token, "applied": False}
    if confirm is None:
        return result
    if confirm != token:
        raise ValueError("confirmation does not match the current transition")
    lock = base / ".metadata/run/lifecycle.lock"
    with lock.open("x", encoding="utf-8"):
        try:
            if input_hash(base) != fingerprint:
                raise ValueError("workspace changed; regenerate transition preview")
            pending = base / ".metadata/run/lifecycle-pending.json"
            if pending.exists():
                raise ValueError("an incomplete lifecycle transaction needs recovery")
            text = feature_doc.read_text(encoding="utf-8")
            fm, body = frontmatter.split(text)
            identity = ids.next_id("DEC", ids.taken_ids(base))
            record = {
                "id": identity,
                "type": "dec",
                "title": f"{key} {action}",
                "aliases": [],
                "subtype": "lifecycle",
                "status": "accepted",
                "schema_version": VERSION,
                "origin": "local-transition",
                "scope": scope,
                "target": key,
                "affects": [key],
                "action": action,
                "predecessor": history[-1]["id"] if history else "",
                "expected_inputs": fingerprint,
                "confirmation": token,
                "confirmed_at": datetime.now(timezone.utc).isoformat(),
                "signoffs": list(fm.get("signoffs") or []),
            }
            if destination:
                record["destination"] = destination
            statuses = {
                "submit-review": "in-review",
                "return-review": "in-review",
                "return-spec": "draft",
                "reopen-shape": "draft",
                "accept-slice": "draft",
            }
            if action in statuses:
                fm["status"] = statuses[action]
            updated = frontmatter.render(fm, body)
            fsio.atomic_write(pending, json.dumps({**result, "record": identity}) + "\n")
            fsio.atomic_write(feature_doc, updated)
            target = paths.record_dir(base, identity) / ids.record_filename(
                identity, record["title"]
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8") as handle:
                handle.write(frontmatter.render(record, f"# {key}: {action}\n"))
            pending.unlink()
            return {**result, "applied": True, "record": identity}
        finally:
            lock.unlink()
