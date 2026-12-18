#!/usr/bin/env python3
"""Independent review before finalizing: a review pack for the owner, a brief for independent
reviewers, and a check of the debate record.

    debate.py pack  --feat FEAT-NNN    what the owner has not reviewed yet (writes review/…pack.md)
    debate.py lenses --feat FEAT-NNN   which extra reviewers this feature calls for, with the
                                       lines that say so, and the People of the agreed idea
                                       brief as personas (advice; the agent and owner decide)
    debate.py brief --feat FEAT-NNN [--lens NAME ...]
                                       reviewer brief: roles, files to read, output format
    debate.py start --feat FEAT-NNN [--lens NAME ...]
                                       empty debate record bound to the current draft hash

One critic reviews every feature (sign-off optional, at any depth); under required sign-off
two roles review it instead: builder, tester. `review.py accept` waits for that review.
One round: reviewers raise findings in one table, the author answers, the reviewer replies
once to each rebutted blocker (withdrawn, or holds with evidence), then seal. A lens is one
more reviewer this feature needs (critic, security, privacy, money, compliance, data,
experience, operations, performance, integration, or `domain:<field>`; at most 3).
A persona (`persona:<role>`, at most 2, not counted as a lens)
reads every criterion as one of the People the agreed idea brief names. The agent picks
lenses from the idea and the feature, never from a fixed list per project kind.
    debate.py rebuttals --feat FEAT-NNN
                                       rebutted blockers still waiting for the
                                       reviewer's reply
    debate.py seal  --feat FEAT-NNN    after fixes: bind the record to the current hash
    debate.py check --feat FEAT-NNN    validate the record; finalizable or not, open disputes

Common: --cwd <project> [--scope S]. Files go to features/FEAT-NNN/review/. Nothing here approves:
only `review.py accept` records the owner's finalize, and it requires a passing check.
Exit codes: 0 ok (check: finalizable), 1 check not finalizable, 2 usage or file error.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: shared library missing at {_shared}/kitlib; reinstall this skill")
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import (  # noqa: E402
    frontmatter,
    fsio,
    hashing,
    live,
    markdown,
    paths,
    purpose,
    workspace,
)

# Under required sign-off two roles review each feature.
ROLES = ("builder", "tester")
# Otherwise (sign-off optional, at any depth) one critic reviews it: no feature skips review.
LIGHT_ROLES = ("critic",)
# Records written before the two-role default may still carry critic rows.
LEGACY_ROLES = ("critic",)
MAX_LENSES = 3
# A persona reads the criteria as a person the agreed idea brief names; it is not a lens.
MAX_PERSONAS = 2
PERSONA = "persona:"
DOMAIN_LENS = re.compile(r"^domain:[a-z][a-z0-9-]{1,30}$")
# A People entry: the name before the first ":", dash, "(" or ",".
_PERSON_CUT = re.compile(r"\s*(?::|—|–|\s-\s|\(|,)")
# A lens: what its reviewer asks, and the words that show a feature touches it. The words only
# find evidence in English text; the agent adds a lens they miss and says why.
LENSES: dict[str, tuple[str, tuple[str, ...]]] = {
    "critic": (
        "Find ambiguity, contradictions (in the feature, its sources or the target feature for a "
        "change), hidden assumptions, missing rules or edge cases, scope creep.",
        (),
    ),
    "security": (
        "Act as an attacker and as the person who answers for a breach. Who may do each action, "
        "and what stops everyone else? List missing permission rules, secrets in the wrong "
        "place, and actions with no trace of who did them.",
        (
            "login",
            "log in",
            "sign in",
            "password",
            "token",
            "permission",
            "role",
            "access",
            "admin",
            "secret",
            "encrypt",
            "authenticat",
            "authoriz",
            "session",
            "api key",
        ),
    ),
    "privacy": (
        "Act for the person the data is about. What personal data is collected, who sees it, "
        "how long is it kept, how is it removed? List data with no stated purpose or end.",
        (
            "personal data",
            "email address",
            "phone number",
            "date of birth",
            "consent",
            "gdpr",
            "home address",
            "delete my",
            "anonymi",
            "retention",
            "identity document",
        ),
    ),
    "money": (
        "Act as the person who must explain every amount. Check each calculation, rounding, "
        "currency, tax and limit against a worked example. List amounts that could be charged, "
        "paid or refunded twice, wrongly or not at all.",
        (
            "payment",
            "refund",
            "invoice",
            "price",
            "pricing",
            "tax",
            "currency",
            "balance",
            "fee",
            "discount",
            "charge",
            "payout",
            "billing",
            "wallet",
            "credit",
        ),
    ),
    "compliance": (
        "Act as the auditor. Which rule, contract or policy does this answer to, and where is "
        "the proof kept? List duties the feature states without a source, and steps that leave "
        "no record.",
        (
            "regulat",
            "legal",
            "law",
            "audit",
            "contract",
            "policy",
            "license",
            "licence",
            "terms of",
            "compliance",
            "statutory",
            "obligation",
        ),
    ),
    "data": (
        "Act as the owner of the existing data. What happens to records that already exist, to "
        "duplicates, to a run that stops half way? List changes with no way back.",
        (
            "migrat",
            "import",
            "export",
            "backfill",
            "schema",
            "sync",
            "duplicate",
            "merge",
            "history",
            "archive",
            "restore",
            "existing records",
        ),
    ),
    "experience": (
        "Act as a first-time user on the smallest screen named. For each step: what do I see, "
        "what can go wrong, how do I recover? List missing states, messages and ways back.",
        (
            "screen",
            "button",
            "form",
            "page",
            "mobile",
            "tap",
            "click",
            "navigation",
            "message is shown",
            "empty state",
            "loading",
            "notification",
            "accessib",
        ),
    ),
    "operations": (
        "Act as the person on call. How is this turned on, watched, rolled back and repaired? "
        "List failures nobody would notice and steps only one person knows.",
        (
            "deploy",
            "monitor",
            "alert",
            "backup",
            "rollback",
            "outage",
            "on-call",
            "rate limit",
            "retry",
            "queue",
            "scheduled",
            "cron",
            "downtime",
        ),
    ),
    "performance": (
        "Act as the system under its busiest hour. Is every speed or size claim measurable, "
        "with a load and a method? List limits that are missing or cannot be tested.",
        (
            "p95",
            "latency",
            "concurrent",
            "throughput",
            "per second",
            "response time",
            "timeout",
            "large file",
            "bulk",
            "peak",
        ),
    ),
    "integration": (
        "Act as the other system. What exactly is sent and received, what if it is slow, down "
        "or answers twice? List contracts the feature assumes and does not state.",
        (
            "api",
            "webhook",
            "third-party",
            "third party",
            "external system",
            "partner",
            "provider",
            "gateway",
            "callback",
            "integration",
        ),
    ),
}
SEVERITY = ("blocker", "major", "minor")
RESPONSE = ("accepted", "rebutted", "open")
# A rebutted blocker gets one reply from the reviewer who raised it; a rebutted major or minor
# closes on the author's evidence. A record without the Reply column (written before replies)
# keeps the old rule: the owner judges each rebutted blocker.
ARGUED = ("blocker",)
REPLY = ("withdrawn", "holds")
HEADER = "| # | Role | Severity | Finding | Evidence | Response | Resolution | Reply |"
EVIDENCE = re.compile(
    r"(AC-\d{3}-\d+|BR-\d{3}|N?FR-[A-Z]{2,5}-\d{3}|SRC-\d{4}:L\d+|CODE:\S+|Q-\d{3}|L\d+|§)"
)

ROLE_BRIEF = {
    "critic": LENSES["critic"][0],
    "builder": "Act as the developer who must build this alone. List every point where you would "
    "have to guess: undefined data, states, errors, limits, integrations, existing code impact.",
    "tester": "Act as QA. For each AC: can you write one pass and one fail test from text alone? "
    "List untestable criteria, missing negative cases, unmeasurable NFRs, absent test data.",
}


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False
    )
    return done.stdout if done.returncode == 0 else ""


def light(base: Path) -> bool:
    """True unless sign-off is required (then builder and tester review); else one critic."""
    try:
        gov = workspace.governance_of(workspace.load(base / workspace.FLAT_MANIFEST))
    except (OSError, workspace.WorkspaceError):
        return True
    return gov.get("signoff") != "required"


def roles(base: Path) -> tuple[str, ...]:
    """The reviewers every feature gets at this project's depth."""
    return LIGHT_ROLES if light(base) else ROLES


