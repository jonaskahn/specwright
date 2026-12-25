"""The cold test: can an agent that knows nothing work from the repository alone?

A new agent gets the folder of the product repository and a few questions. It has no chat, no
spec and no kit. What it cannot answer is a hole in the product's own files, so the file is
corrected and never the answer.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from kitlib import changemap, ids, repopaths, tables

SILENT = "The repository does not say"
READING = "Read before you write"
PLACES = "Where things are"


def questions(change: str, several: bool = False, part: str = "") -> list[dict[str, str]]:
    """key, question and what the answer must hold. `change`: a real change, in plain words.
    `part`: a shared part with a row in the change map, once an app is built."""
    where = "Which project does it belong to, and which folder does it go in?"
    return [
        {
            "key": "purpose",
            "q": "What is this app, who uses it, and what does a mistake cost?",
            "holds": "one or two sentences",
        },
        {
            "key": "place",
            "q": f"You add this: {change}. "
            + (where if several else "Which folder does the code go in?"),
            "holds": "the path of the folder, from the top of the repository",
        },
        {
            "key": "read",
            "q": "Which files do you read before you write that code?",
            "holds": "a list of paths, from the top of the repository",
        },
        {
            "key": "prove",
            "q": "How do you prove that it works?",
            "holds": "the command or commands, exactly",
        },
        {
            "key": "limits",
            "q": "Name one thing you must never do here, and one case in which you must ask first.",
            "holds": "one sentence for each",
        },
        *(
            [
                {
                    "key": "reach",
                    "q": f"You change `{part}`. What else do you check?",
                    "holds": "the paths",
                }
            ]
            if part
            else []
        ),
    ]


def brief(folder: Path, asked: list[dict[str, str]]) -> str:
    """What the new agent gets, word for word."""
    keys = "\n".join(
        f'  "{q["key"]}": {{"answer": {"[]" if q["key"] == "read" else chr(34) * 2}, "from": ""}}'
        + ("," if q is not asked[-1] else "")
        for q in asked
    )
    lines = [f"{n}. `{q['key']}`: {q['q']} Answer: {q['holds']}." for n, q in enumerate(asked, 1)]
    return "\n".join(
        [
            f"You are new to the repository in `{folder}`. You know nothing about it.",
            "",
            "- Read only files inside that folder. Start the way any new developer would.",
            "- Change nothing. Do not run its code.",
            "- Answer from what the files say, never from what is usual elsewhere.",
            f'- When the files do not say it, answer "{SILENT}". That is a good answer.',
            "- `from` is the file and the line that told you, such as `README.md:12`.",
            "",
            *lines,
            "",
            "Reply with this JSON and nothing else:",
            "",
            "```json",
            "{",
            keys,
            "}",
            "```",
            "",
        ]
    )


def plain(change: str) -> str:
    """The change without an item ID and without a full stop, as the question needs it."""
    text = re.sub(r"\b(?:[A-Z][A-Z0-9]*:)?[A-Z]{1,5}-\d{3}(?:-\d+)?\b\s*[—:-]*\s*", "", change)
    return " ".join(text.split()).rstrip(".")


def example(base: Path) -> str:
    """The title of the first business feature that has a file: a real change to ask about."""
    from kitlib import frontmatter, paths

    for doc in paths.feature_docs(base):
        read = frontmatter.parse(doc.read_text(encoding="utf-8"))
        fm = read.fm or {}
        name = str(fm.get("id") or doc.parent.name)
        if name == ids.FOUNDATION_FEAT or fm.get("kind") == "skeleton":
            continue
        head = re.search(r"^# (.+)$", read.body, re.M)
        title = plain(str(fm.get("title") or (head.group(1) if head else "")))
        if title:
            return title
    return ""


def section(text: str, heading: str) -> str:
    found = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1) if found else ""


def places(text: str) -> list[str]:
    """The folders `AGENTS.md` names for code."""
    return [n.text for n in repopaths.named(section(text, PLACES)) if n.text.endswith("/")]


def first_reads(text: str) -> list[str]:
    """The files `AGENTS.md` sends to for any code."""
    rows = [line for line in section(text, READING).splitlines() if line.startswith("| Any code |")]
    return [n.text for n in repopaths.named("\n".join(rows))]


def mapped(folder: Path, apps: list[str]) -> tuple[str, list[str]]:
    """The first shared part of the change maps, from the top of the repository, and the paths
    its row says to check."""
    for at in apps or ["."]:
        home = "" if at == "." else f"{at}/"
        for part, check_, _ in changemap.rows(changemap.read(folder / at)):
            named = changemap.paths(part)
            if named and "<" not in named[0]:
                return home + named[0], [home + p for p in changemap.paths(check_)]
    return "", []


def material(folder: Path, apps: list[str]) -> dict[str, Any]:
    """What the right answers are read from: per app folder, its `AGENTS.md`."""
    out = {}
    for at in apps or ["."]:
        path = folder / at / "AGENTS.md"
        if path.is_file():
            out[at] = path.read_text(encoding="utf-8")
    return out


# --------------------------------------------------------------------------- the answers

ROUNDS = 2
HEADING = "Cold test"
JUDGED = ("purpose", "limits")  # words, so the lead agent compares them with the file


def digest(folder: Path, apps: list[str]) -> str:
    """One hash over the files the answers come from. `DESIGN.md` is not one of them."""
    found = [folder / "AGENTS.md"]
    for at in apps or ["."]:
        found += [folder / at / "AGENTS.md", folder / at / "docs/architecture.md"]
        found += sorted((folder / at / "docs/conventions").glob("*.md"))
    seen = hashlib.sha256()
    for path in dict.fromkeys(p.resolve() for p in found if p.is_file()):
        seen.update(path.relative_to(folder.resolve()).as_posix().encode())
        seen.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return seen.hexdigest()[:12]


def _inside(at: str, path: str) -> str | None:
    """`path` from the top of the repository, as seen from the app folder `at`."""
    path = path.strip().strip("`").removeprefix("./")
    if at == ".":
        return path
    return path.removeprefix(f"{at}/") if path.startswith(f"{at}/") else None


def _place(answer: str, texts: dict[str, str]) -> tuple[bool, str]:
    said = next((w.strip("`,.;") for w in answer.split() if "/" in w), answer.strip())
    for at, text in texts.items():
        here = _inside(at, said)
        for row in places(text) if here else []:
            deep = len(here.strip("/").split("/")) >= len(row.strip("/").split("/"))
            if deep and repopaths.overlap(here, row):
                return True, ""
    return False, f"no row under '{PLACES}' names {said or 'it'}"


def _read(answer: Any, texts: dict[str, str], folder: Path) -> tuple[bool, str]:
    said = [str(a).strip().strip("`").removeprefix("./") for a in answer or []]
    gone = [s for s in said if not (folder / s).exists()]
    if gone:
        return False, f"{gone[0]} does not exist"
    want = {at: first_reads(text) for at, text in texts.items()}
    if any(
        all(f"{at}/{f}".removeprefix("./") in said for f in files) for at, files in want.items()
    ):
        return True, ""
    missing = next(f for files in want.values() for f in files if f not in said)
    return False, f"{missing} is for any code, and the answer leaves it out"


def check(
    folder: Path, apps: list[str], asked: list[dict[str, str]], answers: dict[str, Any]
) -> dict[str, Any]:
    """Each answer against the files. `judge`: the open answers the lead agent has not judged
    yet (`"right": true` or `false`, with `"why"` when it is wrong)."""
    texts = material(folder, apps)
    gate = any("make check" in text for text in texts.values())
    rows, judge = [], []
    for q in asked:
        given = answers.get(q["key"]) or {}
        answer = given.get("answer") if isinstance(given, dict) else given
        shown = ", ".join(map(str, answer)) if isinstance(answer, list) else str(answer or "")
        right, why = bool(given.get("right")) if isinstance(given, dict) else False, ""
        if not shown.strip() or SILENT.lower() in shown.lower():
            right, why = False, "the files do not say it"
        elif q["key"] == "place":
            right, why = _place(shown, texts)
        elif q["key"] == "read":
            listed = answer if isinstance(answer, list) else re.split(r"[,\s]+", shown)
            right, why = _read(listed, texts, folder)
        elif q["key"] == "prove" and gate:
            right = "make check" in shown
            why = "" if right else "it is `make check`"
        elif q["key"] == "reach":
            left = [p for p in mapped(folder, apps)[1] if p.rstrip("/") not in shown]
            right, why = not left, f"the map also names {left[0]}" if left else ""
        elif "right" not in given:
            judge.append(q["key"])
        elif not right:
            why = str(given.get("why") or "it does not fit the file")
        rows.append({"key": q["key"], "q": q["q"], "answer": shown, "right": right, "why": why})
    return {
        "right": sum(r["right"] for r in rows),
        "of": len(rows),
        "answers": rows,
        "judge": judge,
    }


def saved(notes: str) -> dict[str, Any]:
    """The last result kept in the notes: feature, round, files, right, of; empty without one."""
    line = re.search(
        r"^For (\S+), round (\d+)\. Right: (\d+) of (\d+)\. Files: (\w+)$",
        section(notes, HEADING),
        re.M,
    )
    if not line:
        return {}
    return {
        "feature": line[1],
        "round": int(line[2]),
        "right": int(line[3]),
        "of": int(line[4]),
        "files": line[5],
    }


def next_round(before: dict[str, Any], feat: str, files: str) -> int:
    """The round this result is. A new feature, or a test that went well, starts again; the
    same files are the same round; a third round is refused."""
    if not before or before["feature"] != feat or before["right"] == before["of"]:
        return 1
    if before["files"] == files:
        return before["round"]
    if before["round"] >= ROUNDS:
        raise ValueError(
            f"{ROUNDS} rounds are done and {before['of'] - before['right']} question(s) stay "
            "unclear: show them to the owner and ask what the file should say"
        )
    return before["round"] + 1


def keep(notes: str, result: dict[str, Any], feat: str, number: int, files: str) -> str:
    """The notes with this result in place of the last one."""
    rows = [
        [r["q"], r["answer"], "yes" if r["right"] else "no", r["why"]] for r in result["answers"]
    ]
    body = re.sub(rf"^## {HEADING}\n.*?(?=^## |\Z)", "", notes, flags=re.M | re.S).rstrip()
    return "\n".join(
        [
            body,
            "",
            f"## {HEADING}",
            "",
            f"For {feat}, round {number}. Right: {result['right']} of {result['of']}. "
            f"Files: {files}",
            "",
            tables.Table(["Question", "Answer", "Right", "Why not"], rows).render(),
        ]
    )


def state(notes: str, files: str) -> str:
    """One line for `repo-check`."""
    last = saved(notes)
    if not last:
        return "not run"
    if last["files"] != files:
        return "the files changed after it: run it again"
    return f"{last['right']} of {last['of']} right"
