"""Create and change questions, decisions, reservations and registry rows through one path.

Every operation validates first and builds a plan, so a dry run shows exactly what would be
written. A real run logs an intent, writes atomically, rebuilds the derived trace and graph, and
logs the result; a failure undoes what it wrote. Registry cells go through the ownership check.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from kitlib import (
    candidates,
    cite,
    frontmatter,
    fsio,
    graph,
    groups,
    hashing,
    ids,
    lifecycle,
    paths,
    purpose,
    questions,
    rtm,
    schema,
    workspace,
    writelog,
)
from kitlib import identity as people


class RecordError(ValueError):
    """The request is invalid; nothing was written."""


class AskError(RecordError):
    """A human must supply something first (for example the approvers)."""


@dataclass
class Ctx:
    root: Path
    scope: str
    skill: str
    today: str = field(default_factory=lambda: date.today().isoformat())

    @property
    def base(self) -> Path:
        return workspace.scope_dir(self.root, self.scope)

    @property
    def log(self) -> Path:
        return self.base / ".metadata/write-log.md"

    @property
    def registry(self) -> Path:
        return self.base / ".metadata/id-registry.md"


@dataclass
class Plan:
    summary: list[str] = field(default_factory=list)
    creates: dict[Path, str] = field(default_factory=dict)
    rewrites: dict[Path, str] = field(default_factory=dict)
    registry: list[tuple[str, dict[str, str]]] = field(default_factory=list)
    made: list[str] = field(default_factory=list)
    taken: list[str] = field(default_factory=list)

    def next_id(self, prefix: str, width: int = 3) -> str:
        identity = ids.next_id(prefix, self.taken, width)
        self.taken.append(identity)
        self.made.append(identity)
        return identity


def new_plan(ctx: Ctx) -> Plan:
    return Plan(taken=ids.taken_ids(ctx.base))


# ---- validation -------------------------------------------------------------------------------


def _line(value: str, label: str, limit: int = 160) -> str:
    text = " ".join(str(value).split())
    if not text or len(text) > limit:
        raise RecordError(f"{label} must be one line of 1..{limit} characters")
    return text


def _known(ctx: Ctx) -> set[str]:
    entities, _ = rtm.scan(ctx.root)
    known = set(entities)
    registry = rtm.read_table(ctx.registry, list(schema.REGISTRY_COLUMNS)).table
    known.update(row[0] for row in registry.rows)
    return known


IDEA_ID = re.compile(r"IDEA-[a-z0-9-]+")


def _ctx_for(ctx: Ctx, scope: str) -> Ctx:
    """The same context, pointed at another project of the program (read-only uses)."""
    if scope == ctx.scope:
        return ctx
    from dataclasses import replace

    return replace(ctx, scope=scope)


def open_idea_questions(ctx: Ctx, ideas: list[str] | None = None) -> list[str]:
    """Open, blocking business questions on idea briefs (all ideas, or the named ones)."""
    found = []
    for path in paths.record_files(ctx.base, "Q"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if fm.get("type") != "q" or fm.get("status") not in schema.OPEN_Q:
            continue
        if not graph.is_blocking(fm) or str(fm.get("stage", "spec")) == "dev":
            continue
        named = [str(a) for a in fm.get("affects") or [] if IDEA_ID.fullmatch(str(a))]
        if named and (ideas is None or set(named) & set(ideas)):
            found.append(f"{fm.get('id', path.stem)} ({', '.join(named)})")
    return found


def affects_list(ctx: Ctx, values: list[str], label: str = "affects") -> list[str]:
    """Qualified-if-foreign IDs, each of which must exist or be reserved."""
    if not values:
        raise RecordError(f"{label} needs at least one item")
    known = _known(ctx)
    out = []
    for raw in values:
        if IDEA_ID.fullmatch(raw.strip()):
            # Discovery questions come before any FEAT ID exists; they name the idea brief.
            if not (ctx.base / "analysis/ideas" / f"{raw.strip()}.md").is_file():
                raise RecordError(f"{label}: {raw.strip()} has no brief in analysis/ideas/")
            out.append(raw.strip())
            continue
        ref = ids.parse_ref(raw.strip())
        if ref is None:
            raise RecordError(f"{label}: '{raw}' is not a spec ID")
        key = rtm.qualify(str(ref), ctx.scope)
        if key not in known:
            raise RecordError(f"{label}: {key} is not defined or reserved")
        out.append(ref.id if key.split(":")[0] == ctx.scope else key)
    return list(dict.fromkeys(out))


def citations(ctx: Ctx, values: list[str], quote: str = "") -> tuple[list[str], list[str]]:
    """Stamped citations and the exact cited text; a dangling or non-matching one is refused."""
    sources = cite.Sources(ctx.base)
    stamped, blocks = [], []
    expanded: list[str] = []
    for raw in values:
        if candidates.ITEM_KEY.match(raw.strip()):
            try:
                expanded.extend(candidates.item_citations(ctx.base, raw))
            except ValueError as exc:
                raise RecordError(str(exc)) from None
        else:
            expanded.append(raw)
    for raw in expanded:
        c = cite.parse_one(raw)
        found = [p for p in cite.problems(sources, c.text()) if p.severity == "error"]
        if found:
            raise RecordError(found[0].message)
        stamped.append(cite.stamp(sources, c))
        blocks.append(cite.quote(sources, c))
    if quote.strip():
        wanted = cite.normalize(quote)
        if not any(wanted in cite.normalize(block) for block in blocks):
            raise RecordError("the quotation is not inside the cited lines")
    return stamped, blocks


def decided_by(ctx: Ctx, role: str, name: str, account_id: str = "") -> dict[str, str]:
    """The manifest's own spelling of an approver; blank, unknown or unlisted people are refused."""
    approvers = workspace.approver_list(ctx.root, ctx.scope)
    if not role.strip() and not name.strip():
        return {"role": "owner", "name": "self", "account_id": ""}
    if not role.strip() or not name.strip():
        raise RecordError("a decision needs the decider's role and name")
    if not approvers:
        return {"role": role.strip(), "name": name.strip(), "account_id": account_id.strip()}
    for person in approvers:
        same_role = str(person.get("role", "")).casefold() == role.strip().casefold()
        same_name = str(person.get("name", "")).casefold() == name.strip().casefold()
        same_id = not account_id or person.get("account_id") == account_id.strip()
        if same_role and same_name and same_id:
            return {
                "role": str(person["role"]),
                "name": str(person["name"]),
                "account_id": str(person.get("account_id", "")),
            }
    raise RecordError(f"{name} ({role}) is not in the manifest approvers")