def _paths(base: Path, feat: str) -> dict[str, Path]:
    return {
        "feature": paths.feature_doc(base, feat),
        "card": paths.card(base, feat),
        "pack": paths.review_dir(base, feat) / f"{feat}.pack.md",
        "brief": paths.review_dir(base, feat) / f"{feat}.brief.md",
        "debate": paths.review_dir(base, feat) / f"{feat}.debate.md",
    }


def _questions(base: Path, feat: str) -> list[str]:
    out = []
    for path in paths.record_files(base, "Q"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        affects = " ".join(str(x) for x in (fm.get("affects") or []))
        if re.search(rf"\b{feat}\b", affects) and fm.get("status") not in ("answered", "withdrawn"):
            default = f"; default applied: {fm.get('default')}" if fm.get("default") else ""
            out.append(f"{fm.get('id')} [{fm.get('status')}] {fm.get('title')}{default}")
    return out


def _analyses(base: Path, feat: str, fm: dict) -> list[str]:
    """Analysis files for this feature: by target, or cited by path in it or its target."""
    target = str(fm.get("changes") or "").split(":")[-1]
    texts = [_paths(base, f)["feature"] for f in (feat, target) if f]
    cited = " ".join(t.read_text(encoding="utf-8") for t in texts if t.is_file())
    out = []
    for a in sorted((base / paths.ANALYSIS / "as-is").glob("*.analysis.md")):
        rel = a.relative_to(base).as_posix()
        afm = frontmatter.parse(a.read_text(encoding="utf-8")).fm or {}
        if rel in cited or str(afm.get("target", "")).split(":")[-1] in (feat, target):
            out.append(rel)
    return out


def pack(base: Path, feat: str) -> Path:
    p = _paths(base, feat)
    feature_doc = p["feature"].read_text(encoding="utf-8")
    fm = frontmatter.parse(feature_doc).fm or {}
    digest = hashing.draft_hash(feature_doc)
    card = p["card"].read_text(encoding="utf-8") if p["card"].is_file() else ""
    summary = markdown.sections(frontmatter.parse(card).body).get("Summary") if card else None
    rel = p["feature"].relative_to(workspace.find_root(base) or base)
    last = _git(base, "log", "-1", "--format=%h", "--grep=^sw-craft", "--", str(p["feature"]))
    last = last.strip()
    lines = [
        f"# Review pack — {feat}: {fm.get('title') or fm.get('jira_summary', '')}",
        "",
        f"Draft hash: {hashing.short(digest)} · kind: {fm.get('kind', 'feature')}"
        + (f" · changes {fm['changes']}" if fm.get("changes") else ""),
        "",
        "## What it promises",
        summary.text if summary else "No card yet — read the feature Goal.",
        "",
        "## Not yet reviewed by you",
    ]
    if last:
        diff = _git(base, "diff", "--unified=1", last, "--", str(p["feature"]))
        changed = [
            ln for ln in diff.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))
        ]
        lines.append(f"Changes since your last review (commit {last}): {len(changed)} lines.")
        lines += ["```diff", *changed[:80], "```"]
        if len(changed) > 80:
            lines.append(f"… {len(changed) - 80} more: git diff {last} -- {rel}")
    else:
        lines.append("First review: the whole feature is new to you.")
    qs = _questions(base, feat)
    lines += ["", "## Assumptions and open questions", *(f"- {q}" for q in qs or ["None"])]
    if fm.get("changes") or fm.get("origin") == "as-is":
        lines += ["", "## Existing behaviour", "Read the analysis gap table before finalizing:"]
        lines += [f"- {a}" for a in _analyses(base, feat, fm)] or ["- None found"]
    result = check(base, feat) if p["debate"].is_file() else None
    lines += ["", "## Independent review"]
    if result is None:
        lines.append("Not run yet.")
    else:
        c = result["counts"]
        lines.append(
            f"Findings: {c['total']} · fixed {c['accepted']} · rebutted {c['rebutted']} · "
            f"open {c['open']} · independence: {result['independence']}"
            + (f" · lenses: {', '.join(result['lenses'])}" if result.get("lenses") else "")
        )
        held = {h["id"] for h in result.get("held", [])}
        lines += [f"- {d}" for d in result["disputes"] if d.split(" ")[0] not in held]
        if result.get("held"):
            lines += ["", "## Disputes for you to decide", ""]
            lines.append("The author rebutted these and the reviewer holds. No further rounds:")
            lines.append("you decide each one, or ask for another round.")
            for h in result["held"]:
                lines += [
                    "",
                    f"### {h['id']} ({h['severity']}, {h['role']}): {h['finding']}",
                    f"- Reviewer: {h['reviewer']}",
                    f"- Author: {h['author']}",
                ]
    fsio.atomic_write(p["pack"], "\n".join(lines) + "\n")
    return p["pack"]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40].strip("-")


