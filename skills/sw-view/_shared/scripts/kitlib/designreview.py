"""The design review of a built feature: the running screens, the mockups and DESIGN.md.

A feature with screens, in a project whose owner picked a design skill, has one more line in
its plan's Feature DoD (design-handoff.md, The review of the built screens):

    - Design review: design-engine compares the running screens with the mockups and DESIGN.md;
      every difference is fixed, or kept with a reason

The line is the rule: a plan written before it existed keeps the older one. `--dod` is only the
agent's word, so for this line forge.py reads the record kept here, `design/review.json` in the
feature's folder (`design/review-CR-NNN.json` for a change request):

    round          1 the review, 2 the re-check; there is no third
    reviewed       each screen and where it was seen running
    differences    D1, D2, ...: the screen, what differs, the proof, one verdict (VERDICTS)
      decision     what the owner changes (SIDES), or `keep` with a reason
      token_yes    the owner's own yes, when the fix changes a shared part of DESIGN.md
      closed       `kept`, or `fixed` with the proof of the re-check
    skip           the owner's reason, when there was no review
    reopened       tasks that changed a screen after the review was closed, or `owner`

Nothing here draws, starts an app or decides: the skill reports, the owner picks.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from kitlib import (
    design,
    designflow,
    frontmatter,
    fsio,
    identity,
    paths,
    plan_doc,
    stack,
    workspace,
)

NAME = "Design review"
VERDICTS = {
    "screen": "the built screen is wrong: the code changes",
    "design": "the mockup or DESIGN.md is wrong: the design changes",
    "both": "both are wrong: the design changes, then the code",
    "fine": "both hold up: nothing changes, and the reason is kept",
}
# What an owner may pick: which side changes, or none.
SIDES = ("screen", "design", "both")
KEEP = "keep"
LAST_ROUND = 2
OWNER = "owner"
REVIEW = "the review"
STAYS = (
    "show the owner the differences that stay, each with its reason; they may decide otherwise "
    "before the feature is done (--decide D1=screen|design|both)"
)
CLOSED = "the design review is closed; run the end command of the session or verify again"
_LINE = re.compile(rf"^\s*[-*]\s*{NAME}\s*:\s*(.*)$", re.M | re.I)
_NONE = re.compile(r"^none\b\s*[—–-]+\s*\S", re.I)
_PICK = re.compile(r"^(D\d+)=(screen|design|both|keep)(?::\s*(.*))?$", re.S)


# ---- the DoD line -------------------------------------------------------------------------------


def dod_line(skill: str) -> str:
    return (
        f"- {NAME}: {skill} compares the running screens with the mockups and DESIGN.md; "
        "every difference is fixed, or kept with a reason"
    )


def is_line(text: str) -> bool:
    return bool(_LINE.match(text))


def value(plan: plan_doc.Plan | None) -> str | None:
    """What the plan's Feature DoD says about the review, or None without the line."""
    found = _LINE.search(plan.section_text("Feature DoD")) if plan else None
    return found.group(1).strip() if found else None


def required(plan: plan_doc.Plan | None) -> bool:
    """The plan asks for the review: the line is there and is not `None — <reason>`."""
    said = value(plan)
    return bool(said) and not _NONE.match(said or "")


def reviewer(base: Path) -> str | None:
    """The design skill that reviews this project's built screens: the one the owner named.
    None for `self` and while nobody is chosen."""
    root = workspace.find_root(base)
    if root is None:
        return None
    scope = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
    tooling = (stack.load(stack.path_for(root, scope)) or {}).get("tooling")
    return design.skill_of(tooling) if design.external(tooling) else None


def plan_of(base: Path, feat: str, cr: str | None = None) -> plan_doc.Plan | None:
    if cr:
        found = paths.cr_plans_of(base, feat, cr)
        return plan_doc.parse(found[0]) if found else None
    return plan_doc.load(base, feat)


def needed(base: Path, feat: str, cr: str | None = None) -> bool:
    """`done` waits for the review: the plan asks for it, and a named skill can still give it."""
    return required(plan_of(base, feat, cr)) and reviewer(base) is not None