def evidence(ctx: Ctx, kind: str, ref: str) -> tuple[str, str]:
    if not kind and not ref.strip():
        kind = schema.SESSION_EVIDENCE
    if kind not in schema.EVIDENCE_KINDS:
        raise RecordError(f"evidence kind must be one of {', '.join(schema.EVIDENCE_KINDS)}")
    if kind == schema.SESSION_EVIDENCE:
        return kind, ref.strip() or ctx.today
    if kind not in workspace.evidence_kinds(ctx.root, ctx.scope):
        raise RecordError(f"this project does not accept {kind} evidence (manifest evidence)")
    ref = ref.strip()
    if not ref or ref.lower() in ("tbd", "unknown", "none", "n/a"):
        raise RecordError("evidence_ref is required: a URL, ticket, minutes ID or file hash")
    if kind in ("url", "chat") and not ref.startswith("https://"):
        raise RecordError(f"{kind} evidence needs an https permalink")
    return kind, ref


def _item(raw: str) -> tuple[str, list[str]]:
    """`Title|alias1,alias2` into a title and its aliases."""
    title, _, rest = raw.partition("|")
    aliases = [a.strip() for a in rest.split(",") if a.strip()]
    return _line(title, "item title", 100), aliases


def alias_owners(ctx: Ctx) -> dict[str, str]:
    owners: dict[str, str] = {}
    entities, _ = rtm.scan(ctx.root)
    for key, entity in entities.items():
        value = entity.fm.get("aliases") if isinstance(entity.fm, dict) else None
        for alias in value if isinstance(value, list) else []:
            owners[str(alias).casefold()] = key
    registry = rtm.read_table(ctx.registry, list(schema.REGISTRY_COLUMNS)).table
    for row in registry.rows:
        if registry.value(row[0], "State") in ("withdrawn", "superseded"):
            continue  # a withdrawn reservation frees its aliases; the number stays a tombstone
        for alias in registry.value(row[0], "Aliases").split("|"):
            if alias.strip():
                owners.setdefault(alias.strip().casefold(), row[0])
    return owners


def _check_aliases(ctx: Ctx, aliases: list[str], taken: dict[str, str]) -> None:
    for alias in aliases:
        owner = taken.get(alias.casefold())
        if owner:
            raise RecordError(f"alias '{alias}' already names {owner}")
        taken[alias.casefold()] = "this request"


# ---- questions --------------------------------------------------------------------------------


def question_new(
    ctx: Ctx,
    title: str,
    affects: list[str],
    owner: str,
    due: str = "",
    raised_from: list[str] | None = None,
    quote: str = "",
    why: str = "",
    options: list[str] | None = None,
    default: str = "",
    blocking: bool = True,
    status: str = "proposed",
    identity: str | None = None,
    plan: Plan | None = None,
    stage: str = "spec",
    default_why: str = "",
) -> Plan:
    if stage not in ("spec", "dev"):
        raise RecordError("stage must be spec (a business question) or dev (settled in sw-forge)")
    if stage == "dev" and not why.strip():
        raise RecordError("a dev-stage question needs --why: say what only a developer can settle")
    if status == "assumed":
        raise RecordError("new assumed questions are not allowed; leave it open and ask the owner")
    if status not in ("proposed", "open"):
        raise RecordError("a new question starts as proposed or open")
    title = _line(title, "title", 120)
    owner = _line(owner, "owner", 60)
    if due and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due):
        raise RecordError("due must be YYYY-MM-DD")
    targets = affects_list(ctx, affects)
    stamped, blocks = citations(ctx, raised_from or [], quote)
    plan = plan or new_plan(ctx)
    if identity:
        if not ids.matches_type("q", identity):
            raise RecordError(f"{identity} is not a question id")
        if identity not in plan.made:
            plan.made.append(identity)
    else:
        identity = plan.next_id("Q")
    fm: dict[str, Any] = {
        "id": identity,
        "type": "q",
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "status": status,
        "blocking": blocking,
        "stage": stage,
        "affects": targets,
        "owner": owner,
        "due": due or "Unknown",
        "raised_from": stamped,
        "sources": sorted({cite.parse_one(s).source for s in stamped}),
        "supersedes": [],
        "created": ctx.today,
    }
    body = [f"## Question\n\n{title}\n"]
    if stamped:
        body.append("## Evidence\n")
        for citation, text in zip(stamped, blocks, strict=True):
            quoted = "\n".join("> " + line for line in text.splitlines())
            body.append(f"{citation}\n\n{quoted}\n")
    body.append(f"## Why it matters\n\n{why.strip() or 'Not yet assessed.'}\n")
    letters = [chr(ord("A") + i) for i in range(len(options or []))]
    listed = [f"- {x}) {text}" for x, text in zip(letters, options or [], strict=True)]
    body.append("## Options\n\n" + ("\n".join(listed) if listed else "- Not yet listed.") + "\n")
    suggested = questions.suggestion_line(default, default_why, options or [])
    if suggested:
        body.append(suggested + "\n")
    body.append("Default if unanswered: stay unresolved; not approval.\n")
    path = paths.record_dir(ctx.base, identity) / ids.record_filename(identity, title)
    plan.creates[path] = frontmatter.render(fm, "\n".join(body))
    plan.summary.append(f"create {path.relative_to(ctx.base).as_posix()} ({status})")
    return plan


def _record(ctx: Ctx, identity: str) -> tuple[Path, dict[str, Any], str]:
    path = ids.find_record(paths.record_dir(ctx.base, identity), identity)
    if path is None:
        raise RecordError(f"no record {identity} in records/")
    fm, body = frontmatter.split(path.read_text(encoding="utf-8"))
    if fm is None:
        raise RecordError(f"{path.name} has no front matter")
    return path, fm, body