def people(base: Path, fm: dict) -> dict[str, str]:
    """`persona:<role>` → the brief's line, for each person the agreed idea brief names.

    Read from the People section of the brief the feature was shaped from (bullets, or the
    first column of a table). Empty when there is no brief or the owner has not agreed to the
    current one: a persona stands for a person the owner confirmed, never one the agent made up.
    """
    idea = _idea_file(base, fm)
    if idea is None or purpose.status(base, idea.stem) != "fresh":
        return {}
    body = frontmatter.parse(idea.read_text(encoding="utf-8")).body
    section = markdown.sections(body).get("People")
    found: dict[str, str] = {}
    in_table = False
    for _, line in section.lines if section else []:
        s = line.strip()
        if s.startswith("|"):
            header, in_table = not in_table, True
            cells = [c.strip() for c in s.strip("|").split("|")]
            if header or set(s.replace("|", "").strip()) <= {"-", ":", " "}:
                continue
            name, text = cells[0], " — ".join(c for c in cells if c)
        else:
            in_table = False
            item = re.match(r"^(?:[-*+]|\d+[.)])\s+(.+)$", s)
            if not item:
                continue
            name, text = _PERSON_CUT.split(item.group(1), maxsplit=1)[0], item.group(1)
        name = name.replace("*", "").replace("`", "").strip()
        key = PERSONA + _slug(name)
        if key != PERSONA and len(name.split()) <= 5 and key not in found:
            found[key] = text.replace("*", "").strip()[:160]
    return found