def line_findings(base: Path, feat: str, plan: plan_doc.Plan, ui_tasks: list[str]) -> list[str]:
    """What is wrong with the line in a plan that is still a draft; an older plan keeps its rule."""
    if str(plan.fm.get("status") or "draft") != "draft":
        return []
    said, skill = value(plan), reviewer(base)
    if skill is None:
        if said is None:
            return []
        return [f"{feat}: no design skill is chosen, so Feature DoD takes no {NAME}: line"]
    doc = paths.feature_doc(base, feat)
    fm = (frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}) if doc.is_file() else {}
    screens = designflow.draws_ui(base, feat) and fm.get("kind") != "foundation"
    if said is None and screens:
        return [
            f"{feat}: Feature DoD has no {NAME}: line; the feature has screens and {skill} looks "
            f"at them built. Add `{dod_line(skill)}`, or `- {NAME}: None — <why no task changes "
            "a screen>`"
        ]
    if said is not None and not required(plan) and ui_tasks:
        return [f"{feat}: {', '.join(ui_tasks)} builds a screen, so {NAME} cannot be None"]
    return []


# ---- the record ---------------------------------------------------------------------------------


def record_path(base: Path, feat: str, cr: str | None = None) -> Path:
    return designflow.folder(base, feat) / (f"review-{cr}.json" if cr else "review.json")


def load(base: Path, feat: str, cr: str | None = None) -> dict[str, Any] | None:
    path = record_path(base, feat, cr)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} holds no review")
    return data


def save(base: Path, feat: str, cr: str | None, record: dict[str, Any]) -> None:
    path = record_path(base, feat, cr)
    path.parent.mkdir(parents=True, exist_ok=True)
    fsio.atomic_write(path, json.dumps(record, indent=2, ensure_ascii=False) + "\n")


def rows(record: dict[str, Any] | None) -> list[dict[str, Any]]:
    return list((record or {}).get("differences") or [])


def undecided(record: dict[str, Any]) -> list[dict[str, Any]]:
    return [d for d in rows(record) if not d.get("decision")]