def question_withdraw(ctx: Ctx, identity: str, reason: str) -> Plan:
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "q" or fm.get("status") not in schema.OPEN_Q:
        raise RecordError(f"{identity} is not an open question")
    reason = _line(reason, "reason", 300)
    fm["status"] = "withdrawn"
    fm["withdrawn_on"] = ctx.today
    plan = new_plan(ctx)
    plan.rewrites[path] = frontmatter.render(
        fm, body.rstrip("\n") + f"\n\n## Withdrawn\n\n{reason}\n"
    )
    plan.summary.append(f"withdraw {identity}; the record and its ID stay")
    _write_back(ctx, plan, fm, identity, f"withdrawn: {reason}")
    return plan


def question_stage(ctx: Ctx, identity: str, stage: str, reason: str) -> Plan:
    """Move an open question between the business stage (before review) and the dev stage."""
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "q" or fm.get("status") not in schema.OPEN_Q:
        raise RecordError(f"{identity} is not an open question")
    if stage not in ("spec", "dev"):
        raise RecordError("stage must be spec (a business question) or dev (settled in sw-forge)")
    reason = _line(reason, "reason", 300)
    fm["stage"] = stage
    plan = new_plan(ctx)
    plan.rewrites[path] = frontmatter.render(
        fm, body.rstrip("\n") + f"\n\n## Stage\n\nMoved to {stage}: {reason}\n"
    )
    plan.summary.append(f"move {identity} to the {stage} stage")
    return plan


# ---- writing an outcome back into the feature and plan that named the question ------------

_RESOLVED_LINE = re.compile(r"^\s*-\s*Q-\d{3} (?:answered by \S+|withdrawn):\s")
_NONE_LINE = re.compile(r"(?i)^\s*none\b")


def _local(ctx: Ctx, affects: Any) -> list[str]:
    """Features of this project that a question names; other projects write their own."""
    feats: list[str] = []
    for raw in affects or []:
        ref = ids.parse_ref(str(raw))
        if ref is None or ref.scope not in (None, ctx.scope):
            continue
        if ids.matches_type("feature", ref.id):
            feats.append(ref.id)
    return list(dict.fromkeys(feats))


def close_listing(
    text: str, heading: str, qid: str, outcome: str, cites: str = "", always: bool = False
) -> str | None:
    """Take a closed question out of a `## <heading>` section; None when nothing changes.

    The question's line is dropped. When no open question is left the section reads
    `None — resolved:` and keeps one `- Q-001 answered by DEC-004: <answer>` or
    `- Q-001 withdrawn: <reason>` line per closed question, which is a reasoned None for the
    lint. `always` records the outcome even when the section never listed the question, as long
    as no other open question is listed there (a plan that the question named but did not
    quote).
    """
    match = re.search(rf"(?m)^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", text, re.S)
    if match is None:
        return None
    names = re.compile(rf"\b{re.escape(qid)}\b")
    lines = [line.rstrip() for line in match.group(1).splitlines() if line.strip()]
    done = [line for line in lines if _RESOLVED_LINE.match(line)]
    if any(names.search(line) for line in done):
        return None
    listed = [line for line in lines if line not in done]
    named = any(names.search(line) for line in listed)
    live = [line for line in listed if not names.search(line) and not _NONE_LINE.match(line)]
    if not named and (live or not always):
        return None
    if live:
        body = "\n".join(live)
    else:
        one = " ".join(outcome.split())[:160]
        entry = f"- {qid} {one}" + (f" ({cites})" if cites else "")
        body = "None — resolved:\n" + "\n".join([*done, entry])
    tail = "\n\n" if match.end(1) < len(text) else "\n"
    return text[: match.start(1)] + "\n" + body + tail + text[match.end(1) :]


def _write_back(ctx: Ctx, plan: Plan, fm: dict[str, Any], qid: str, outcome: str) -> list[str]:
    """Reflect a closed question in what it named: the draft feature and its plans.

    A feature that is no longer a draft keeps its approved text; its change goes through an
    amendment and a change request. A dev-stage question is never written into the feature.
    """
    feats = _local(ctx, fm.get("affects"))
    cites = " ".join(str(c) for c in fm.get("raised_from") or [])
    dev = str(fm.get("stage", "spec")).lower() == "dev"
    touched: list[str] = []

    def rewrite(path: Path, heading: str, always: bool, restamp: bool = False) -> None:
        if not path.is_file():
            return
        text = plan.rewrites.get(path) or path.read_text(encoding="utf-8")
        new = close_listing(text, heading, qid, outcome, cites, always)
        if new is None:
            return
        plan.rewrites[path] = hashing.stamp(new) if restamp else new
        touched.append(path.relative_to(ctx.base).as_posix())

    for feat in feats:
        feature_doc = paths.feature_doc(ctx.base, feat)
        if not dev and feature_doc.is_file():
            status = (frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}).get(
                "status"
            )
            if status == "draft":
                rewrite(feature_doc, "Open questions", always=False, restamp=True)
        for plan_path in paths.plans_of(ctx.base, feat):
            rewrite(plan_path, "Open Dev questions", always=dev)
    if touched:
        plan.summary.append(f"record {qid} in {', '.join(touched)}")
    return touched


def decision_fields(
    ctx: Ctx,
    role: str,
    name: str,
    account_id: str,
    kind: str,
    ref: str,
) -> dict[str, Any]:
    who = decided_by(ctx, role, name, account_id)
    # The person who recorded it and the agent that typed it (kitlib/identity.py), beside the
    # role and name the governance rules check.
    signed = people.stamp(None, ctx.base)
    who = {**who, "user": signed["user"], "via": signed["via"], "at": signed["at"]}
    if signed.get("unconfirmed"):
        who["unconfirmed"] = True
    if who.get("role") == "owner" and who.get("name") == "self":
        who["person"] = signed["name"]
    kind, ref = evidence(ctx, kind, ref)
    fields: dict[str, Any] = {
        "decided_by": who,
        "evidence_kind": kind,
        "evidence_ref": ref,
    }
    if kind == "url":
        fields["evidence_url"] = ref
    return fields