def _over_caps(chosen: list[str]) -> list[str]:
    personas = [n for n in chosen if n.startswith(PERSONA)]
    out = []
    if len(chosen) - len(personas) > MAX_LENSES:
        out.append(f"at most {MAX_LENSES} lenses; drop the ones that matter least")
    if len(personas) > MAX_PERSONAS:
        out.append(f"at most {MAX_PERSONAS} personas; keep the people who use it most")
    return out


def check_lenses(names: list[str] | None, persons: dict[str, str] | None = None) -> list[str]:
    """Lens names as given, validated, without repeats and within the caps.

    A persona must be one of `persons` (the People of the agreed idea brief). At most
    MAX_LENSES lenses and MAX_PERSONAS personas; personas do not count as lenses.
    """
    found: list[str] = []
    for raw in names or []:
        name = raw.strip().lower()
        if name.startswith(PERSONA):
            name = PERSONA + _slug(name[len(PERSONA) :])
            if name not in (persons or {}):
                named = ", ".join(persons or {}) or "nobody (no agreed idea brief with People)"
                raise ValueError(f"unknown persona '{raw}': the agreed idea brief names {named}")
        elif name not in LENSES and not DOMAIN_LENS.match(name):
            raise ValueError(
                f"unknown lens '{raw}': choose from {', '.join(LENSES)}, write domain:<field> "
                "or persona:<role>"
            )
        if name not in found:
            found.append(name)
    over = _over_caps(found)
    if over:
        raise ValueError("; ".join(over))
    return found


