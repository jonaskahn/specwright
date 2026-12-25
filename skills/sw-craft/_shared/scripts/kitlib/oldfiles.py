"""What happens to each agent, rule and design file a repository already has.

`look` lists them with a pick and its reason; the owner keeps, migrates or rewrites each one:

    keep      nothing changes; AGENTS.md leads to the file
    migrate   the new form, with every rule of the team carried over
    rewrite   a new file from the facts and the code

No answer means keep. A migrate or a rewrite waits until the old file is committed, so nothing
is lost, and until the owner says who uses the file outside the repository, so nobody is
surprised. The answers stand in `stack.yaml` as `file=choice` lines (`tooling.existing`) and
`file=who` lines (`tooling.used_outside`).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from kitlib import adopt, agentfile, appnotes, convention, design, fileusers, stacknames

CHOICES = ("keep", "migrate", "rewrite")
LAYOUT = "docs/architecture.md"
# How the lines of an AGENTS.md written by an earlier version begin. They are no team rules.
OLD_LINES = tuple(
    line.strip()
    for line in """
    state assumptions before writing | write only what the | touch only the lines
    turn each task into | source https raw githubusercontent | read the task and
    does this need to | is it already in | does the standard library | can an already installed
    can it be written | write only the minimum | then make the change | finish the change every
    a bug find every | code you move or | two options of the | new logic with a
    delete before you add | no wrapper option config | never cut validation at
    write no comment that | allowed a doc comment | a deliberate shortcut and
    end your reply with | lead with the result | no greeting no restating
    short words one idea | copy code commands paths | show a code change
    use full sentences for | this brevity is for | `make setup` install dependencies
    `make fmt` `make fmt | `make lint` static checks | `make typecheck` types where
    `make test` tests with | `make check` the gate | `make dev` start the
    `make e2e` end to | subject ` type scope | the summary is imperative | the diff shows what
    add a body only | always add a body | no tool or ai | name things for what
    no duplicated logic extract | no dead code commented | handle errors at the
    no comment that says | ui work reads `design | use the tokens never
    every acceptance criterion the | every acceptance criterion that
    `make check` passes coverage | no new dependency outside | the report names the
    this folder is one | this folder is a | before the first line | the rules per language
    """.replace("\n", "|").split("|")
    if line.strip()
)
# In a file the kit wrote these sections hold facts, which the new file takes from the code.
FACT_SECTIONS = re.compile(r"^(?:stack|structure|sources)\b", re.I)


def _git(code: Path, *argv: str) -> str | None:
    try:
        done = subprocess.run(
            ["git", *argv], cwd=code, capture_output=True, text=True, timeout=15, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def committed(code: Path, rel: str) -> bool:
    """Git holds this file exactly as it stands."""
    tracked = _git(code, "ls-files", "--", rel)
    return bool(tracked) and _git(code, "status", "--porcelain", "--", rel) == ""


def _untouched(code: Path, rel: str) -> bool:
    """Nobody changed the file since the commit that brought it."""
    log = _git(code, "log", "--format=%h", "--", rel)
    return committed(code, rel) and len((log or "").split()) == 1


def _start(line: str) -> str:
    return " ".join(re.findall(r"[a-z0-9`']+", line.lower())[:4])