def decision_new(
    ctx: Ctx,
    title: str,
    affects: list[str],
    who: dict[str, Any],
    decision: str = "",
    context: str = "",
    supersedes: list[str] | None = None,
    answers: list[str] | None = None,
    plan: Plan | None = None,
    subtype: str = "decision",
    extra: dict[str, Any] | None = None,
) -> tuple[Plan, str]:
    title = _line(title, "title", 120)
    targets = affects_list(ctx, affects)
    plan = plan or new_plan(ctx)
    identity = plan.next_id("DEC")
    older = []
    for old in supersedes or []:
        path, old_fm, old_body = _record(ctx, old)
        if old_fm.get("type") != "dec" or old_fm.get("status") != "accepted":
            raise RecordError(f"{old} is not an accepted decision")
        old_fm["status"] = "superseded"
        plan.rewrites[path] = frontmatter.render(old_fm, old_body)
        older.append(old)
    fm: dict[str, Any] = {
        "id": identity,
        "type": "dec",
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "subtype": subtype,
        "status": "accepted",
        **who,
        "date": ctx.today,
        "affects": targets,
        "supersedes": older,
        "created": ctx.today,
    }
    if answers:
        fm["answers"] = list(answers)
    fm.update(extra or {})
    body = (
        f"## Context\n\n{context.strip() or 'See the linked records.'}\n\n"
        f"## Decision\n\n{decision.strip() or title}\n"
    )
    path = paths.record_dir(ctx.base, identity) / ids.record_filename(identity, title)
    plan.creates[path] = frontmatter.render(fm, body)
    plan.summary.append(f"create {path.relative_to(ctx.base).as_posix()}")
    return plan, identity


def _dispositions(
    ctx: Ctx, feats: list[str], amend: list[str], no_change: list[str]
) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Each affected feature needs `--amend` or `--no-change`; nothing is guessed."""
    amendments: list[tuple[str, str, str]] = []
    named: set[str] = set()
    for raw in amend:
        parts = [p.strip() for p in raw.split("||")]
        if len(parts) != 3:
            raise RecordError("--amend is 'FEAT-001||current wording||proposed wording'")
        ref = ids.parse_ref(parts[0])
        feat = ref.id if ref else parts[0]
        amendments.append((feat, parts[1], parts[2]))
        named.add(feat)
    unchanged: list[str] = []
    for raw in no_change:
        ref = ids.parse_ref(raw.strip())
        feat = ref.id if ref else raw.strip()
        if feat not in feats:
            raise RecordError(f"--no-change {raw}: the question does not name that feature")
        if feat in named:
            raise RecordError(f"{feat} has both --amend and --no-change; choose one")
        unchanged.append(feat)
        named.add(feat)
    missing = [feat for feat in feats if feat not in named]
    if missing:
        raise RecordError(
            "say what the answer changes in each affected feature, never guess: "
            f"{', '.join(missing)} needs --amend 'FEAT-001||current wording||proposed wording' "
            "or --no-change FEAT-001"
        )
    return amendments, unchanged


def _needs_change_request(ctx: Ctx, feat: str) -> bool:
    """An answer's wording change reaches a feature whose building began: it goes to a CR."""
    from kitlib import increment

    ref = ids.parse_ref(feat.strip())
    feat_id = ref.id if ref else feat
    return bool(increment.status(ctx.base, feat_id)) and bool(increment.touched(ctx.base, feat_id))


def _answer_change(
    ctx: Ctx,
    feat: str,
    quote: str,
    proposed: str,
    who: dict[str, Any],
    decision: str,
    plan: Plan,
    question: dict[str, Any],
) -> str:
    if not quote.strip() or not proposed.strip():
        raise RecordError("a change needs the current wording and the proposed wording")
    if cite.normalize(quote) == cite.normalize(proposed):
        raise RecordError("the proposed wording equals the current wording")
    _, text = _feature(ctx, feat)
    if cite.normalize(quote) not in cite.normalize(frontmatter.parse(text).body):
        raise RecordError(f"the quoted wording is not in the saved feature of {feat}")
    title = f"{question.get('title', 'Answer')}: {' '.join(proposed.split()[:8])}"[:100]
    change_of(
        ctx,
        feat,
        title,
        f"Decision {decision} changes this wording; {feat} is already being built or built.",
        who,
        plan=plan,
        wording=(quote, proposed),
        decision=decision,
    )
    return plan.made[-1]


def question_answer(
    ctx: Ctx,
    identity: str,
    answer: str,
    who: dict[str, Any],
    amend: list[str] | None = None,
    no_change: list[str] | None = None,
) -> Plan:
    """Record the decision and write it back into the features and plans it names."""
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "q" or fm.get("status") not in schema.ANSWERABLE_Q:
        raise RecordError(f"{identity} is not an open or assumed question")
    answer = answer.strip()
    if not answer:
        raise RecordError("an answer needs text")
    if purpose.VAGUE.match(answer):
        raise RecordError(
            f"'{answer}' does not answer {identity}: record what was decided, or leave the "
            "question open (a blocking one keeps holding the split)"
        )
    feats = _local(ctx, fm.get("affects"))
    amendments, unchanged = _dispositions(ctx, feats, amend or [], no_change or [])
    plan, decision = decision_new(
        ctx,
        f"Answer to {identity}: {fm.get('title', identity)}",
        [str(a) for a in fm.get("affects") or []],
        who,
        decision=answer,
        context=f"Answers {identity}.",
        answers=[identity],
    )
    fm.update({"status": "answered", "decision": decision, "answered_on": ctx.today})
    plan.rewrites[path] = frontmatter.render(fm, body.rstrip("\n") + f"\n\n## Answer\n\n{answer}\n")
    plan.summary.append(f"answer {identity} with {decision}")
    reflected: dict[str, str] = {feat: "none" for feat in unchanged}
    for feat, quote, proposed in amendments:
        if _needs_change_request(ctx, feat):
            # Building began: the wording does not edit the feature; a nested CR carries it.
            reflected[feat] = _answer_change(ctx, feat, quote, proposed, who, decision, plan, fm)
            continue
        _, amd = amendment_new(ctx, feat, quote, proposed, decision=decision, plan=plan)
        reflected[feat] = amd
    _write_back(ctx, plan, fm, identity, f"answered by {decision}: {answer}")
    if reflected:
        record = next(p for p in plan.creates if p.name.startswith(decision))
        dec_fm, dec_body = frontmatter.split(plan.creates[record])
        dec_fm["reflected"] = reflected
        plan.creates[record] = frontmatter.render(dec_fm, dec_body)
    return plan