def lens_brief(name: str, persons: dict[str, str] | None = None) -> str:
    if name in LENSES:
        return LENSES[name][0]
    if name.startswith(PERSONA):
        role = name[len(PERSONA) :].replace("-", " ")
        said = (persons or {}).get(name)
        return (
            f"Act as {role}"
            + (f" (the idea brief: {said})" if said else "")
            + ". Read every acceptance criterion as that person in their real use: the device in "
            "hand, the place, how often they do it, and what they do today instead. List each "
            "point where they would get stuck, be confused or be blocked."
        )
    field = name.split(":", 1)[1].replace("-", " ")
    return (
        f"Act as an expert in {field}. Judge the feature against how that field really works: "
        "list rules, terms, cases and limits it gets wrong or leaves out."
    )


def _idea_file(base: Path, fm: dict) -> Path | None:
    idea = str(fm.get("idea") or "").split(":")[-1]
    path = base / "analysis" / "ideas" / f"{idea}.md"
    return path if idea and path.is_file() else None


def lenses(base: Path, feat: str) -> dict:
    """The lenses this feature's own text calls for, each with the lines that say so.

    Read from the feature and the idea brief it was shaped from: our analysis, not an imported
    source. The result is advice. A lens the words miss (another language, a special field) is
    added by the agent; one the owner does not want is dropped.
    """
    feature_doc = _paths(base, feat)["feature"]
    parsed = frontmatter.parse(feature_doc.read_text(encoding="utf-8"))
    persons = people(base, parsed.fm or {})
    files = [feature_doc]
    idea = _idea_file(base, parsed.fm or {})
    if idea:
        files.append(idea)
    hits: dict[str, list[str]] = {}
    for path in files:
        body = frontmatter.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(base).as_posix()
        for number, line in enumerate(body.body.splitlines(), body.body_line):
            low = line.lower()
            if not low.strip() or low.lstrip().startswith(("#", "|---", "<!--")):
                continue
            for name, (_, words) in LENSES.items():
                if any(re.search(rf"(?<![a-z]){re.escape(w)}", low) for w in words):
                    hits.setdefault(name, []).append(f"{rel}:{number}: {line.strip()[:110]}")
    ranked = sorted(hits, key=lambda n: (-len(hits[n]), list(LENSES).index(n)))
    suggested = [
        {"lens": name, "lines": len(hits[name]), "evidence": hits[name][:3]}
        for name in ranked[:MAX_LENSES]
    ]
    return {
        "feature": feat,
        "core": list(roles(base)),
        "suggested": suggested,
        "also_seen": [{"lens": n, "lines": len(hits[n])} for n in ranked[MAX_LENSES:]],
        "available": [*LENSES, "domain:<field>"],
        "max": MAX_LENSES,
        "personas": [{"lens": name, "who": who} for name, who in persons.items()],
        "max_personas": MAX_PERSONAS,
        "note": (
            "Advice from the feature's own words. Add a lens the idea needs and the words "
            "missed (another language, a special field: domain:<field>), drop one that does "
            "not matter here, and say why. No evidence and no need means no lens. A persona "
            "comes only from the People of the agreed idea brief; pick the ones who use it most."
        ),
    }