def rules(text: str, by_kit: bool = False) -> list[str]:
    """The rules of an old file, one line each: its list items and paragraphs, without
    headings, code blocks and, in a file the kit wrote (`by_kit`), the kit's own lines."""
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
    text = re.sub(r"^[ \t]*```.*?^[ \t]*```", "", text, flags=re.M | re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out: list[str] = []
    skip, joined = False, False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("#"):
            title = re.sub(r"^#+\s*(?:\d+\.\s*)?", "", line)
            skip, joined = by_kit and bool(FACT_SECTIONS.match(title)), False
            continue
        if not line or skip or re.fullmatch(r"[|:\s-]+", line):
            joined = False
            continue
        item = re.match(r"(?:[-*+]|\d+[.)])\s+(.*)", line)
        if joined and not item and not line.startswith("|"):
            out[-1] += f" {line}"
            continue
        out.append(item.group(1) if item else line.strip("| "))
        joined = True
    known = tuple(OLD_LINES) if by_kit else ()
    kept = []
    for rule in out:
        if rule.startswith(("Source:", "Principles adapted")) or rule.endswith(":"):
            continue
        if _start(rule).startswith(known or ("\0",)) or rule in kept:
            continue
        kept.append(rule)
    return kept


def _old_version(text: str, target: dict[str, str]) -> str:
    """The version an existing conventions file says it is for, when the app uses another."""
    name, chosen = re.escape(stacknames.written(target["name"])), target.get("version") or ""
    head = "\n".join(text.splitlines()[:12])
    found = re.search(rf"\b{name}\s+v?(\d+(?:\.\d+)*)", head, re.I)
    if not (found and chosen) or appnotes._fits(found.group(1), chosen):
        return ""
    return found.group(1)


def _agents(code: Path, text: str, state: dict[str, Any]) -> tuple[str, str]:
    if not [a for a in state["actions"] if not a.startswith("check ")]:
        return "keep", "it is up to date"
    old = bool(agentfile.kit_phrases(text))
    mine = rules(text, by_kit=old)
    if old and not mine:
        return "rewrite", "an earlier version made it, and the team added nothing"
    why = [f"{len(mine)} team rule{'s' if len(mine) != 1 else ''} to keep"]
    if old:
        why.append("the rest is from an earlier version")
    if said := agentfile.repeats(text):
        why.append(f"{len(said)} repeated phrase{'s' if len(said) != 1 else ''} to drop")
    return "migrate", ", ".join(why)


def _rule_file(code: Path, rel: str, target: dict[str, str]) -> tuple[str, str]:
    text = (code / rel).read_text(encoding="utf-8", errors="replace")
    problems = convention.rule_findings(text)
    if "UNKNOWN" in text:
        problems.append("a section is still open")
    was = _old_version(text, target)
    if not problems and not was:
        return "keep", "it is up to date"
    made = bool(re.search(r"^## Sources\b", text, re.M)) and "Tooling:" in text
    about = f" for {stacknames.written(target['name'])} {was}" if was else ""
    if made and _untouched(code, rel):
        return "rewrite", f"an earlier version made it{about}, and nobody changed it"
    if was:
        problems.insert(0, f"it is{about}, the app uses {target['version']}")
    return "migrate", "; ".join(problems)


def look(
    code: Path, profile: dict[str, Any] | None, tooling: dict[str, Any], ui: bool = False
) -> list[dict[str, Any]]:
    """Each file that exists in this folder: `file`, the `pick`, `why`, whether git holds it as
    it stands (`committed`), and what else in the repository uses it (`used_by`, and the
    `headings` others link to). The design has a step of its own, so nobody is listed for it."""
    if tooling.get("ai_workflow", "AGENTS.md") == "none" or not code.is_dir():
        return []
    out = []

    def add(rel: str, pick: str, why: str) -> None:
        out.append({"file": rel, "pick": pick, "why": why, "committed": committed(code, rel)})

    targets = convention.targets(profile, tooling)
    for rel in adopt._present(code, adopt.AGENT_FILES):
        if (code / rel).is_dir():
            add(rel, "keep", "a folder of rules another tool reads")
            continue
        text = (code / rel).read_text(encoding="utf-8", errors="replace")
        if rel == "AGENTS.md":
            add(rel, *_agents(code, text, adopt._agents(code, tooling, targets)))
        elif len(rules(text)) <= 2 and "AGENTS.md" in text or (code / rel).is_symlink():
            add(rel, "keep", "it only leads to AGENTS.md")
        else:
            add(rel, "migrate", "its rules move to AGENTS.md, and it leads there")
    for rel in adopt._present(code, adopt.CONVENTION_DOCS):
        # On a disk that ignores case the same file answers to two names.
        if all(rel.lower() != done["file"].lower() for done in out):
            add(rel, "keep", "the team wrote it")
    for target in targets:
        rel = f"{convention.DIR}/{target['slug']}.md"
        if (code / rel).is_file():
            add(rel, *_rule_file(code, rel, target))
    for path in sorted((code / convention.DIR).glob("*.md")):
        if path.stem not in [t["slug"] for t in targets]:
            add(f"{convention.DIR}/{path.name}", "keep", "the team wrote it")
    if ui and (code / design.DESIGN_FILE).is_file():
        state = adopt._design(code, ui, {k: v for k, v in tooling.items() if k != "design"})
        if state["state"] == "current":
            add(design.DESIGN_FILE, "keep", "it has the current format")
        else:
            add(design.DESIGN_FILE, "migrate", "every token, component and screen is kept")
    names = [f["file"] for f in out if f["file"] != design.DESIGN_FILE]
    users = fileusers.look(code, names)
    for item in out:
        if used := users.get(item["file"]):
            item["used_by"] = used["by"]
            if used["headings"]:
                item["headings"] = used["headings"]
    return out


def answers(tooling: dict[str, Any] | None) -> dict[str, str]:
    """file -> choice, as saved. The lines hold the path, which no key could."""
    lines = (tooling or {}).get("existing") or []
    return dict(str(line).rsplit("=", 1) for line in lines)


def outside(tooling: dict[str, Any] | None) -> dict[str, str] | None:
    """file -> who uses it outside this repository, as the owner said; None while nobody
    answered or the owner does not know. The design has a step of its own."""
    lines = (tooling or {}).get("used_outside")
    if lines is None or lines == "unknown":
        return None
    return {} if lines == "none" else dict(str(line).split("=", 1) for line in lines)


def set_outside(tooling: dict[str, Any], asked: list[str]) -> list[str] | str:
    """The value to keep: `none`, `unknown`, or `file=who` lines beside the ones there."""
    words = [item.strip() for item in asked]
    if words in (["none"], ["unknown"]):
        return words[0]
    known = list(answers(tooling))
    said = outside(tooling) or {}
    for item in words:
        rel, _, who = item.partition("=")
        if rel not in known or rel == design.DESIGN_FILE or not who.strip():
            raise ValueError(
                "--used-by is none, unknown or FILE=WHO; files: "
                + (", ".join(f for f in known if f != design.DESIGN_FILE) or "none")
            )
        said[rel] = " ".join(who.split())
    return [f"{rel}={who}" for rel, who in said.items()]


def _change(choices: dict[str, str]) -> list[str]:
    return [f for f, c in choices.items() if c != "keep" and f != design.DESIGN_FILE]


def held(found: list[dict[str, Any]], tooling: dict[str, Any]) -> list[str]:
    """The files the owner lets change but that stay for now: nobody said who else uses them."""
    here = {f["file"] for f in found if f["why"] != "it is up to date"}
    said = {f: c for f, c in answers(tooling).items() if f in here}
    return _change(said) if outside(tooling) is None else []


def settle(found: list[dict[str, Any]], tooling: dict[str, Any]) -> dict[str, str]:
    """What happens to each file: the owner's answer; keep without one, for a file that waits
    for the answer about who else uses it, and for one that is up to date already, so a second
    run changes nothing."""
    said = answers(tooling)
    stay = {f["file"] for f in found if f["why"] == "it is up to date"}
    stay |= set(held(found, tooling))
    return {f["file"]: "keep" if f["file"] in stay else said.get(f["file"], "keep") for f in found}


def save(found: list[dict[str, Any]], tooling: dict[str, Any], asked: list[str]) -> list[str]:
    """The `file=choice` lines to keep. `yes` takes every pick. Refuses a file that is not
    there, and a change to one git does not hold."""
    picks = {f["file"]: f["pick"] for f in found}
    said = answers(tooling)
    for item in asked:
        if item.strip().lower() == "yes":
            said.update(picks)
            continue
        rel, _, choice = item.rpartition("=")
        if rel not in picks or choice not in CHOICES:
            raise ValueError(
                f"--file is FILE={'|'.join(CHOICES)} or yes; files: {', '.join(picks) or 'none'}"
            )
        said[rel] = choice
    if problem := unsaved(found, said):
        raise ValueError(problem)
    return [f"{rel}={choice}" for rel, choice in said.items() if rel in picks]


def unsaved(found: list[dict[str, Any]], choices: dict[str, str]) -> str | None:
    """Why nothing may be migrated or rewritten yet: a file git does not hold as it stands."""
    waiting = [
        f["file"] for f in found if not f["committed"] and choices.get(f["file"], "keep") != "keep"
    ]
    if not waiting:
        return None
    return (
        f"{', '.join(waiting)}: not committed as it stands. Commit it first, so the old text "
        "is not lost, or keep the file"
    )


def question(
    found: list[dict[str, Any]], tooling: dict[str, Any], reasons: bool = True
) -> list[dict[str, Any]]:
    """One question for all files; only when a pick changes something and is not answered."""
    said = answers(tooling)
    open_ = [f for f in found if f["pick"] != "keep" and f["file"] not in said]
    changing = _change({f["file"]: said.get(f["file"], f["pick"]) for f in found})
    who = []
    if changing and (tooling or {}).get("used_outside") is None:
        who = [
            {
                "key": "used_outside",
                "q": "Does anything outside this repository use these files: "
                f"{', '.join(changing)}?",
                "options": ["no", "yes: which file, and who uses it", "I don't know"],
                "why": "another repository, a docs site or another team can break without a "
                "word; I don't know keeps the files as they are",
                "save": [
                    "set --used-by none",
                    'set --used-by <file>="<who uses it>"',
                    "set --used-by unknown",
                ],
            }
        ]
    if not open_:
        return who
    wide = max(len(f["file"]) for f in found) + 3
    return [
        {
            "key": "existing",
            "q": "These files exist already. What happens to each one?",
            "table": "\n".join(line for f in found for line in _rows(f, wide, reasons)),
            "options": ["yes to all", "change a line: keep, migrate or rewrite", "keep all"],
            "why": "keep changes nothing, migrate carries every rule over, rewrite starts new",
            "default": 0,
            "save": [
                "set --file yes",
                "set --file <file>=keep|migrate|rewrite",
                "set " + " ".join(f"--file {f['file']}=keep" for f in open_),
            ],
            **({"commit_first": late} if (late := _late(found)) else {}),
        },
        *who,
    ]


def _rows(item: dict[str, Any], wide: int, reasons: bool) -> list[str]:
    """The lines of one file in the table: the pick, and who reads a file that would change."""
    out = [f"{item['file']:<{wide}}{item['pick']:<10}" + (item["why"] if reasons else "")]
    if item["pick"] != "keep" and item.get("used_by"):
        parts = f" (links to {', '.join(item['headings'])})" if item.get("headings") else ""
        out.append(f"{'':<{wide + 10}}used by: {', '.join(item['used_by'])}{parts}")
    return [line.rstrip() for line in out]


def _late(found: list[dict[str, Any]]) -> list[str]:
    return [f["file"] for f in found if f["pick"] != "keep" and not f["committed"]]


def users(found: list[dict[str, Any]], choices: dict[str, str]) -> dict[str, list[str]]:
    """file -> what in the repository uses it, for the files that change."""
    return {
        f["file"]: f["used_by"]
        for f in found
        if f.get("used_by") and choices.get(f["file"], "keep") != "keep"
    }


def to_carry(code: Path, choices: dict[str, str]) -> list[tuple[str, str]]:
    """(rule, file) for every rule of a file that is migrated. A design moves as a whole
    through its own set, so its lines are not listed."""
    out = []
    for rel, choice in choices.items():
        if choice != "migrate" or rel == design.DESIGN_FILE or not (code / rel).is_file():
            continue
        text = (code / rel).read_text(encoding="utf-8", errors="replace")
        for rule in rules(text, by_kit=bool(agentfile.kit_phrases(text))):
            out.append((rule, rel))
    return out


def team_docs(tooling: dict[str, Any]) -> list[str]:
    """The team's own rule documents that stay, for the table in AGENTS.md."""
    return [
        rel
        for rel, choice in answers(tooling).items()
        if choice == "keep"
        and (rel in adopt.CONVENTION_DOCS or rel.startswith(f"{convention.DIR}/"))
        and rel.lower() != LAYOUT
    ]