def to_fix(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Differences the owner wants changed and nobody has proven yet."""
    return [d for d in rows(record) if d.get("decision") in SIDES and not d.get("closed")]


def token_waits(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Picked changes of a shared token the owner has not said yes to on its own."""
    return [
        d
        for d in to_fix(record)
        if d.get("token") and d["decision"] in ("design", "both") and not d.get("token_yes")
    ]


def design_side(record: dict[str, Any]) -> list[dict[str, Any]]:
    return [d for d in to_fix(record) if d["decision"] in ("design", "both")]


def kept(base: Path, feat: str, but: str | None = None) -> list[dict[str, str]]:
    """Differences the owner accepted in the feature's reviews, so the next one leaves them."""
    out = []
    for path in sorted(designflow.folder(base, feat).glob("review*.json")):
        if but and path.name == but:
            continue
        for d in rows(json.loads(path.read_text(encoding="utf-8"))):
            if d.get("closed") == "kept":
                out.append({"screen": d["screen"], "what": d["what"], "reason": d.get("why", "")})
    return out


def summary(record: dict[str, Any] | None) -> str:
    """`design review: 2 fixed, 1 kept`, for the plan's `verified:` line."""
    if not record:
        return ""
    if record.get("skip"):
        return f"design review skipped by the owner: {record['skip']['reason']}"
    count = {k: sum(1 for d in rows(record) if d.get("closed") == k) for k in ("fixed", "kept")}
    said = ", ".join(f"{n} {k}" for k, n in count.items() if n)
    return f"design review: {said or 'no difference'}"


# ---- what is still open -------------------------------------------------------------------------


def where(feat: str, cr: str | None = None) -> str:
    return f"--feat {feat}" + (f" --cr {cr}" if cr else "")


def waits(base: Path, feat: str, cr: str | None = None) -> list[str]:
    """What the design review still needs, in the order to do it; empty when it is closed."""
    at = where(feat, cr)
    run = f"design_handoff.py brief --mode review {at}"
    pick = f"design_handoff.py review {at}"
    record = load(base, feat, cr)
    if record is None:
        return [
            f"{NAME}: start the app and run {run} through the design skill, then "
            "design_handoff.py result; the skill compares the running screens with the mockups "
            "and DESIGN.md"
        ]
    if record.get("skip"):
        return []
    if open_ := undecided(record):
        one = open_[0]["id"]
        return [
            f"{NAME}: the owner picks for {_ids(open_)}. Show each difference with its verdict "
            f"and proof, ask, and save the answer: {pick} --decide {one}=screen|design|both or "
            f"--decide {one}=keep:<reason>"
        ]
    if tokens := token_waits(record):
        return [
            f"{NAME}: {_ids(tokens)} changes {tokens[0]['token']}, a shared part of DESIGN.md. "
            "Show the owner the screens under `affects` and ask for this change alone: "
            f"{pick} --token {tokens[0]['id']}"
        ]
    fixing = to_fix(record)
    out = []
    if design_side(record) and designflow.state(base, feat)["design"] != "confirmed":
        out.append(
            f"{NAME}: the design first. Run design_handoff.py brief --mode redesign --feat "
            f"{feat} through the design skill, check the result and confirm it, then bring the "
            "changed design files into the repository"
        )
    if fixing and record["round"] >= LAST_ROUND:
        out.append(
            f"{NAME}: the re-check is done, {_ids(fixing)} still needs its fix. Change it, run "
            f"the tests and save what the screen shows now: {pick} --fixed {fixing[0]['id']} "
            '--proof "..."'
        )
    elif fixing:
        code = [d for d in fixing if d["decision"] != "design"]
        first = f"change the code for {_ids(code)}, run" if code else "run"
        out.append(
            f"{NAME}: {first} the tests again, then re-check the changed screens once: {run}"
        )
    elif again := record.get("reopened"):
        why = "the owner asked for another look" if again == [OWNER] else "changed since the review"
        names = "" if again == [OWNER] else ", ".join(again) + " "
        out.append(f"{NAME}: {names}{why}; look at the screens again: {run}")
    return out


def _ids(found: list[dict[str, Any]]) -> str:
    return ", ".join(d["id"] for d in found)


def next_round(base: Path, feat: str, cr: str | None = None) -> int:
    """The round a review would be now, or ValueError with why there is none."""
    record = load(base, feat, cr)
    if record is None or record.get("skip"):
        return 1
    if record.get("reopened"):
        return LAST_ROUND
    if undecided(record) or token_waits(record):
        raise ValueError(waits(base, feat, cr)[0])
    if not to_fix(record):
        raise ValueError(
            f"{NAME}: closed ({summary(record)}). When the owner asks for another look, run "
            f"design_handoff.py review {where(feat, cr)} --again first"
        )
    if record["round"] >= LAST_ROUND:
        raise ValueError(waits(base, feat, cr)[-1])
    if design_side(record) and designflow.state(base, feat)["design"] != "confirmed":
        raise ValueError(waits(base, feat, cr)[0])
    return LAST_ROUND


def recheck_screens(record: dict[str, Any], screens: list[str]) -> list[str]:
    """The screens a re-check looks at: the changed ones, those a changed token reaches, and
    all of the feature's after a task moved them again."""
    if record.get("reopened"):
        return screens
    named = [d["screen"] for d in to_fix(record)]
    named += [s for d in to_fix(record) if d.get("token_yes") for s in d.get("affects") or []]
    wanted = {slug(n) for n in named}
    return [s for s in screens if slug(s) in wanted] or list(dict.fromkeys(named))


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")


# ---- a review comes back ------------------------------------------------------------------------


def _seen(data: dict[str, Any], wanted: list[str]) -> list[str]:
    seen = {
        slug(r.get("screen", "")): str(r.get("seen") or "").strip()
        for r in data.get("reviewed") or []
        if isinstance(r, dict)
    }
    if not any(seen.values()):
        return ["reviewed names no screen that was seen running (screen, seen: address, size)"]
    return [
        f"the running screen {screen} was not looked at"
        for screen in wanted
        if not seen.get(slug(screen))
    ]


def _difference(n: int, row: dict[str, Any], screens: list[str]) -> list[str]:
    name = f"difference {n} ({row.get('what') or 'no name'})"
    out = [
        f"{name}: {key} is empty"
        for key in ("screen", "what", "proof")
        if not str(row.get(key) or "").strip()
    ]
    verdict = row.get("verdict")
    if verdict not in VERDICTS:
        out.append(f"{name}: verdict is {verdict!r}, not one of {', '.join(VERDICTS)}")
    elif verdict == "fine" and not str(row.get("reason") or "").strip():
        out.append(f"{name}: a difference that may stay needs its reason")
    elif verdict != "fine" and not str(row.get("fix") or "").strip():
        out.append(f"{name}: fix is empty; name the smallest change")
    if row.get("token") and not row.get("affects"):
        out.append(f"{name}: changes {row['token']}, so affects lists every screen that uses it")
    if screens and row.get("screen") and slug(row["screen"]) not in {slug(s) for s in screens}:
        out.append(f"{name}: {row['screen']} is not one of the reviewed screens")
    return out


def _new(row: dict[str, Any], number: int, round_: int) -> dict[str, Any]:
    keys = ("screen", "what", "proof", "verdict", "fix", "reason", "token", "affects")
    out = {"id": f"D{number}", "round": round_, **{k: row[k] for k in keys if row.get(k)}}
    out["decision"] = None
    if row["verdict"] == "fine":
        # Both hold up: nothing to pick. The owner still sees it and may decide otherwise.
        out.update(decision=KEEP, why=row["reason"], closed="kept", decided=REVIEW)
    return out


def take(
    base: Path,
    feat: str,
    cr: str | None,
    data: dict[str, Any],
    screens: list[str],
    cover: list[str],
) -> tuple[list[str], dict[str, Any] | None]:
    """Check one review result and save it: (findings, record). `screens` are the ones in scope,
    `cover` those that must have been seen."""
    old = load(base, feat, cr)
    round_ = next_round(base, feat, cr)
    if data.get("round") not in (None, round_):
        return [f"the result is for round {data.get('round')}, and this is round {round_}"], None
    found = [d for d in data.get("differences") or [] if isinstance(d, dict)]
    findings = _seen(data, cover)
    known = {d["id"]: d for d in to_fix(old)} if old and round_ > 1 else {}
    back = {str(d.get("id")): d for d in found if d.get("id")}
    for name in known:
        if not isinstance((back.get(name) or {}).get("fixed"), bool):
            findings.append(f"{name}: say whether it is fixed now (fixed: true|false)")
        elif not str(back[name].get("proof") or "").strip():
            findings.append(f"{name}: proof is empty; say what the screen shows now")
    findings += [
        f"{name} is no open difference of this review" for name in back if name not in known
    ]
    fresh = [d for d in found if not d.get("id")]
    for n, row in enumerate(fresh, 1):
        findings += _difference(n, row, screens)
    if findings:
        return findings, None
    if known or (old and round_ > 1):
        record = {**old, "round": round_}
        for name, d in known.items():
            row = back[name]
            if row["fixed"]:
                d.update(closed="fixed", closing=row["proof"])
            else:
                # Back to the owner: fix it once more, or accept it with a reason.
                d.update(decision=None, proof=row["proof"], again=True, drawn=False)
        record["differences"] = [known.get(d["id"], d) for d in rows(old)]
    else:
        record = {"round": round_, "differences": []}
    record.pop("reopened", None)
    record["skill"] = data.get("skill")
    record["checks"] = data.get("checks")
    record["at"] = identity.now()
    record["reviewed"] = [r for r in data.get("reviewed") or [] if isinstance(r, dict)]
    first = len(record["differences"])
    record["differences"] += [_new(row, first + n, round_) for n, row in enumerate(fresh, 1)]
    save(base, feat, cr, record)
    return [], record


# ---- the owner picks ----------------------------------------------------------------------------


def _find(record: dict[str, Any], name: str) -> dict[str, Any]:
    for d in rows(record):
        if d["id"] == name:
            return d
    raise ValueError(f"there is no {name}; the review has {_ids(rows(record)) or 'no difference'}")


def decide(base: Path, record: dict[str, Any], picks: list[str]) -> None:
    """`D1=screen|design|both`, `D1=keep:<reason>`, or `yes`: every open one as the review says."""
    stamp = identity.short(base)
    for pick in picks:
        if pick.strip().lower() == "yes":
            for d in undecided(record):
                d.update(decision=d["verdict"], decided=stamp)
            continue
        match = _PICK.match(pick.strip())
        if not match:
            raise ValueError(
                f"--decide takes D1=screen|design|both, D1=keep:<reason> or yes, not {pick!r}"
            )
        name, side, why = match.group(1), match.group(2), (match.group(3) or "").strip()
        d = _find(record, name)
        if d.get("closed") == "fixed":
            raise ValueError(f"{name} is fixed already; a new wish is a change request")
        if side == KEEP and not why:
            raise ValueError(f"{name}=keep needs the owner's reason: --decide '{name}=keep:<why>'")
        d.update(decision=side, decided=stamp, closed="kept" if side == KEEP else None)
        d.pop("token_yes", None)
        if why:
            d["why"] = why


def approve_tokens(base: Path, record: dict[str, Any], names: list[str]) -> None:
    """The owner's own yes to a change that reaches every screen with that token."""
    for name in names:
        d = _find(record, name)
        if not d.get("token") or d.get("decision") not in ("design", "both"):
            raise ValueError(f"{name} changes no shared token; pick what it changes first")
        d["token_yes"] = identity.short(base)


def prove(record: dict[str, Any], name: str, proof: str) -> None:
    """After the re-check: what the screen shows now that the last fix is in."""
    d = _find(record, name)
    if d not in to_fix(record):
        raise ValueError(f"{name} waits for no fix")
    if record["round"] < LAST_ROUND:
        raise ValueError(f"{name}: the re-check proves it; run it first")
    if not proof.strip():
        raise ValueError(f"{name}: --proof says what the screen shows now")
    d.update(closed="fixed", closing=proof.strip())


def skip(base: Path, feat: str, cr: str | None, reason: str) -> dict[str, Any]:
    """No review, on the owner's word only: the app cannot be started here, or the change is
    too small."""
    if not reason.strip():
        raise ValueError("--skip needs --reason, in the owner's words")
    record = load(base, feat, cr)
    if record and not record.get("skip"):
        raise ValueError(
            "the review is there; close its differences instead (--decide D1=keep:<reason>)"
        )
    record = {
        "round": 0,
        "skip": {"reason": " ".join(reason.split()), "by": identity.short(base)},
        "differences": [],
    }
    save(base, feat, cr, record)
    return record


def redesign_notes(record: dict[str, Any]) -> str | None:
    """The design changes the owner picked and the skill has not drawn yet, as redesign notes;
    marks them as handed over. None while a pick is open or nothing is to draw."""
    if undecided(record) or token_waits(record):
        return None
    fresh = [d for d in design_side(record) if not d.get("drawn")]
    if not fresh:
        return None
    lines = ["The owner looked at the built screens and wants these changes of the design:", ""]
    for d in fresh:
        lines.append(f"- {d['screen']}: {d['what']}. Change: {d.get('fix') or d.get('why') or ''}")
        if d.get("why"):
            lines.append(f"  The owner's words: {d['why']}")
        if d.get("token_yes"):
            lines.append(
                f"  The owner said yes to changing {d['token']} in DESIGN.md; it reaches "
                + ", ".join(d["affects"])
            )
        d["drawn"] = True
    return "\n".join(lines)


def tokens_approved(base: Path, feat: str) -> list[str]:
    """Token changes the owner said yes to and no re-check has closed yet, for the redesign."""
    out = []
    for path in sorted(designflow.folder(base, feat).glob("review*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        out += [str(d["token"]) for d in design_side(record) if d.get("token_yes")]
    return list(dict.fromkeys(out))


def reopen(base: Path, feat: str, tid: str, cr: str | None = None) -> bool:
    """A task that builds screens starts again after the review was closed: look once more."""
    record = load(base, feat, cr)
    if record is None or record.get("skip") or waits(base, feat, cr):
        return False
    record["reopened"] = [*(record.get("reopened") or []), tid]
    save(base, feat, cr, record)
    return True


def files(base: Path, feat: str) -> list[Path]:
    """The feature's review records, to share with its status."""
    return sorted(paths.feature_dir(base, feat).glob(f"{designflow.FOLDER}/review*.json"))