# ---- pending amendments -----------------------------------------------------------------------


def _quoted(block: str) -> str:
    return "\n".join("> " + line for line in block.strip().splitlines())


def _feature(ctx: Ctx, feat: str) -> tuple[str, str]:
    ref = ids.parse_ref(feat.strip())
    if ref is None or not ids.matches_type("feature", ref.id):
        raise RecordError(f"'{feat}' is not a feature ID")
    path = paths.feature_doc(ctx.base, ref.id)
    if not path.is_file():
        raise RecordError(f"{ref.id} has no saved feature text to amend")
    return ref.id, path.read_text(encoding="utf-8")


def amendment_new(
    ctx: Ctx,
    feat: str,
    quote: str,
    proposed: str,
    decision: str = "",
    source: str = "",
    plan: Plan | None = None,
) -> tuple[Plan, str]:
    """Track a wording change that an answer implies, so it reaches the acceptance criteria."""
    feat_id, text = _feature(ctx, feat)
    from kitlib import increment

    if increment.built(ctx.base, feat_id):
        # A built feature does not change in place: the answer's change goes to a nested CR.
        raise RecordError(
            f"{feat_id} is built, so its wording does not change: answer with --amend and the "
            f"question opens a change request for it, or --no-change {feat_id} and open one "
            f"yourself (record.py change --of {feat_id} --title '<the change>')"
        )
    if not quote.strip() or not proposed.strip():
        raise RecordError("an amendment needs the current wording and the proposed wording")
    if cite.normalize(quote) not in cite.normalize(frontmatter.parse(text).body):
        raise RecordError(f"the quoted wording is not in the saved feature of {feat_id}")
    if cite.normalize(quote) == cite.normalize(proposed):
        raise RecordError("the proposed wording equals the current wording")
    stamped, _ = citations(ctx, [source]) if source else ([], [])
    published = rtm.read_table(ctx.registry, list(schema.REGISTRY_COLUMNS)).table
    key = f"{ctx.scope}:{feat_id}"
    live = published.value(key, "State") == "published" or bool(published.value(key, "Tracker key"))
    plan = plan or new_plan(ctx)
    identity = plan.next_id("AMD")
    title = f"Amend {feat_id}: {' '.join(quote.split()[:8])}"
    fm: dict[str, Any] = {
        "id": identity,
        "type": "amendment",
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "status": "proposed",
        "affects": [feat_id],
        "decision": decision,
        "sources": sorted({cite.parse_one(s).source for s in stamped}),
        "supersedes": [],
        "requires_cr": live,
        "created": ctx.today,
    }
    body = (
        f"## Current wording\n\n{_quoted(quote)}\n\n## Proposed wording\n\n{_quoted(proposed)}\n\n"
        f"## Why\n\n{('Decision ' + decision + '.') if decision else 'See the linked record.'}"
        + (f" Evidence: {', '.join(stamped)}." if stamped else "")
        + "\n"
    )
    if live:
        body += "\nThis feature is already published: raise a change request before revising it.\n"
    path = paths.record_dir(ctx.base, identity) / ids.record_filename(identity, title)
    plan.creates[path] = frontmatter.render(fm, body)
    plan.summary.append(f"create {path.relative_to(ctx.base).as_posix()} for {feat_id}")
    return plan, identity


def _wording(body: str, heading: str) -> str:
    match = re.search(rf"## {heading}\n\n((?:>.*\n?)+)", body)
    return "\n".join(line[2:] for line in match.group(1).splitlines()) if match else ""


def amendment_close(ctx: Ctx, identity: str, outcome: str, reason: str = "") -> Plan:
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "amendment" or fm.get("status") != "proposed":
        raise RecordError(f"{identity} is not a proposed amendment")
    plan = new_plan(ctx)
    if outcome == "applied":
        feat_id, text = _feature(ctx, str(fm["affects"][0]))
        feature_body = cite.normalize(frontmatter.parse(text).body)
        if cite.normalize(_wording(body, "Current wording")) in feature_body:
            raise RecordError("the draft still carries the current wording; edit it first")
        if cite.normalize(_wording(body, "Proposed wording")) not in feature_body:
            raise RecordError("the draft does not carry the proposed wording yet")
        fm["applied_hash"] = hashing.draft_hash(text)
        note = f"Applied to {feat_id}; a changed draft needs fresh approval."
    else:
        note = _line(reason, "reason", 300)
    fm.update({"status": outcome, "closed_on": ctx.today})
    plan.rewrites[path] = frontmatter.render(fm, body.rstrip("\n") + f"\n\n## Outcome\n\n{note}\n")
    plan.summary.append(f"{outcome} {identity}")
    return plan


# ---- reservations and splits ------------------------------------------------------------------


def reserve_features(ctx: Ctx, items: list[str], plan: Plan | None = None) -> Plan:
    if not items:
        raise RecordError("reserve at least one feature: --item 'Title|alias1,alias2'")
    plan = plan or new_plan(ctx)
    taken = alias_owners(ctx)
    for raw in items:
        title, aliases = _item(raw)
        _check_aliases(ctx, aliases, taken)
        identity = plan.next_id("FEAT")
        cells = {"Kind": "feature", "Title": title, "State": "reserved"}
        if aliases:
            cells["Aliases"] = "|".join(aliases)
        plan.registry.append((f"{ctx.scope}:{identity}", cells))
        plan.summary.append(f"reserve {ctx.scope}:{identity} '{title}'")
    return plan


def reserve_foundation(ctx: Ctx, plan: Plan | None = None) -> Plan:
    """Reserve the foundation feature as FEAT-000; refused when that number is already used."""
    plan = plan or new_plan(ctx)
    identity = ids.FOUNDATION_FEAT
    if identity in plan.taken:
        raise RecordError(f"{identity} is already used in {ctx.scope}; foundation is feature zero")
    _check_aliases(ctx, ["foundation"], alias_owners(ctx))
    plan.taken.append(identity)
    plan.made.append(identity)
    cells = {
        "Kind": "feature",
        "Title": ids.FOUNDATION_TITLE,
        "State": "reserved",
        "Aliases": "foundation",
    }
    plan.registry.append((f"{ctx.scope}:{identity}", cells))
    plan.summary.append(f"reserve {ctx.scope}:{identity} '{ids.FOUNDATION_TITLE}'")
    return plan