def brief(base: Path, feat: str, chosen: list[str] | None = None) -> Path:
    p = _paths(base, feat)
    feature_doc = p["feature"].read_text(encoding="utf-8")
    fm = frontmatter.parse(feature_doc).fm or {}
    persons = people(base, fm)
    chosen = check_lenses(chosen, persons)
    srcs = sorted(set(re.findall(r"SRC-\d{4}", feature_doc)))
    files = [p["feature"].relative_to(base).as_posix()]
    if p["card"].is_file():
        files.append(p["card"].relative_to(base).as_posix())
    for s in srcs:
        files += [x.relative_to(base).as_posix() for x in (base / paths.SOURCES).glob(f"{s}--*.md")]
    if fm.get("changes"):
        t = str(fm["changes"]).split(":")[-1]
        files.append(paths.feature_doc(base, t).relative_to(base).as_posix())
    files += _analyses(base, feat, fm)
    lines = [
        f"# Reviewer brief — {feat}",
        "",
        "You did not write this feature. You have no chat history. Judge only the files below.",
        "Report problems only, each with evidence (an AC/BR/NFR ID, a SRC or CODE cite, or a",
        "quoted line). No praise, no style nits, at most 8 findings, most severe first.",
        "",
        "## Read only",
        *(f"- {f}" for f in files),
        "",
        "## Roles (one reviewer per role)",
        *(f"- {r}: {ROLE_BRIEF[r]}" for r in roles(base)),
        *(
            ["", "## Lenses for this feature (one more reviewer each)"]
            + [f"- {name}: {lens_brief(name, persons)}" for name in chosen]
            if chosen
            else []
        ),
        "",
        "## Severity",
        "- blocker: building or testing would go wrong or stall.",
        "- major: likely rework or a wrong behaviour in an edge case.",
        "- minor: clarity; safe to ship as is.",
        "",
        "## Output: rows for the Findings table",
        HEADER,
        "Leave Response, Resolution and Reply empty; the author fills Response and Resolution.",
        "",
        "## Reply (only when the author rebuts your blocker)",
        "Answer once in Reply: `withdrawn` when the rebuttal convinces you, or `holds` with",
        "evidence (an AC/BR/NFR ID, a SRC or CODE cite, or a quoted line). No second round.",
    ]
    fsio.atomic_write(p["brief"], "\n".join(lines) + "\n")
    return p["brief"]


def start(base: Path, feat: str, independence: str, chosen: list[str] | None = None) -> Path:
    p = _paths(base, feat)
    feature_doc = p["feature"].read_text(encoding="utf-8")
    chosen = check_lenses(chosen, people(base, frontmatter.parse(feature_doc).fm or {}))
    digest = hashing.draft_hash(feature_doc)
    if p["debate"].is_file():
        old = p["debate"].read_text(encoding="utf-8")
        ofm = frontmatter.parse(old).fm or {}
        if digest in (ofm.get("reviewed_hash"), ofm.get("final_hash")):
            raise ValueError(f"{p['debate'].relative_to(base)} already covers this draft; edit it")
        # The draft changed (a merge or a send-back): keep earlier rounds, open a new one.
        body = frontmatter.parse(old).body
        prior = ofm.get("final_hash") or ofm.get("reviewed_hash")
        earlier = body.replace(
            "## Findings",
            f"## Earlier findings ({hashing.short(str(prior))})",
            1,
        )
        earlier = earlier.replace("## Verdict", "## Earlier verdict", 1)
    else:
        earlier = ""
    text = (
        "---\n"
        f'kind: debate\nfeature: {feat}\nreviewed_hash: {digest}\nfinal_hash: ""\n'
        f"independence: {independence}\nrounds: 0\ndate: {datetime.date.today().isoformat()}\n"
        f"roles: [{', '.join(roles(base))}]\nlenses: [{', '.join(chosen)}]\n"
        "---\n\n## Findings\n\n"
        f"{HEADER}\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n\n"
        "## Verdict\n\nPending\n"
    )
    if earlier:
        text += "\n" + earlier.strip() + "\n"
    fsio.atomic_write(p["debate"], text)
    return p["debate"]


