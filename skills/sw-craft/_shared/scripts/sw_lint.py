#!/usr/bin/env python3
"""Check local contracts without editing them.

Exit 0: pass; 10/20/30: draft/review/publish blocked;
2: usage, workspace, I/O or unexpected checker failure. No network is used.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))
from urllib.parse import urlsplit

from kitlib import (  # noqa: E402
    audience,
    blockers,
    borders,
    changes,
    cite,
    design,
    feature_lint,
    frontmatter,
    fsio,
    graph,
    hashing,
    ids,
    illustration,
    increment,
    invest,
    live,
    markdown,
    paths,
    progress,
    review,
    rtm,
    schema,
    tables,
    task_validation,
    taskdoc,
    tracker,
    workspace,
)

GATES = {"draft": 10, "review": 20, "publish": 30}
REVIEW = {f"L-{n:03}" for n in range(5, 16)} | {
    "L-017",
    "L-062",
    "L-064",
    "L-065",
    "L-066",
    "L-067",
    "L-070",
    "L-071",
    "L-072",
    "L-074",
    "L-075",
    "L-077",
    "L-078",
    "L-080",
    "L-082",
    "L-083",
    "L-085",
    "L-086",
    "L-087",
    "L-088",
    "L-089",
    "L-090",
}
WARN_ONLY = {
    "L-009",
    "L-015",
    "L-041",
    "L-044",
    "L-064",
    "L-065",
    "L-067",
    "L-070",
    "L-088",
    "L-089",
    "L-090",
}
PUBLISH = {"L-018", "L-037", "L-045"}
TITLE_MAX = 100  # L-046 only warns: any wording, any first word
SYNC = set()
RULE_IDS = {
    f"L-{n:03}"
    for n in (
        *range(1, 19),
        24,
        *range(37, 68),
        70,
        71,
        72,
        74,
        75,
        77,
        78,
        80,
        82,
        83,
        *range(85, 91),
    )
}
RULE_HELP = {
    "L-001": "Front matter needs a mapping with non-empty id, type, status (scope in a program).",
    "L-002": "The id must use the grammar for its type, e.g. FEAT-003, BO-001, NFR-REF-001.",
    "L-003": "An ID or AC may only be defined once; a card and its draft are one item.",
    "L-004": "Each referenced ID must resolve to a doc, an AC, a reserved row or a tombstone.",
    "L-005": "To publish, a feature (or its card) names a business objective in `bo:`.",
    "L-006": "A feature needs at least two active acceptance criteria.",
    "L-007": "Each AC needs Given, When and Then in that order, as steps or as table columns.",
    "L-008": "Each AC needs an observable detail: a number or a quoted literal.",
    "L-009": "Vague words (fast, robust, some) need an actor, threshold and condition.",
    "L-010": "An NFR needs a metric, a numeric threshold and a condition; no NFR, no section.",
    "L-011": "A business rule needs a worked `Example:` or a criterion that names it.",
    "L-012": "A UI/UX section lists the four UI states, or starts with `None`.",
    "L-013": "An Out of scope section lists at least one exclusion with a `reason:`.",
    "L-014": "Resolve `[NEEDS CLARIFICATION]`: over three block a draft, any blocks review.",
    "L-015": "Move implementation choices (SQL, endpoint, React) out of requirements.",
    "L-016": "The status must be valid for the document type.",
    "L-017": "AC IDs must match the feature, number 1..N, and keep withdrawn ones as tombstones.",
    "L-018": "Open questions must read `None` before publish or ready-for-dev.",
    "L-024": "Diagrams use full borders; a lone border on one side is not allowed.",
    "L-037": "A feature maps to exactly one Tracker key and a published feature has a mapping.",
    "L-038": "A snapshot needs the feature sections in order. DoR and Identity may follow.",
    "L-039": "A snapshot must not carry contract failures in its feature sections.",
    "L-040": "A card needs card:true, home, a Summary, ≤150 words / 80 lines; links to publish.",
    "L-041": "A snapshot differs from the published draft hash; record a CR first.",
    "L-042": "A published draft's body changed without a change request.",
    "L-043": "URLs must be https, scope must match, reference lists must hold spec IDs.",
    "L-044": "The Jira status must match the mapped repository status.",
    "L-045": "Record an accept, or fresh sign-offs with evidence and the hash for every role.",
    "L-046": "Keep a title at 100 characters or fewer (a warning; any wording is fine).",
    "L-047": "A `.feature` export is stale; regenerate it from the draft.",
    "L-048": "A task traces to an acceptance criterion that is unresolved or withdrawn.",
    "L-049": "The knowledge graph is missing or stale; run graph.py build.",
    "L-050": "A dependency breaks the work order: a later group, a missing feature, a cycle.",
    "L-051": "A task is covered by two plans, or a plan covers a task the feature lacks.",
    "L-052": "A file in a plan's `Files:` line is missing or unsafe.",
    "L-053": "A registry path must be relative, never absolute.",
    "L-054": "A named item needs a title and an aliases list (possibly empty).",
    "L-055": "The title is a placeholder; name the item.",
    "L-056": "A legacy ID in the text is not an alias of any artifact.",
    "L-057": "A citation must resolve to a real snapshot line with a matching hash.",
    "L-058": "A folder is unknown to the kit; list it in ignore_folders or remove it.",
    "L-059": "An open question must name the items it blocks in `affects`.",
    "L-060": "A decision records decided_by and evidence (a warning).",
    "L-061": "A named decider should be a manifest approver (a warning).",
    "L-062": "A proposed amendment must be applied before review continues.",
    "L-063": "The INVEST split table needs pass/fail marks, not free text.",
    "L-064": "A feature needs an illustration: draw it, embed it, or record a dismissal.",
    "L-065": "A diagram cites an ID that is withdrawn or missing.",
    "L-066": "Each ASSET in `assets:` must be registered and cited in Context or UI/UX.",
    "L-067": "A mockup, link or image registered for this feature is missing from `assets:`.",
    "L-070": "A picture of this feature is not embedded in its feature, or an image is missing.",
    "L-071": "A compiled feature's coverage map must account for every source line it cites.",
    "L-072": "A relative Markdown link must resolve to a file inside the project.",
    "L-074": "Template filler (angle brackets, 'is exercised', 'per-AC result') cannot ship.",
    "L-075": "A Then line must not repeat its Given line.",
    "L-077": "Front matter lists must match the body, and derived Jira fields are not stored.",
    "L-078": "None needs a reason. A compiled feature also cites the source span it searched.",
    "L-080": "Bundle features that share an actor and a screen. More than 7 criteria warns.",
    "L-082": (
        "A feature ready for development has a complete plan: Context, Feature DoD, and a "
        "section per planned task with real files."
    ),
    "L-083": "A business question that names this feature is still open; answer it before review.",
    "L-085": "A built feature does not change in place; a change to it is a nested CR inside it.",
    "L-086": "An accepted nested change request must still hold: its delta, criteria and guard.",
    "L-087": (
        "The recap's brief says what the document is for and what it delivers: one or two "
        "sentences, at most 240 characters, never copied from the body (missing or stale warns)."
    ),
    "L-088": "A rule ID has one text: two features never word it differently (warning).",
    "L-089": "A decision states its answer; a row that only points at a criterion goes (warning).",
    "L-090": "Long wording stands in one place of a feature and its plan (warning).",
}
# Artifacts a reader looks up by name; each needs a title and an alias list (possibly empty).
NAMED_TYPES = {
    "feature",
    "idea",
    "q",
    "dec",
    "cr",
    "risk",
    "snapshot",
    "amendment",
    "candidates",
}
PLACEHOLDER_TITLES = {
    "reserved feature",
    "tbd",
    "tba",
    "todo",
    "untitled",
    "placeholder",
    "title",
    "n/a",
    "none",
}


def placeholder_title(title, identity=""):
    plain = str(title).strip().strip("()[]<>.").casefold()
    return not plain or plain in PLACEHOLDER_TITLES or plain == str(identity).casefold()


BANNED = (
    "fast",
    "quick",
    "slow",
    "efficient",
    "responsive",
    "scalable",
    "robust",
    "reliable",
    "flexible",
    "modern",
    "seamless",
    "user-friendly",
    "intuitive",
    "easy",
    "simple",
    "straightforward",
    "clean",
    "nice",
    "some",
    "many",
    "few",
    "several",
    "most",
    "various",
    "a lot",
    "minimal",
    "large",
    "small",
    "soon",
    "asap",
    "quickly",
    "real-time",
    "near real-time",
    "immediately",
    "periodically",
    "should",
    "may",
    "might",
    "could",
    "ideally",
    "preferably",
    "where possible",
    "if possible",
    "as appropriate",
    "as needed",
    "where applicable",
    "etc.",
    "and so on",
    "and/or",
    "tbd",
    "tbc",
    "appropriate",
    "adequate",
    "reasonable",
    "sufficient",
    "best practice",
    "industry standard",
    "state of the art",
    "compliant",
    "handle errors gracefully",
    "ensure",
    "support",
    "handle",
    "manage",
    "process",
    "provide",
    "allow",
    "enable",
    "optimize",
    "improve",
    "enhance",
    "minimize",
    "maximize",
)
IMPL = (
    "sql",
    "endpoint",
    "microservice",
    "kafka",
    "redis",
    "react",
    "database table",
    "json",
    "http 500",
)
# Exact limits (all, always, never, every, any, 100%) are not in BANNED: they state a bound.
# Two phrases hold a banned word without its vague sense: "at most" is a limit and
# "support agent" names a role, not a verb.
PRECISE_PHRASE = re.compile(
    r"\bat\s+most\b|\bsupport\s+(?:agent|team|staff|role|desk|ticket)s?\b", re.I
)
REQUIREMENTS = {
    "Goal",
    "Acceptance criteria",
    "Business rules",
    "Non-functional",
    "Edge cases and error behavior",
    "UI/UX",
}
JIRA_KEY = re.compile(r"[A-Z][A-Z0-9]+-\d+\Z")
EMPTY = {"", "—", "-", "None"}


def sequence(value):
    return value if isinstance(value, list) else []


def https(value):
    try:
        url = urlsplit(str(value))
        return (
            url.scheme == "https"
            and bool(url.netloc)
            and not url.username
            and not re.search(r"\s", str(value))
        )
    except ValueError:
        return False


def visible(body):
    """Blank fenced material without shifting source positions."""
    lines, fence = [], None
    for line in body.splitlines():
        m = re.match(r"^\s*(\x60{3,}|~{3,})", line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            lines.append("")
        else:
            lines.append("" if fence else line)
    return "\n".join(lines)


@dataclass
class Doc:
    path: str
    raw: str
    parsed: frontmatter.Parsed

    @classmethod
    def read(cls, path, base):
        return cls.from_text(str(path.relative_to(base)), path.read_text(encoding="utf-8"))

    @classmethod
    def from_text(cls, path, raw):
        return cls(path, raw, frontmatter.parse(raw))

    @property
    def fm(self):
        return self.parsed.fm or {}

    @property
    def spec_id(self):
        return str(self.fm.get("id", ""))

    @property
    def snapshot(self):
        return self.fm.get("type") == "snapshot" and self.fm.get("source_kind") == "jira-issue"

    @property
    def card(self):
        return self.fm.get("card") is True or self.path.endswith(".card.md")

    @property
    def feature_doc(self):
        return self.snapshot or (self.fm.get("type") == "feature" and not self.card)

    @property
    def body(self):
        return visible(self.parsed.body)

    @property
    def sec(self):
        return markdown.sections(self.body, first_line=self.parsed.body_line)

    @property
    def ac(self):
        return markdown.ac_blocks(self.sec.get("Acceptance criteria"))

    def text(self, section):
        sec = self.sec.get(section)
        return sec.text if sec else ""

    def line(self, section):
        sec = self.sec.get(section)
        return sec.line if sec else self.parsed.body_line


@dataclass(frozen=True)
class Finding:
    rule: str
    gate: str
    sev: str
    path: str
    line: int
    msg: str
    subject: str = ""
    waiver: str = ""


class Context:
    def __init__(
        self,
        base,
        scope="REF",
        gate="review",
        program=False,
        docs=(),
        manifest=None,
        definitions=None,
        registry=None,
        built=None,
    ):
        self.base, self.scope, self.gate, self.program = Path(base), scope, gate, program
        self.docs = list(docs)
        self.manifest = manifest or {}
        self.definitions = definitions or set()
        self.registry = registry or tables.Table(list(schema.REGISTRY_COLUMNS))
        self.waivers = []
        self.built = built
        self._sources = None

    @property
    def sources(self):
        if self._sources is None:
            self._sources = cite.Sources(self.base)
        return self._sources

    def feature(self, doc):
        if not doc.snapshot:
            return doc.spec_id
        for key in ("spec_id", "feature_id"):
            ref = ids.parse_ref(str(doc.fm.get(key, "")))
            if ref and ref.id.startswith("FEAT-"):
                return ref.id
        match = re.search(r"Spec ID:\s*(?:[A-Z]{2,5}:)?(FEAT-\d{3})\b", doc.text("Identity"))
        if match:
            return match.group(1)
        for row in self.registry.rows:
            if self.registry.get(row[0], "Last snapshot") == doc.path:
                ref = ids.parse_ref(row[0])
                return ref.id if ref else ""
        return ""

    def rowkey(self, doc):
        feat = self.feature(doc)
        for key in (ids.qualify(self.scope, feat), feat):
            if self.registry.find(key):
                return key
        return ids.qualify(self.scope, feat)

    def cell(self, doc, column):
        return self.registry.get(self.rowkey(doc), column) or ""

    def changed_with_record(self, doc):
        target = self.feature(doc)
        return any(
            d.fm.get("type") == "cr"
            and d.fm.get("status") != "withdrawn"
            and any(
                r.id == target and (r.scope or self.scope) == self.scope
                for r in ids.find_refs(d.raw)
            )
            for d in self.docs
        )


def rule_gate(rule):
    return "publish" if rule in PUBLISH else "review" if rule in REVIEW else "draft"


def decider_named(who: dict) -> bool:
    """True unless the owner decided for themselves, which needs no approver."""
    owner = str(who.get("role", "")).casefold() == "owner"
    return not (owner and str(who.get("name", "")).casefold() == "self")


def _nested_cr_findings(ctx, doc):
    """An accepted nested change request still holds: while it is open and its accept is not
    withdrawn, its Delta rows, criteria and Must not change list pass `changes.check`, and its
    body is the one that was accepted. A proposal being written is not held to it yet."""
    match = re.fullmatch(
        rf"{paths.WORK}/[^/]+/(FEAT-\d{{3,}})/{paths.CHANGES_DIR}/(CR-\d{{3}})/(CR-\d{{3}})\.md",
        doc.path,
    )
    if not match or match.group(2) != match.group(3):
        return ["a nested change request lives at work/<group>/FEAT-NNN/changes/CR-NNN/CR-NNN.md"]
    if str(doc.fm.get("status")) not in changes.OPEN or not doc.fm.get("accepted_hash"):
        return []
    feat, cr = match.group(1), match.group(2)
    try:
        found = changes.check(ctx.base, feat, cr)["findings"]
    except (OSError, ValueError):
        return []
    if changes.accept_state(doc.fm, doc.raw) == "stale":
        found.append(
            f"{cr} changed after it was accepted: accept it again (record.py accept-change)"
        )
    return found


def lint_document(doc, ctx):
    """Emit decidable checks; wording quality remains a human responsibility."""
    findings = []

    def emit(rule, message, line=1, subject="", sev="error"):
        gate = rule_gate(rule)
        if list(GATES).index(gate) <= list(GATES).index(ctx.gate):
            if rule in WARN_ONLY:
                sev = "warn"
            # Imported snapshots are immutable evidence: they are reported but never block a gate.
            if doc.path.startswith(f"{paths.SOURCES}/") and sev == "error":
                sev = "warn"
            findings.append(
                Finding(
                    rule,
                    gate,
                    sev,
                    doc.path,
                    line,
                    message,
                    subject or ctx.feature(doc) or doc.spec_id,
                )
            )

    for line, message in borders.find_one_sided(doc.raw):
        emit("L-024", message, line)
    if not doc.path.endswith(".md"):
        return findings
    fm = doc.fm
    missing = [
        k
        for k in ("id", "type", "status", *(("scope",) if ctx.program else ()))
        if not isinstance(fm.get(k), str) or not fm[k].strip()
    ]
    if doc.parsed.error or doc.parsed.fm is None or missing:
        emit(
            "L-001",
            doc.parsed.error or f"front matter requires {', '.join(missing) or 'a mapping'}",
        )
        return findings
    if not ids.matches_type(str(fm["type"]), doc.spec_id):
        emit("L-002", "use the ID grammar for this document type")
    if fm.get("status") not in schema.STATUSES.get(fm["type"], []):
        emit("L-016", "status is not valid for this type")
    if fm.get("scope", ctx.scope) != ctx.scope:
        emit("L-043", "front matter scope differs from the selected project")
    if fm["type"] == "q" and fm.get("status") != "withdrawn":
        targets = ids.find_refs(str(fm.get("affects", "")))
        # A discovery question names its idea brief (IDEA-<slug>) before any FEAT exists.
        ideas = re.findall(r"IDEA-[a-z0-9-]+", str(fm.get("affects", "")))
        if not targets and not ideas:
            emit("L-059", "a question names the items it blocks in `affects`")
    if fm["type"] == "dec" and not (
        fm.get("subtype") == "lifecycle"
        or fm.get("origin") == "local-transition"
        or fm.get("waives")
    ):
        # Advice, never a block: a solo owner decides without a configured approver or a link.
        sev = "warn"
        who = fm.get("decided_by")
        who = who if isinstance(who, dict) else {}
        if not str(who.get("role", "")).strip() or not str(who.get("name", "")).strip():
            emit("L-060", "a decision records decided_by with a role and a name", sev=sev)
        elif (
            decider_named(who)
            and (approvers := sequence(ctx.manifest.get("approvers")))
            and not any(
                str(a.get("role", "")).casefold() == str(who["role"]).casefold()
                and str(a.get("name", "")).casefold() == str(who["name"]).casefold()
                for a in approvers
                if isinstance(a, dict)
            )
        ):
            emit(
                "L-061",
                f"{who['name']} ({who['role']}) is not in the manifest approvers",
                sev=sev,
            )
        if (
            fm.get("evidence_kind") not in schema.EVIDENCE_KINDS
            or not str(fm.get("evidence_ref", "")).strip()
        ):
            emit("L-060", "a decision records evidence_kind and evidence_ref", sev=sev)
    if fm["type"] == "idea":
        for problem in invest.problems(doc.body):
            emit("L-063", problem)
    if fm["type"] == "cr" and fm.get("subtype") == changes.SUBTYPE:
        for problem in _nested_cr_findings(ctx, doc):
            emit("L-086", problem)
    if fm["type"] == "feature" and not doc.card:
        pending = sorted(
            d.spec_id
            for d in ctx.docs
            if d.fm.get("type") == "amendment"
            and d.fm.get("status") == "proposed"
            and doc.spec_id in {r.id for r in ids.find_refs(str(d.fm.get("affects", "")))}
        )
        if pending:
            emit("L-062", f"pending amendment(s) {', '.join(pending)}: apply or reject first")
        asking = sorted(
            d.spec_id
            for d in ctx.docs
            if d.fm.get("type") == "q"
            and d.fm.get("status") in schema.OPEN_Q
            and blockers.stage_of(d.fm) == "spec"
            and doc.spec_id in {r.id for r in ids.find_refs(str(d.fm.get("affects", "")))}
        )
        if str(fm.get("status")) in increment.BUILT and not doc.card:
            # Every accept and sign-off names the hash of the text it accepted.
            built_hash = hashing.draft_hash(doc.raw)
            marks = (built_hash, hashing.short(built_hash))
            if not any(m in str(e) for e in sequence(fm.get("signoffs")) for m in marks):
                emit(
                    "L-085",
                    "a built feature changed in place; put it back and open a change request "
                    f"(record.py change --of {doc.spec_id} --title '<the change>')",
                )
        if asking:
            emit(
                "L-083",
                f"open question(s) {', '.join(asking)}: answer them, or record one only a "
                "developer can settle with --stage dev",
            )
    if not doc.snapshot and fm["type"] not in {"snapshot", "src"}:
        require_hash = bool(doc.feature_doc and not doc.card and sequence(fm.get("legacy_ids")))
        for problem in cite.problems(ctx.sources, doc.raw, require_hash=require_hash):
            emit("L-057", problem.message, problem.line, sev=problem.severity)
    if fm["type"] in NAMED_TYPES and not doc.card:
        # Snapshots are immutable, so an old one without a name is a warning, not a blocker.
        severity = "warn" if fm["type"] == "snapshot" else "error"
        absent = [k for k in ("title", "aliases") if k not in fm or (k == "title" and not fm[k])]
        if absent or not isinstance(fm.get("aliases"), list):
            emit(
                "L-054",
                f"front matter needs {' and '.join(absent or ['aliases as a list'])}",
                sev=severity,
            )
        elif placeholder_title(fm["title"], doc.spec_id):
            emit("L-055", f"title '{fm['title']}' is a placeholder; name the item", sev=severity)
    role = "card" if doc.card else "snapshot" if doc.snapshot else "definition"
    if role != "snapshot" and fm["type"] not in {"snapshot", "src"}:
        peers = [
            d
            for d in ctx.docs
            if d.spec_id == doc.spec_id
            and ("card" if d.card else "snapshot" if d.snapshot else "definition") == role
        ]
        if len(peers) > 1:
            emit("L-003", "ID has multiple definitions in this representation")
    for ref in ids.find_refs(doc.raw):
        if (not ref.scope or ref.scope == ctx.scope) and (
            ref.id == doc.spec_id or ref.id in doc.ac or ref.id in ids.tombstones(doc.body)
        ):
            continue
        if ids.qualify(ref.scope or ctx.scope, ref.id) not in ctx.definitions:
            emit(
                "L-004",
                f"unresolved reference {ref.qualified}",
                next(
                    (
                        n
                        for n, line in enumerate(doc.raw.splitlines(), 1)
                        if ref in ids.find_refs(line)
                    ),
                    1,
                ),
                subject=ref.id,
            )
    for key, value in fm.items():
        values = value if isinstance(value, list) else [value]
        if key in {"jira_key", "jira_parent"}:
            for val in values:
                if str(val) not in EMPTY and val is not None and not JIRA_KEY.fullmatch(str(val)):
                    emit("L-043", f"invalid Tracker key in {key}")
        if key in {"links", "source", "evidence", "evidence_url"}:
            for val in values:
                url_required = key != "source" or str(val).startswith(("http:", "https:"))
                if url_required and not https(val):
                    emit("L-043", f"{key} requires an https URL")
        if key in {"bo", "br", "nfr", "sources", "applies_to", "affected_ids"} and (
            not isinstance(value, list) or any(ids.parse_ref(str(v)) is None for v in values)
        ):
            emit("L-043", f"{key} must be a list of spec references")
    for number, line in enumerate(doc.body.splitlines(), doc.parsed.body_line):
        if re.search(r"\bhttp://[^\s)>]+", line):
            emit("L-043", "replace insecure URL with https", number)
    if doc.card:
        summary = doc.text("Summary")
        checks = [
            ("card:true", fm.get("card") is True),
            ("home", bool(fm.get("home"))),
            # A link is needed where the card leaves the workspace (publish); an internal tool
            # with nothing to link to may draft and review without one.
            ("links", bool(sequence(fm.get("links"))) or ctx.gate != "publish"),
            ("<=80 file lines", len(doc.raw.splitlines()) <= 80),
            ("Summary section", bool(summary)),
            ("Summary <=150 words", bool(summary) and len(summary.split()) <= 150),
        ]
        failed = [name for name, ok in checks if not ok]
        if failed:
            emit(
                "L-040",
                "card fails: " + ", ".join(failed),
            )
    if fm["type"] == "feature":
        bo_refs = [
            r
            for v in sequence(fm.get("bo"))
            for r in ids.find_refs(str(v))
            if r.id.startswith("BO-")
        ]
        if not bo_refs and ctx.gate == "publish":
            emit("L-005", "feature needs at least one BO reference to publish")
    if doc.feature_doc:
        if len(doc.ac) < review.MIN_CRITERIA:
            emit(
                "L-006",
                f"provide at least {review.MIN_CRITERIA} active acceptance criteria",
                doc.line("Acceptance criteria"),
            )
        acsec = doc.sec.get("Acceptance criteria")
        headings = markdown.iter_sections(doc.body, level=3, first_line=doc.parsed.body_line)
        acid_list = [s.name.split()[0] for s in headings if s.name.startswith("AC-")]
        tables = markdown.ac_tables(acsec)
        acid_list += [row[0].strip("*") for t in tables for _, row, _ in t.rows if row]
        if len(acid_list) != len(set(acid_list)):
            emit("L-003", "acceptance criterion ID is repeated", doc.line("Acceptance criteria"))
        feat = ctx.feature(doc)
        numbers = []
        for acid in [*doc.ac, *markdown.ac_tombstones(acsec)]:
            parsed = ids.parse_ac(acid)
            if parsed and feat == f"FEAT-{parsed[0]:03}" and parsed[1] > 0:
                numbers.append(parsed[1])
            else:
                emit(
                    "L-017",
                    f"{acid} must match {feat} and use a positive ordinal",
                    doc.line("Acceptance criteria"),
                    acid,
                )
        if numbers and (
            len(numbers) != len(set(numbers))
            or min(numbers) != 1
            or len(set(numbers)) != max(numbers)
        ):
            emit(
                "L-017",
                "keep withdrawn ordinals as tombstones; do not reuse them",
                doc.line("Acceptance criteria"),
            )
        for table in tables:
            for number, row, _ in table.rows:
                gone = bool(row) and row[0].startswith("~~")
                if not gone and len(row) != len(table.header):
                    wanted = len(table.header)
                    emit("L-007", f"row has {len(row)} cells, its table has {wanted}", number)
        if acsec:
            grouped = {number for table in tables for number, _ in table.lead}
            for number, line in acsec.lines:
                if number in grouped:
                    continue  # the heading of a criteria table names no criterion
                if line.startswith("### ") and not re.match(r"### AC-\d{3}-\d+\b", line):
                    emit("L-017", "acceptance heading needs a numbered AC ID", number)
        for acid, ac in doc.ac.items():
            # A step opens its line; the same word inside a sentence is only a word.
            positions = [
                re.search(rf"^\s*(?:[-*]\s+)?(?:\*\*)?{word}\b", ac.text, re.I | re.M)
                or re.search(rf"\b{word}\b", ac.text)
                for word in ("Given", "When", "Then")
            ]
            unanswered = schema.UNKNOWN_MARKER.search(ac.text)
            if unanswered and positions[1] is None:
                positions[1] = unanswered
            if any(p is None for p in positions) or [p.start() for p in positions if p] != sorted(
                p.start() for p in positions if p
            ):
                emit("L-007", f"{acid}: put Given, When, Then in order", ac.line, acid)
            if not unanswered and not re.search(
                r'\d|"[^"\n]+"|“[^”\n]+”|(?<!\w)\x27[^\x27\n]+\x27|\x60[^\x60\n]+\x60', ac.text
            ):
                emit("L-008", f"{acid}: add a number or observable literal", ac.line, acid)
        if "UI/UX" in doc.sec and not review.ui_ready(doc.text("UI/UX")):
            emit("L-012", "list the four UI states or start with None", doc.line("UI/UX"))
        registry = task_validation.asset_rows(ctx.base)
        listed = [r.id for v in sequence(fm.get("assets")) for r in ids.find_refs(str(v))]
        shown = doc.text("Context") + "\n" + doc.text("UI/UX")
        for asset in dict.fromkeys(listed):
            if asset not in registry:
                emit("L-066", f"{asset} is not in the asset registry", doc.line("UI/UX"), asset)
            elif asset not in shown:
                emit("L-066", f"cite {asset} in UI/UX so readers see it", doc.line("UI/UX"), asset)
        for asset, (kind, refs) in registry.items():
            named = {r.id for r in ids.find_refs(refs)}
            if feat in named and kind in schema.VISUAL_ASSET_KINDS and asset not in listed:
                emit(
                    "L-067", f"add {asset} ({kind}) to assets: and UI/UX", doc.line("UI/UX"), asset
                )
        scope_out = doc.text("Out of scope")
        if "Out of scope" in doc.sec and not feature_lint.is_reasoned_none(scope_out):
            items = [line for line in scope_out.splitlines() if re.match(r"\s*[-*] ", line)]
            if not items or any(not re.search(r"reason:\s*\S", line, re.I) for line in items):
                emit("L-013", "add at least one exclusion with reason:", doc.line("Out of scope"))
        questions = doc.text("Open questions").strip()
        resolved = (
            "Open questions" not in doc.sec
            or questions == "None"
            or feature_lint.is_reasoned_none(questions)
        )
        if fm["status"] in {"accepted", "published", "ready-for-dev"} and not resolved:
            emit("L-018", "resolve Open questions to None", doc.line("Open questions"))
    markers = doc.body.count("[NEEDS CLARIFICATION")
    if doc.feature_doc or fm["type"] in {"br", "nfr"}:
        # A feature writes an unknown one way; another spelling counts and is named.
        body = re.sub(r"\x60[^\x60\n]*\x60", "", doc.body)
        for match in schema.FOREIGN_UNKNOWN.finditer(body):
            markers += 1
            line = doc.parsed.body_line + body.count("\n", 0, match.start())
            found = match.group(0).strip()
            emit("L-014", f"write '{found}' as [NEEDS CLARIFICATION: Q-NNN]", line)
    # A draft may carry up to three while it is written; review and publish need none, so no
    # open question reaches the tasks or an implementing agent.
    if markers > 3 or (markers and ctx.gate in ("review", "publish")):
        if markers > 3 and ctx.gate == "draft":
            findings.append(
                Finding(
                    "L-014",
                    "draft",
                    "error",
                    doc.path,
                    doc.parsed.body_line,
                    f"resolve clarification markers ({markers} remain)",
                    ctx.feature(doc) or doc.spec_id,
                )
            )
        else:
            emit("L-014", f"resolve clarification markers ({markers} remain)", doc.parsed.body_line)
    requirement_lines = []
    for section in doc.sec.values():
        if section.name in REQUIREMENTS or fm["type"] in {"bo", "br", "fr", "nfr"}:
            requirement_lines.extend((section.name, n, text) for n, text in section.lines)
    if fm["type"] in {"bo", "br", "fr", "nfr"} and not doc.sec:
        requirement_lines = [
            ("Requirement", n, text)
            for n, text in enumerate(doc.body.splitlines(), doc.parsed.body_line)
        ]
    for section, number, text in requirement_lines:
        if text.startswith(("#", ">")):
            continue
        prose = re.sub(
            r'"[^"\n]*"|“[^”\n]*”|(?<!\w)\x27[^\x27\n]*\x27|\x60[^\x60\n]*\x60', "", text
        )
        prose = re.sub(r"\b(?:Must|Should|Could|Won't) have\b", "", prose, flags=re.I)
        scanned = PRECISE_PHRASE.sub("", prose)
        for word in BANNED:
            if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", scanned, re.I):
                emit(
                    "L-009",
                    f"replace vague '{word}' with actor, threshold and condition",
                    number,
                )
        if re.match(
            r"^\s*(?:[-*]\s+)?(?:(?:\*\*)?(?:Given|When|Then)(?:\*\*)?\s+)?(?:it|they|this|that)\s+"
            r"(?:shall|must|will|is|are|can)\b",
            prose,
            re.I,
        ):
            emit("L-009", "name the subject instead of an ambiguous pronoun", number)
        if re.search(r"\bsecure\b", prose, re.I) and not re.search(
            r"\b(tls|encrypt\w*|role|mfa|owasp)\b", prose, re.I
        ):
            emit("L-009", "qualify secure with a control and measurable scope", number)
        if section in {"Goal", "Acceptance criteria", "Business rules"} or fm["type"] in {
            "bo",
            "br",
        }:
            for word in IMPL:
                if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", prose, re.I):
                    emit("L-015", f"move implementation choice '{word}' to design", number)
    nfr_text = (
        doc.text("Non-functional") if doc.feature_doc else doc.body if fm["type"] == "nfr" else ""
    )
    # An absent Non-functional section says what `None — reason` says: no NFR for this feature.
    stated_none = bool(
        doc.feature_doc
        and ("Non-functional" not in doc.sec or feature_lint.is_reasoned_none(nfr_text))
    )
    if stated_none:
        nfr_items = []  # "None — reason": no NFR was stated for this feature
    else:
        nfr_items = [s for s in re.split(r"\n(?=\s*[-*] )", nfr_text) if s.strip()]
    if doc.feature_doc and not nfr_items and not stated_none:
        emit(
            "L-010",
            "supply metric, threshold and operating condition",
            doc.line("Non-functional"),
        )
    for item in nfr_items:
        metric = re.search(
            r"\b(response|latency|time|uptime|availability|throughput|contrast|wcag|retain|retention|rto|rpo|error|rate|records|requests|percentile|p\d+)\b",
            item,
            re.I,
        )
        threshold = re.search(r"\d", re.sub(r"NFR-[A-Z]{2,5}-\d{3}", "", item))
        condition = re.search(
            r"\b(under|at|during|when|per|over|within|for|measured|verified)\b", item, re.I
        )
        if not (metric and threshold and condition):
            emit(
                "L-010",
                "NFR needs a named metric, numeric threshold and condition",
                doc.line("Non-functional"),
            )
    br_text = (
        doc.text("Business rules") if doc.feature_doc else doc.body if fm["type"] == "br" else ""
    )
    for rule in review.rules_without_example(br_text, doc.text("Acceptance criteria")):
        emit(
            "L-011",
            f"'{rule}…' has no worked Example: and no criterion names it",
            doc.line("Business rules"),
        )
    if doc.snapshot:
        names = [section.name for section in markdown.iter_sections(doc.body)]
        if not schema.feature_section_names(names):
            emit("L-038", "snapshot needs the feature sections in order")
        failures = sorted(
            {
                f.rule
                for f in findings
                if f.rule in {f"L-{n:03}" for n in range(6, 16)} and f.sev == "error"
            }
        )
        if failures:
            emit("L-039", "snapshot contract checks failed: " + ", ".join(failures))
    published = ctx.cell(doc, "Last published draft hash")
    has_cr = ctx.changed_with_record(doc)
    if doc.feature_doc and published not in EMPTY and not has_cr:
        if doc.snapshot:
            latest = ctx.cell(doc, "Last snapshot")
            candidates = sorted(
                d.path for d in ctx.docs if d.snapshot and ctx.feature(d) == ctx.feature(doc)
            )
            latest = latest if latest not in EMPTY else max(candidates, default="")
            if doc.path == latest and hashing.draft_hash(doc.raw) != published:
                emit("L-041", "snapshot description differs from the published hash; record a CR")
        elif hashing.draft_hash(doc.raw) != published:
            emit("L-042", "published draft body changed without a CR")
    if doc.snapshot:
        # Snapshots come from Jira; compare with the project's mapping (kitlib/tracker.py).
        found = tracker.of(ctx.manifest)
        status_map = tracker.status_map(found, ctx.manifest) if found.kind == "jira" else {}
        if fm.get("repo_status"):
            expected = status_map.get(progress.delivery_state(str(fm["repo_status"])))
        else:
            feat = str(ctx.feature(doc) or "").split(":")[-1]
            state = progress.feature_delivery_state(ctx.base, feat) if feat else ""
            expected = status_map.get(state)
        if fm.get("jira_status") and expected and fm["jira_status"] != expected:
            emit("L-044", f"Jira status differs from mapped repository status ({expected})")
    if fm["type"] == "feature" and not doc.card:
        if fm["status"] in {
            "accepted",
            "published",
            "ready-for-dev",
            "in-development",
            "done",
        }:
            valid_roles = set()
            digest = hashing.draft_hash(doc.raw)
            for entry in sequence(fm.get("signoffs")):
                if isinstance(entry, dict):
                    role, name, evidence, signed_hash = (
                        entry.get(k) for k in ("role", "name", "evidence", "draft_hash")
                    )
                else:
                    parts = [s.strip() for s in str(entry).split("|")]
                    role, name, evidence, signed_hash = (
                        (parts[0], parts[1], parts[3], parts[4]) if len(parts) == 5 else (None,) * 4
                    )
                if role and name and https(evidence) and signed_hash == digest:
                    valid_roles.add(role)
            required = {
                a.get("role")
                for a in sequence(ctx.manifest.get("approvers"))
                if isinstance(a, dict) and a.get("role")
            } or {"PO"}
            short = hashing.short(digest)
            accepted = any(
                (m := review.ACCEPT_LINE.match(str(e))) and m.group(1) == short
                for e in sequence(fm.get("signoffs"))
            )
            if not accepted and not required <= valid_roles:
                emit(
                    "L-045",
                    "record fresh sign-offs with evidence and draft hash for: "
                    + ", ".join(sorted(required - valid_roles)),
                )
        summary = str(fm.get("title") or fm.get("jira_summary") or "")
        if len(summary) > TITLE_MAX:
            emit(
                "L-046",
                f"title is {len(summary)} characters; boards read best at {TITLE_MAX} or fewer",
                sev="warn",
            )
    if fm.get("type") == "feature" and doc.feature_doc and not doc.card:
        try:
            picture = illustration.assess(doc.raw, ctx.base, ctx.scope)
        except ValueError:
            picture = None
        # The agents audience draws on request only: no L-064 warning (audience.md).
        wants_picture = audience.profile(ctx.base)["illustration_warning"] if ctx.base else True
        if picture and picture["chip"] == illustration.NEEDS and wants_picture:
            emit(
                "L-064",
                "feature needs an illustration and has no recorded dismissal",
                sev="warn",
            )
        if picture:
            loose = [p["svg"] for p in picture["pictures"] if not p["embedded"]]
            if loose:
                emit(
                    "L-070",
                    "embed the picture in UI/UX with embed_diagram.py: " + ", ".join(loose),
                    doc.line("UI/UX"),
                    sev="warn",
                )
            if picture["broken"]:
                emit(
                    "L-070",
                    "an embedded image is not on disk: " + ", ".join(picture["broken"]),
                    doc.line("UI/UX"),
                    sev="warn",
                )
        if picture and picture["stale"]:
            emit(
                "L-065",
                "a diagram cites a withdrawn or missing ID: " + ", ".join(picture["stale"]),
                sev="warn",
            )
    if doc.path.endswith(".md"):
        feature_lint.checks(doc, ctx, emit)
    return findings


def definitions_for(docs, scope):
    defined = set()
    for doc in docs:
        if doc.parsed.error:
            continue
        if doc.spec_id:
            defined.add(ids.qualify(scope, doc.spec_id))
        if not doc.snapshot:
            stated = [*doc.ac, *ids.tombstones(doc.body)]
            if doc.feature_doc:
                # A feature defines the rules it states and the tasks it holds; neither waits for
                # a registry row or a rebuild.
                stated += [*rtm.rule_texts(doc.body), *markdown.task_blocks(doc.body)]
            defined.update(ids.qualify(scope, item) for item in stated)
    return defined


def registry_definitions(registry, scope):
    """Reserved, non-withdrawn registry rows count as definitions before a draft exists."""
    defined = set()
    for row in registry.rows:
        ref = ids.parse_ref(row[0])
        if ref and registry.value(row[0], "State") not in ("withdrawn", "superseded"):
            defined.add(ids.qualify(scope, ref.id))
    return defined


def _foundation_product_file(parts):
    """True for `FEAT-NNN/foundation/` DESIGN.md, notes.md and everything under its `docs/`."""
    for i in range(1, len(parts) - 1):
        if parts[i] == paths.FOUNDATION and parts[i - 1].startswith("FEAT-"):
            return parts[i + 1] == "docs" or parts[i + 1 :] in (
                (design.DESIGN_FILE,),
                (paths.FOUNDATION_NOTES,),
            )
    return False


def discover(base, ignore=()):
    """Exclude originals, derived reports and installed code from document checks."""
    if base.is_symlink():
        raise workspace.WorkspaceError("scope directory must not be a symbolic link")
    skip = {
        ".metadata",
        "raw",
        ".git",
        ".agents",
        ".claude",
        "skills",
        "projects",
        "console",
        "node_modules",
        "plans",
        "as-is",  # analysis files: checked by sw-craft (analyze.py check)
        "material",  # the generated material map: written by sw-craft (intake.py)
        "review",  # review packs and debate records: checked by sw-craft
        "tests",  # the team's own test files beside a feature; the kit reads none
        *(str(i).strip("/") for i in ignore),
    }
    docs = []
    for path in sorted(base.rglob("*")):
        parts = path.relative_to(base).parts
        if any(p in skip for p in parts):
            continue
        if path.name in {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md"}:
            continue
        # Product files the foundation feature holds for the repository and the notes behind
        # their rules, checked by `foundation.py repo-check`, and the project design set, checked by
        # `design_handoff.py result` and `design-check`: never specification records.
        if _foundation_product_file(parts) or parts[0] == paths.DESIGN_SET:
            continue
        # Spec-root reading guide. Example IDs in it are not specification records.
        if path.name == workspace.DOC_INDEX_NAME and path.parent == base:
            continue
        # Generated folder views list items; they are not specification records.
        if paths.is_view(path, base):
            continue
        # A change request's tasks file is checked by the task check, never as a record.
        if path.name.endswith(".tasks.md"):
            continue
        # A skeleton's screen map is checked by `skeleton.py screens-check`, never as a record.
        if path.name == "screen-map.md":
            continue
        if path.is_symlink():
            raise workspace.WorkspaceError(f"refusing symbolic link {path}")
        if path.is_file() and path.suffix in {".md", ".html", ".css", ".svg"}:
            try:
                docs.append(Doc.read(path, base))
            except UnicodeError:
                docs.append(Doc.from_text(str(path.relative_to(base)), "---\ninvalid: [\n---\n"))
    return docs


def registry_findings(ctx):
    out = []
    by_feature, by_key = {}, {}
    defined = {d.spec_id for d in ctx.docs if d.fm.get("type") == "feature"}
    for row in ctx.registry.rows:
        ref = ids.parse_ref(row[0])
        if not ref or (ref.scope and ref.scope != ctx.scope) or not ref.id.startswith("FEAT-"):
            continue
        state = ctx.registry.value(row[0], "State")
        reserved = ref.id not in defined and state not in ("withdrawn", "superseded")
        if reserved and placeholder_title(ctx.registry.value(row[0], "Title"), ref.id):
            out.append(
                Finding(
                    "L-055",
                    "draft",
                    "error",
                    ".metadata/id-registry.md",
                    1,
                    "reserved feature has no real title; record one with the reservation",
                    ref.id,
                )
            )
        key = ctx.registry.get(row[0], "Tracker key") or ""
        if key in EMPTY:
            continue
        if not JIRA_KEY.fullmatch(key):
            out.append(
                Finding(
                    "L-043",
                    "draft",
                    "error",
                    ".metadata/id-registry.md",
                    1,
                    f"invalid Tracker key {key}",
                    ref.id,
                )
            )
        by_feature.setdefault(ref.id, set()).add(key)
        by_key.setdefault(key, set()).add(ref.id)
    if ctx.gate == "publish":
        for feat, keys in sorted(by_feature.items()):
            if len(keys) > 1:
                out.append(
                    Finding(
                        "L-037",
                        "publish",
                        "error",
                        ".metadata/id-registry.md",
                        1,
                        "feature maps to several Tracker keys",
                        feat,
                    )
                )
        for key, feats in sorted(by_key.items()):
            if len(feats) > 1:
                for feat in sorted(feats):
                    out.append(
                        Finding(
                            "L-037",
                            "publish",
                            "error",
                            ".metadata/id-registry.md",
                            1,
                            f"Tracker key {key} maps to several features",
                            feat,
                        )
                    )
        for doc in ctx.docs:
            if (
                doc.fm.get("type") == "feature"
                and doc.fm.get("status") in {"published", "ready-for-dev", "in-development", "done"}
                and doc.spec_id not in by_feature
            ):
                out.append(
                    Finding(
                        "L-037",
                        "publish",
                        "error",
                        doc.path,
                        1,
                        "published feature has no Jira registry mapping",
                        doc.spec_id,
                    )
                )
    return out


def load_waivers(ctx):
    """Only decision records with explicit targets and evidence can excuse findings."""
    for doc in ctx.docs:
        if (
            not re.fullmatch(r"records/decisions/DEC-\d{3}(--[^/]*)?\.md", doc.path)
            or doc.fm.get("type") != "dec"
            or doc.fm.get("status") != "accepted"
            or doc.parsed.error
        ):
            continue
        evidence = doc.fm.get("evidence_url", doc.fm.get("evidence", ""))
        if not https(evidence):
            evidence = next(
                (
                    u.rstrip(".,)")
                    for u in re.findall(r"https://[^\s<>]+", doc.body)
                    if https(u.rstrip(".,)"))
                ),
                "",
            )
        if not evidence:
            continue
        for rule in sequence(doc.fm.get("waives")):
            if rule not in RULE_IDS:
                continue
            for target in sequence(doc.fm.get("applies_to")):
                ref = ids.parse_ref(str(target))
                if ref and (ref.scope or ctx.scope) == ctx.scope:
                    ctx.waivers.append((rule, ref.id, doc.path, str(evidence)))
    ctx.waivers.sort()


def apply_waivers(findings, ctx):
    return [
        replace(
            f,
            waiver=next(
                (
                    f"{path} ({url})"
                    for rule, target, path, url in ctx.waivers
                    if f.rule == rule and f.subject == target
                ),
                "",
            ),
        )
        for f in findings
    ]


def graph_findings(ctx):
    """Links across features, tasks, exports and the graph; never trusts the graph blindly."""
    root = workspace.find_root(ctx.base)
    out = []

    def add(rule, sev, path, line, msg, subject):
        gate = rule_gate(rule)
        if list(GATES).index(gate) <= list(GATES).index(ctx.gate):
            out.append(Finding(rule, gate, sev, path, line, msg, subject))

    for name in workspace.stray_folders(ctx.base, ctx.manifest.get("ignore_folders") or []):
        add(
            "L-058",
            "warn",
            f"{name}/",
            1,
            "folder is unknown to the kit; nothing in it is read",
            name,
        )
    for row in ctx.registry.rows:
        cell = row[ctx.registry.col("Last snapshot")]
        if cell.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", cell):
            add("L-053", "warn", ".metadata/id-registry.md", 1, "registry path is absolute", row[0])

    if ctx.built is not None:
        built = ctx.built
    else:
        if root is None:
            add(
                "L-049",
                "warn",
                ".metadata/generated/graph",
                1,
                "no workspace manifest; the graph cannot be checked",
                ctx.scope,
            )
            return out
        known = workspace.list_scopes(root)
        try:
            built = graph.build_graph(root, known, known)
        except (OSError, ValueError):
            add(
                "L-049",
                "warn",
                ".metadata/generated/graph",
                1,
                "knowledge graph could not be built; the workspace has unreadable content",
                ctx.scope,
            )
            return out

    prefix = f"{ctx.scope}:"
    from kitlib import chain, waves

    for problem in waves.order_problems(ctx.base):
        feat = problem.split(":")[0]
        where = paths.feature_doc(ctx.base, feat).relative_to(ctx.base).as_posix()
        add("L-050", "error", where, 1, problem.split(": ", 1)[-1], f"{ctx.scope}:{feat}")
    # Across projects: an unknown project, a missing feature, a cycle through any project.
    workspace_root = workspace.find_root(ctx.base)
    if workspace_root is not None:
        from kitlib import deps

        for feat, problem in deps.problems(workspace_root, ctx.scope):
            where = paths.feature_doc(ctx.base, feat).relative_to(ctx.base).as_posix()
            add("L-050", "error", where, 1, problem, f"{ctx.scope}:{feat}")
    for feat in taskdoc.features(ctx.base):
        for problem in chain.coverage_problems(ctx.base, feat):
            where = paths.plan_dir(ctx.base, feat).relative_to(ctx.base).as_posix()
            add("L-051", "error", where, 1, problem, f"{ctx.scope}:{feat}")
    for e in built.edges:
        if not e.src.startswith(prefix) or e.cls == "mentioned":
            continue
        rule = e.dst.split(":")[-1].startswith(("BR-", "NFR-")) and e.dst in ctx.definitions
        if e.rel == "implements" and e.res == "unresolved" and rule:
            continue  # stated in a feature; the registry row comes with the next rebuild
        if e.rel == "implements" and e.res in ("unresolved", "withdrawn"):
            add(
                "L-048", "error", e.file, e.line, f"task traces to {e.dst}, which is {e.res}", e.src
            )
        if e.rel == "touches" and e.res in ("missing", "unsafe-path"):
            severity = "error"
            parsed = ids.parse_task(e.src.split(":")[-1])
            if parsed:
                feat_key = f"{e.src.split(':')[0]}:FEAT-{parsed[0]:03d}"
                node = built.nodes.get(feat_key)
                if node is not None and node.extra.get("code") is False:
                    severity = "warn"
            # A plan names the files its task will create; those are not drift until it starts.
            if graph.unbuilt_plan_file(built, e):
                if _marked_new(ctx.base / e.file, e.dst):
                    continue
                severity = "warn"
            add("L-052", severity, e.file, e.line, f"plan file is {e.res}: {e.dst}", e.src)

    for key, node in built.nodes.items():
        if not key.startswith(prefix):
            continue
        if node.kind == "feature-file":
            owner = built.nodes.get(node.owner)
            try:
                draft = (ctx.base / owner.path).read_text(encoding="utf-8") if owner else ""
            except OSError:
                draft = ""
            if owner and draft and node.extra.get("source_hash") != hashing.draft_hash(draft):
                add(
                    "L-047",
                    "warn",
                    node.path,
                    1,
                    ".feature export is stale; regenerate it",
                    node.owner,
                )

    if root is not None:
        out.extend(_graph_state(ctx, root, add))
    return out


def _marked_new(plan, target):
    """True when the plan says it creates the file: `shop/refunds.py (new)`."""
    name = re.escape(target.split("code/", 1)[-1])
    text = plan.read_text(encoding="utf-8") if plan.is_file() else ""
    return re.search(rf"{name}`?\s*\(new\)", text) is not None


def _graph_state(ctx, root, add):
    if root is None:
        return []
    outdir = graph.graph_dir(root, ctx.scope)
    manifest = outdir / "manifest.json"
    if not manifest.is_file():
        add(
            "L-049",
            "warn",
            ".metadata/generated/graph",
            1,
            "knowledge graph is missing; run graph.py build",
            ctx.scope,
        )
        return []
    try:
        recorded = json.loads(manifest.read_text(encoding="utf-8")).get("inputs_digest")
        current = graph.digest(root, graph.input_files(root, [ctx.scope]))
    except (OSError, ValueError):
        recorded, current = None, "x"
    if recorded != current:
        add(
            "L-049",
            "warn",
            ".metadata/generated/graph",
            1,
            "knowledge graph is stale; run graph.py build",
            ctx.scope,
        )
    return []


def legacy_findings(ctx):
    """A legacy ID written in a body must be an alias of some artifact, or the item is unmapped."""
    patterns = [
        str(s.get("legacy_id_pattern", "")).strip().removeprefix("^").removesuffix("$")
        for s in sequence(ctx.manifest.get("sources"))
        if isinstance(s, dict) and s.get("legacy_id_pattern")
    ]
    if not patterns:
        return []
    try:
        regex = re.compile(r"(?<![\w-])(?:" + "|".join(patterns) + r")(?![\w-])")
    except re.error:
        return []
    known = {
        str(a).casefold()
        for doc in ctx.docs
        for a in (doc.fm.get("aliases") if isinstance(doc.fm.get("aliases"), list) else [])
    }
    for row in ctx.registry.rows:
        known |= {a.casefold() for a in ctx.registry.value(row[0], "Aliases").split("|") if a}
    out = []
    for doc in ctx.docs:
        if doc.snapshot or doc.fm.get("type") in {"snapshot", "src", "candidates"}:
            continue
        for number, line in enumerate(doc.body.splitlines(), doc.parsed.body_line):
            for match in regex.finditer(line):
                if match.group(0).casefold() not in known:
                    out.append(
                        Finding(
                            "L-056",
                            "draft",
                            "error",
                            doc.path,
                            number,
                            f"legacy ID {match.group(0)} is not an alias of any artifact",
                            doc.spec_id,
                        )
                    )
    return out


def collect(ctx):
    findings = [f for doc in ctx.docs for f in lint_document(doc, ctx)]
    findings.extend(legacy_findings(ctx))
    findings.extend(registry_findings(ctx))
    findings.extend(graph_findings(ctx))
    # A card and its draft describe the same identity, but independent drafts cannot own an AC.
    owners = {}
    for doc in ctx.docs:
        if not doc.snapshot and not doc.card:
            for acid in [*doc.ac, *ids.tombstones(doc.body)]:
                owners.setdefault(acid, set()).add(doc.path)
    for acid, holders in owners.items():
        if len(holders) > 1:
            for path in sorted(holders):
                findings.append(
                    Finding("L-003", "draft", "error", path, 1, f"{acid} has multiple owners", acid)
                )
    return sorted(
        apply_waivers(findings, ctx),
        key=lambda f: (f.path, f.line, f.rule, f.subject, f.msg, f.waiver),
    )


def report_text(ctx, findings):
    table = tables.Table(["Rule", "Severity", "Location", "Subject", "Message", "Waiver"])
    table.rows = [
        [f.rule, f.sev, f"{f.path}:{f.line}", f.subject, f.msg, f.waiver or "—"] for f in findings
    ]
    errors = sum(f.sev == "error" and not f.waiver for f in findings)
    header = (
        f"# Lint report\n\nScope: {ctx.scope} · Gate: {ctx.gate}\n\n{errors} blocking error(s).\n\n"
    )
    waivers = tables.Table(["Rule", "Applies to", "Decision", "Evidence"])
    waivers.rows = [list(w) for w in ctx.waivers]
    return header + table.render() + "\n## Recognized waivers\n\n" + waivers.render()


def run(root, gate="review", scope=None):
    start = Path(root).resolve()
    if not start.is_dir():
        raise workspace.WorkspaceError("root must be an existing directory")
    workspace_root = workspace.find_root(start)
    if workspace_root is None:
        raise workspace.WorkspaceError(
            "no workspace manifest; run the sw-start workspace setup first"
        )
    selected = workspace.resolve(workspace_root, arg=scope, cwd=start, write=True)
    base = workspace.scope_dir(workspace_root, selected)
    if (
        base.is_symlink()
        or (base / ".metadata").is_symlink()
        or (base / ".metadata/generated/lint-report.md").is_symlink()
    ):
        raise workspace.WorkspaceError("report destination must not be a symbolic link")
    manifest = workspace.load(base / workspace.FLAT_MANIFEST)
    docs = discover(base, manifest.get("ignore_folders") or [])
    defined = definitions_for(docs, selected)
    for other in workspace.list_scopes(workspace_root):
        if other != selected:
            defined.update(
                definitions_for(discover(workspace.scope_dir(workspace_root, other)), other)
            )
    registry_path = base / ".metadata/id-registry.md"
    registry = tables.Table(list(schema.REGISTRY_COLUMNS))
    extra = []
    if registry_path.exists():
        try:
            registry = tables.parse(registry_path.read_text(encoding="utf-8")).table
            if registry is None or registry.header != schema.REGISTRY_COLUMNS:
                raise tables.TableError("registry columns differ from the shared schema")
        except (tables.TableError, UnicodeError) as exc:
            registry = tables.Table(list(schema.REGISTRY_COLUMNS))
            extra.append(
                Finding("L-001", "draft", "error", ".metadata/id-registry.md", 1, str(exc))
            )
    # A reserved registry row is a definition even before its draft exists, so referencing a
    # sibling reservation does not fail L-004. Withdrawn and superseded rows do not define.
    defined.update(registry_definitions(registry, selected))
    # A stored file (a mockup, an image, a link) is defined by its asset registry row.
    defined.update(ids.qualify(selected, asset) for asset in task_validation.asset_rows(base))
    ctx = Context(
        base,
        selected,
        gate,
        workspace.mode_of(workspace_root) == "program",
        docs,
        manifest,
        defined,
        registry,
    )
    load_waivers(ctx)
    findings = sorted(
        [*collect(ctx), *extra], key=lambda f: (f.path, f.line, f.rule, f.subject, f.msg)
    )
    report = base / ".metadata/generated/lint-report.md"
    fsio.atomic_write(report, report_text(ctx, findings))
    errors = sum(f.sev == "error" and not f.waiver for f in findings)
    return (GATES[gate] if errors else 0), {
        "scope": selected,
        "gate": gate,
        "errors": errors,
        "report": ".metadata/generated/lint-report.md",
        "findings": [asdict(f) for f in findings],
        "waivers": [list(w) for w in ctx.waivers],
    }


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", required=True, help="workspace root or directory inside a project"
    )
    parser.add_argument("--scope", help="explicit scope; required at an ambiguous program root")
    parser.add_argument("--gate", choices=GATES, default="review")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--explain", metavar="L-NNN", help="print what one rule checks and exit")
    args = parser.parse_args(argv)
    if args.explain:
        if args.explain not in RULE_HELP:
            print(f"unknown rule {args.explain}", file=sys.stderr)
            return 2
        print(f"{args.explain}: {RULE_HELP[args.explain]}")
        return 0
    try:
        code, data = run(args.root, args.gate, args.scope)
        if args.format == "json":
            print(json.dumps(data, ensure_ascii=False, sort_keys=True))
        else:
            print(
                f"{data['scope']} {data['gate']}: {data['errors']} blocking error(s); "
                f"{data['report']}"
            )
            for f in data["findings"]:
                print(
                    f"{f['path']}:{f['line']}: {f['rule']} {f['sev']} {f['msg']}"
                    + (f" [waived: {f['waiver']}]" if f["waiver"] else "")
                )
        return code
    except Exception as exc:
        print(
            f"LINT FAILED CLOSED: {type(exc).__name__}: {exc}; no passing verdict is available",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