def accept_split(
    ctx: Ctx,
    items: list[str],
    existing: list[str],
    group: str,
    who: dict[str, Any],
    bo: list[str] | None = None,
    foundation: bool = False,
    ideas: list[str] | None = None,
    goal: str = "",
) -> Plan:
    """Reserve the features of one group and record the owner's accept of the split.

    Every feature gets its folder, `work/<group>/FEAT-NNN/`, at once: the folder is what says
    which group a feature belongs to. A new group joins the work order in project.yaml.
    """
    if not who.get("evidence_kind"):
        raise RecordError("an accepted split needs evidence; use the session or a link")
    if foundation and (items or existing or group or ideas):
        raise RecordError(
            "the foundation is its own split (FEAT-000 in group foundation): run accept-split "
            "--foundation alone, then split the product features separately"
        )
    if not (items or existing or foundation):
        raise RecordError("name the features: --item 'Title|aliases' or --existing FEAT-NNN")
    if foundation:
        group = paths.FOUNDATION_GROUP
    if not str(group or "").strip():
        raise RecordError("name the group these features are worked under: --group '<name>'")
    homes: dict[str, list[str]] = {}
    for raw in ideas or []:
        # A program shapes one idea into features of several projects: the brief lives in one
        # project and the others name it with its prefix, `API:IDEA-login`.
        home, sep, idea = raw.strip().rpartition(":")
        home = home if sep else ctx.scope
        if home not in workspace.list_scopes(ctx.root):
            raise RecordError(f"{raw}: no project {home} in this workspace")
        homes.setdefault(home, []).append(idea)
        base = workspace.scope_dir(ctx.root, home)
        # The owner agreed to this exact Purpose card (discover.py agree), and it still passes.
        depth = workspace.governance(ctx.root, home)["depth"]
        try:
            agreed = purpose.status(base, idea)
            errors, _ = purpose.check(base, idea, depth)
        except ValueError as exc:
            raise RecordError(str(exc)) from None
        if errors:
            raise RecordError(f"{idea}: " + "; ".join(errors[:3]))
        if agreed != "fresh":
            raise RecordError(
                f"{idea}: the owner's agreement to the Purpose card is {agreed}; show it "
                f"(discover.py show {idea}) and record it (discover.py agree --hash)"
            )
    waiting = [
        line
        for home, names in homes.items()
        for line in open_idea_questions(_ctx_for(ctx, home), names)
    ]
    if waiting:
        raise RecordError(
            "the split waits for blocking discovery questions: "
            + "; ".join(waiting[:5])
            + " — answer them (record.py q answer) or mark one non-blocking with the owner"
        )
    plan = new_plan(ctx)
    try:
        slug, manifest_text = groups.with_group(ctx.base, group, goal)
    except groups.GroupError as exc:
        raise RecordError(str(exc)) from None
    if manifest_text is not None:
        plan.rewrites[ctx.base / workspace.FLAT_MANIFEST] = manifest_text
        plan.summary.append(f"add group {slug} to the work order in project.yaml")
    before = len(plan.registry)
    if foundation:
        reserve_foundation(ctx, plan)
    if items:
        reserve_features(ctx, items, plan)
    features = [key for key, _ in plan.registry[before:]]
    known = _known(ctx)
    for raw in existing:
        key = rtm.qualify(raw, ctx.scope)
        if key not in known or ":FEAT-" not in key:
            raise RecordError(f"{raw} is not a defined or reserved feature")
        features.append(key)
    for key in features:
        feat = key.split(":")[-1]
        home = paths.group_of(ctx.base, feat)
        if home is None:
            keep = paths.group_dir(ctx.base, slug) / feat / ".gitkeep"
            plan.creates[keep] = ""
            plan.summary.append(f"create {keep.parent.relative_to(ctx.base).as_posix()}/")
        elif home != slug:
            raise RecordError(
                f"{feat} already lies in group {home}; move it with record.py regroup {feat} "
                f"--group {slug} first"
            )
    plan = _split_decision(ctx, plan, who, slug, features)
    return plan


def _split_decision(ctx: Ctx, plan: Plan, who: dict[str, Any], group: str, features):
    """The accepted-split decision; its targets are only now reserved, so it skips the lookup."""
    identity = plan.next_id("DEC")
    title = f"Accepted split of group {group}: " + ", ".join(k.split(":")[1] for k in features)
    fm = {
        "id": identity,
        "type": "dec",
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "subtype": "accepted-split",
        "status": "accepted",
        **who,
        "date": ctx.today,
        "affects": list(features),
        "supersedes": [],
        "group": group,
        "features": features,
        "created": ctx.today,
    }
    body = (
        f"## Context\n\nFeatures worked under group `{group}`.\n\n"
        "## Decision\n\nThe named decider accepted this split.\n"
    )
    path = paths.record_dir(ctx.base, identity) / ids.record_filename(identity, title)
    plan.creates[path] = frontmatter.render(fm, body)
    plan.summary.append(f"create {path.relative_to(ctx.base).as_posix()}")
    return plan


def regroup(ctx: Ctx, feat: str, group: str) -> dict[str, str]:
    """Move one feature's folder to another group. IDs, hashes and links inside it stay."""
    feat = feat.split(":")[-1]
    home = paths.group_of(ctx.base, feat)
    if home is None:
        raise RecordError(f"{feat} has no folder to move")
    slug = groups.ensure(ctx.base, group)
    if slug == home:
        return {"feature": feat, "group": slug, "moved": "no"}
    target = paths.group_dir(ctx.base, slug) / feat
    target.parent.mkdir(parents=True, exist_ok=True)
    source = paths.group_dir(ctx.base, home) / feat
    logged = writelog.logged_files(ctx.log)
    with writelog.operation(ctx.log, ctx.skill, "regroup", feat) as op:
        held = [p.relative_to(source) for p in source.rglob("*") if p.is_file()]
        source.rename(target)
        for part in held:
            name = (source / part).relative_to(ctx.base).as_posix()
            if name in logged:
                op.moved_away(name)
                op.wrote(target / part)
    return {"feature": feat, "group": slug, "from": home, "moved": "yes"}