def _rows(body: str) -> tuple[list[str], list[dict[str, str]]]:
    """The Findings table: its header (lower case) and one dict per row."""
    sec = markdown.sections(body).get("Findings")
    rows: list[dict[str, str]] = []
    header: list[str] | None = None
    for _, line in sec.lines if sec else []:
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(s.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        rows.append(dict(zip(header, cells, strict=False)))
    return header or [], rows


def _first_word(text: str) -> str:
    words = text.strip().split()
    return words[0].strip(".,:;—-").lower() if words else ""


def check(base: Path, feat: str) -> dict:
    p = _paths(base, feat)
    if not p["debate"].is_file():
        return {"finalizable": False, "findings": ["no debate record; run the independent review"]}
    parsed = frontmatter.parse(p["debate"].read_text(encoding="utf-8"))
    fm = parsed.fm or {}
    now = hashing.draft_hash(p["feature"].read_text(encoding="utf-8"))
    header, rows = _rows(parsed.body)
    replies = "reply" in header
    problems: list[str] = []
    disputes: list[str] = []
    held: list[dict[str, str]] = []
    waiting: list[dict[str, str]] = []
    # A finding may come from a core role or from a lens this record was started with.
    extra = [str(x).lower() for x in (fm.get("lenses") or [])]
    # Records written before the roles field: the two roles, or a legacy critic.
    core = [str(x).lower() for x in (fm.get("roles") or (*ROLES, *LEGACY_ROLES))]
    allowed = (*core, *extra)
    problems += [f"lenses: {msg}" for msg in _over_caps(extra)]
    counts = {"total": len(rows), "accepted": 0, "rebutted": 0, "open": 0, "blocker_open": 0}
    for r in rows:
        rid = r.get("#", "?")
        role, sev = r.get("role", "").lower(), r.get("severity", "").lower()
        resp, res = r.get("response", "").lower(), r.get("resolution", "")
        if role not in allowed or sev not in SEVERITY:
            problems.append(
                f"{rid}: role must be {'/'.join(dict.fromkeys(allowed))}, "
                f"severity {'/'.join(SEVERITY)}"
            )
        if not EVIDENCE.search(r.get("evidence", "")):
            problems.append(
                f"{rid}: finding has no evidence (ID, cite or line); drop it or add one"
            )
        if resp not in RESPONSE:
            problems.append(f"{rid}: author response missing (accepted, rebutted or open)")
            continue
        counts[resp] += 1
        if resp == "accepted" and not res:
            problems.append(f"{rid}: accepted needs the fix in Resolution")
        reply = r.get("reply", "")
        argued = resp == "rebutted" and sev in ARGUED
        if reply and not argued:
            problems.append(f"{rid}: only a rebutted blocker gets a reply; clear Reply")
        if resp == "rebutted":
            side = {
                "id": rid,
                "severity": sev,
                "role": role,
                "finding": r.get("finding", "")[:100],
                "author": res,
            }
            if not EVIDENCE.search(res):
                problems.append(f"{rid}: a rebuttal needs evidence in Resolution")
            elif argued and replies:
                # One reply from the reviewer who raised it; a held finding goes to the owner.
                word = _first_word(reply)
                if not word:
                    waiting.append(side)
                    problems.append(
                        f"{rid}: the {role} reviewer has not replied to the rebuttal "
                        "(withdrawn, or holds with evidence); see debate.py rebuttals"
                    )
                elif word not in REPLY:
                    problems.append(f"{rid}: Reply must start with withdrawn or holds")
                elif word == "holds" and not EVIDENCE.search(reply):
                    problems.append(f"{rid}: a reply that holds needs evidence")
                elif word == "holds":
                    held.append({**side, "reviewer": reply})
                    disputes.append(f"{rid} ({sev}, {role}): {side['finding']} — owner decides")
            elif argued and "withdrawn" not in res.lower():
                # A record without replies: the owner, not a second pass, judges each rebuttal.
                evidence = r.get("evidence", "")
                held.append({**side, "reviewer": f"{side['finding']} ({evidence})"})
                disputes.append(f"{rid} ({sev}, {role}): {side['finding']} — owner decides")
        if resp == "open":
            if not re.search(r"Q-\d{3}|owner", res, re.I):
                problems.append(f"{rid}: open needs a Q-NNN or 'owner' in Resolution")
            disputes.append(f"{rid} ({sev}, {role}): {r.get('finding', '')[:100]} — {res}")
            if sev == "blocker":
                counts["blocker_open"] += 1
    if not rows and str(fm.get("rounds", "0")) == "0":
        problems.append("no findings and no round recorded; run the reviewers")
    final = str(fm.get("final_hash") or "")
    if counts["accepted"] and final != now:
        problems.append("fixes were accepted: run `debate.py seal` after editing the draft")
    elif final and final != now:
        problems.append("the draft changed after sealing; review the change again")
    elif not counts["accepted"] and fm.get("reviewed_hash") != now and final != now:
        problems.append("the draft changed after review; review the change again")
    return {
        "feature": feat,
        "independence": fm.get("independence", "unknown"),
        "roles": core,
        "lenses": extra,
        "counts": counts,
        "replies": replies,
        "disputes": disputes,
        "held": held,
        "waiting": waiting,
        "findings": problems,
        "finalizable": not problems and counts["blocker_open"] == 0,
    }


def rebuttals(base: Path, feat: str) -> dict:
    """Rebutted blockers whose reviewer has not replied yet."""
    result = check(base, feat)
    return {
        "feature": feat,
        "replies": result.get("replies", False),
        "waiting": result.get("waiting", []),
        "note": (
            "Give each row back to the reviewer who raised it, with the author's Resolution. "
            "They answer once in Reply: withdrawn, or holds with evidence."
            if result.get("replies")
            else "This record has no Reply column: the owner judges each rebuttal in the pack."
        ),
    }


def seal(base: Path, feat: str) -> str:
    p = _paths(base, feat)
    text = p["debate"].read_text(encoding="utf-8")
    now = hashing.draft_hash(p["feature"].read_text(encoding="utf-8"))
    text = re.sub(r"^final_hash:.*$", f"final_hash: {now}", text, count=1, flags=re.M)
    m = re.search(r"^rounds:\s*(\d+)", text, re.M)
    rounds = int(m.group(1)) + 1 if m else 1
    text = re.sub(r"^rounds:.*$", f"rounds: {rounds}", text, count=1, flags=re.M)
    fsio.atomic_write(p["debate"], text)
    return now


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "command", choices=["pack", "lenses", "brief", "start", "rebuttals", "seal", "check"]
    )
    parser.add_argument(
        "--lens",
        action="append",
        default=[],
        help=(
            "an extra reviewer for this feature (brief, start): a lens, domain:<field> or "
            "persona:<role> from the agreed idea brief; repeat for more"
        ),
    )
    parser.add_argument("--feat", required=True)
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    parser.add_argument("--independence", choices=["subagent", "same-session"], default="subagent")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.feat, cwd, args.command != "check")
        base = workspace.scope_dir(root, scope)
        feat = args.feat.split(":")[-1]
        if not _paths(base, feat)["feature"].is_file():
            raise ValueError(f"no feature for {feat}")
        if args.command == "check":
            result = check(base, feat)
            print(json.dumps(result, indent=2))
            return 0 if result["finalizable"] else 1
        if args.command == "lenses":
            print(json.dumps(lenses(base, feat), indent=2))
            return 0
        if args.command == "rebuttals":
            print(json.dumps(rebuttals(base, feat), indent=2))
            return 0
        out = {
            "pack": lambda: pack(base, feat),
            "brief": lambda: brief(base, feat, args.lens),
            "start": lambda: start(base, feat, args.independence, args.lens),
            "seal": lambda: seal(base, feat),
        }[args.command]()
        print(out.relative_to(base).as_posix() if isinstance(out, Path) else out)
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