def register_group(ctx: Ctx, group: str) -> tuple[list[str], list[str]]:
    """`(new item args, existing feature IDs)` for every legacy item of a register group."""
    from kitlib import baseline, index

    rows = index.read_register(ctx.base / baseline.REGISTER)
    if rows is None:
        raise RecordError("no legacy register; run baseline.py import-register first")
    wanted = [r for r in rows if (r.get("group") or "ungrouped") == group]
    if not wanted:
        raise RecordError(f"the register has no group '{group}'")
    owners = alias_owners(ctx)
    items, existing = [], []
    for row in wanted:
        owner = owners.get(row["legacy_id"].casefold(), "")
        if ":FEAT-" in owner:
            existing.append(owner.split(":")[1])
        else:
            items.append(baseline.item_arg(row))
    return items, existing


def register(ctx: Ctx, key: str, cells: dict[str, str]) -> Plan:
    ref = ids.parse_ref(key)
    if ref is None:
        raise RecordError(f"'{key}' is not a spec ID")
    qualified = rtm.qualify(str(ref), ctx.scope)
    if qualified.split(":")[0] != ctx.scope:
        raise RecordError("register writes only rows of the selected project")
    plan = new_plan(ctx)
    plan.registry.append((qualified, cells))
    plan.summary.append(f"set {', '.join(sorted(cells))} on {qualified}")
    return plan


# ---- execution --------------------------------------------------------------------------------


def execute(ctx: Ctx, plan: Plan, action: str, target: str) -> list[str]:
    """Write the plan under one logged operation; undo everything if any step fails."""
    created: list[Path] = []
    saved: dict[Path, bytes | None] = {}
    registry_before = ctx.registry.read_bytes() if ctx.registry.is_file() else None
    warnings: list[str] = []
    with writelog.operation(ctx.log, ctx.skill, action, target) as op:
        try:
            for path, text in plan.creates.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x", encoding="utf-8", newline="") as handle:
                    handle.write(text)
                created.append(path)
                op.wrote(path)
            for path, text in plan.rewrites.items():
                saved[path] = path.read_bytes()
                fsio.atomic_write(path, text)
                op.wrote(path)
            for key, cells in plan.registry:
                rtm.registry_upsert(ctx.registry, key, cells, ctx.skill)
            if plan.registry:
                op.wrote(ctx.registry)
        except BaseException:
            for path in created:
                path.unlink(missing_ok=True)
            for path, data in saved.items():
                if data is not None:
                    path.write_bytes(data)
            if registry_before is not None:
                ctx.registry.write_bytes(registry_before)
            raise
    try:
        from kitlib import graph

        rtm.rebuild(ctx.root, ctx.scope)
        graph.build(ctx.root, ctx.scope)
    except (ValueError, OSError) as exc:
        warnings.append(f"derived files not rebuilt: {exc}")
    return warnings


def change_of(
    ctx: Ctx,
    of: str | list[str],
    title: str,
    why: str,
    who: dict[str, Any],
    plan: Plan | None = None,
    wording: tuple[str, str] | None = None,
    decision: str = "",
    words: tuple[str, str] | None = None,
) -> tuple[Plan, str]:
    """One entry for a change to one feature or to several; their state picks the path.

    `in-place`: accepted and untouched; a CR records the change and the feature, tasks and plans
    are then edited top down. `nested`: building began; a nested CR inside the feature
    (`work/<group>/FEAT-NNN/changes/CR-NNN/`, kitlib/changes.py) carries the change with its own
    delta criteria, tasks and plan under the same feature ID; no new feature is reserved.
    Several features, or a change of words (`words`: was, now), always share one nested CR, kept
    under the first feature whose building began. With `words` and no feature, every live feature
    that says them is in it. A draft or a feature in review is edited directly.

    `wording` (current, proposed) and `decision` let an answer to a question carry the
    change it implies into the request.
    """
    from kitlib import increment, landing

    named = [of] if isinstance(of, str) else list(of)
    if words:
        words = (words[0].strip(), words[1].strip())
        if not all(words) or words[0] == words[1]:
            raise RecordError("a change of words needs --was (the words now) and --now (new ones)")
        named = named or landing.mentions(ctx.base, words[0])
        if not named:
            raise RecordError(f"no live feature says {words[0]!r}")
    if not named:
        raise RecordError("name the feature(s): --of FEAT-NNN")
    feats = list(dict.fromkeys(name.split(":")[-1] for name in named))
    for name in feats:
        if not ids.matches_type("feature", name):
            raise RecordError(f"{name} is not a feature")
    feat = feats[0]
    try:
        kinds = {name: increment.route(ctx.base, name) for name in feats}
    except ValueError as exc:
        raise RecordError(str(exc)) from exc
    if (len(feats) > 1 or words) and set(kinds.values()) != {"edit"}:
        return nested_change(ctx, feats, title, why, who, plan, wording, decision, words), "nested"
    path_kind = kinds[feat]
    if path_kind == "nested":
        return nested_change(ctx, feat, title, why, who, plan, wording, decision), "nested"
    if path_kind == "edit":
        raise RecordError(
            f"{feat} is {increment.status(ctx.base, feat)}, not accepted yet: edit its feature "
            "directly; no change request is needed"
        )
    title = _line(title, "title", 100)
    why = " ".join(str(why or "").split()) or "Not given."
    feature_doc = paths.feature_doc(ctx.base, feat).read_text(encoding="utf-8")
    plan = plan or new_plan(ctx)
    cr = plan.next_id("CR")
    key = f"{ctx.scope}:{feat}"
    published = lifecycle.publication(ctx.base, key)["published"]
    fm: dict[str, Any] = {
        "id": cr,
        "type": "cr",
        "subtype": "in-place",
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "status": "approved",
        **who,
        "affects": [key],
        "base": key,
        "base_hash": hashing.draft_hash(feature_doc),
        "created": ctx.today,
    }
    if decision:
        fm["decision"] = decision
    if published:
        fm["publish"] = "pending"
    path = paths.record_dir(ctx.base, cr) / ids.record_filename(cr, title)
    plan.creates[path] = frontmatter.render(fm, increment.in_place_body(title, why, key))
    plan.summary.append(
        f"create {path.relative_to(ctx.base).as_posix()} (in-place change of {feat})"
    )
    plan.summary.append(
        f"then edit {feat} top down: feature (back it up first), tasks, plans; accept it again"
        + ("; the tracker is updated only when you publish again (sw-ship)" if published else "")
    )
    return plan, "in-place"


def nested_change(
    ctx: Ctx,
    of: str | list[str],
    title: str,
    why: str,
    who: dict[str, Any],
    plan: Plan | None = None,
    wording: tuple[str, str] | None = None,
    decision: str = "",
    words: tuple[str, str] | None = None,
) -> Plan:
    """A nested CR: `changes/CR-NNN/CR-NNN.md` under its home, the first feature being built.

    Every feature it changes keeps its ID, tasks and plans (kitlib/changes.py). The CR starts as a
    proposal: its Delta rows and criteria are for the author to complete (a change of words is
    complete from the start), and the owner then accepts it (`record.py accept-change`); its tasks
    and plan follow. It writes nothing outside its own folder.
    """
    from kitlib import changes, increment, landing

    feats = [of] if isinstance(of, str) else list(of)
    building = [name for name in feats if increment.touched(ctx.base, name)]
    feat = (building or feats)[0]
    feats = [feat, *[name for name in feats if name != feat]]
    if not building and len(feats) == 1 and not words:
        raise RecordError(
            f"{feat} is {increment.status(ctx.base, feat) or 'not written yet'} and no task has "
            f"started: change it in place (record.py change --of {feat})"
        )
    title = _line(title, "title", 100)
    why = " ".join(str(why or "").split()) or "Not given."
    if paths.group_of(ctx.base, feat) is None:
        raise RecordError(f"{feat} has no folder under work/")
    plan = plan or new_plan(ctx)
    cr = plan.next_id("CR")
    key = f"{ctx.scope}:{feat}"
    hashes = {
        name: hashing.draft_hash(paths.feature_doc(ctx.base, name).read_text(encoding="utf-8"))
        for name in feats
    }
    fm: dict[str, Any] = {
        "id": cr,
        "type": "cr",
        "subtype": changes.SUBTYPE,
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "status": "proposed",
        **who,
        "affects": [f"{ctx.scope}:{name}" for name in feats],
        "base": key,
        "base_hash": hashes[feat],
        **({"base_hashes": {n: h for n, h in hashes.items() if n != feat}} if feats[1:] else {}),
        "created": ctx.today,
    }
    if decision:
        fm["decision"] = decision
    path = paths.cr_file(ctx.base, feat, cr)
    body = changes.record_body(ctx.base, feats, cr, title, why, wording, words)
    plan.creates[path] = frontmatter.render(fm, body)
    plan.summary.append(
        f"create {path.relative_to(ctx.base).as_posix()} (one change of {', '.join(feats)})"
    )
    accept = f"accept it (record.py accept-change --of {feat} --cr {cr} --by …)"
    if words:
        plan.summary.append(f"read its table, then {accept}")
        others = [f for f in landing.mentions(ctx.base, words[0]) if f not in feats]
        if others:
            plan.summary.append(f"{', '.join(others)} also says {words[0]!r} and is not in it")
    else:
        plan.summary.append(
            f"then complete {cr}: its Delta rows and criteria, check it (chain.py check {feat} "
            f"--cr {cr}: it also says which size of change this is) and {accept}"
        )
    from kitlib import design, designflow, stack

    tooling = (stack.load(stack.path_for(ctx.root, ctx.scope)) or {}).get("tooling") or {}
    step = designflow.change_step(ctx.base, feat, cr, design.skill_of(tooling))
    if step:
        plan.summary.append(step)
    return plan


def accept_change(ctx: Ctx, of: str, cr: str, by: str = "human") -> Plan:
    """Record the owner's accept of a nested CR, bound to its body hash.

    Refused while the CR still has findings (kitlib/changes.py `check`); any edit of the body
    afterwards makes the accept stale, so the tasks and plan below it go stale with it. A story
    whose building has not begun takes the new text now; when that is every story, the CR is
    applied and needs no task.
    """
    from kitlib import changes, increment

    feat = of.split(":")[-1]
    cr = changes.bare(cr)
    try:
        feat, path = changes.locate(ctx.base, cr, feat)
    except ValueError as exc:
        raise RecordError(str(exc)) from exc
    if by not in changes.CONFIRMERS:
        raise RecordError("by must be human, agent or both")
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    if fm.get("status") in changes.CLOSED:
        raise RecordError(f"{cr} is {fm.get('status')}; open a new change request")
    found = changes.check(ctx.base, feat, cr)
    if not found["pass"]:
        raise RecordError(f"{cr} is not ready to accept: " + "; ".join(found["findings"][:6]))
    text = path.read_text(encoding="utf-8")
    plan = new_plan(ctx)
    updated = frontmatter.update(
        text,
        {
            "status": "approved",
            "accepted_hash": changes.cr_hash(text),
            "accepted_by": people.stamp(by, ctx.base),
            "accepted_on": ctx.today,
        },
    )
    waiting = changes.pending(fm, feat)
    idle = [name for name in waiting if not increment.touched(ctx.base, name)]
    plan.rewrites[path] = updated
    plan.summary.append(f"accept {cr} of {feat} ({path.relative_to(ctx.base).as_posix()})")
    if idle:
        writes, landed = changes.landing_writes(ctx.base, feat, cr, idle, updated)
        plan.rewrites |= writes
        for name, result in landed.items():
            then = "; update its tasks" if result["tasks_stale"] else ""
            plan.summary.append(f"{name} was not started: it takes the new text now{then}")
        if idle == waiting:
            plan.rewrites[path] = frontmatter.update(plan.rewrites[path], {"status": "applied"})
            plan.summary.append(f"{cr} is applied: nothing it changes was built")
            return plan
    plan.summary.append(f"then write its tasks (chain.py draft {feat} --cr {cr})")
    return plan
