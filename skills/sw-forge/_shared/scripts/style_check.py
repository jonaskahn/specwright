#!/usr/bin/env python3
"""Flag hedges, filler and unquantified words in agent-facing artifacts (agent-style.md).

    style_check.py <file>... [--format json] [--strict]

Front matter, fenced code, inline code and quoted UI text are skipped. Exit codes: 0 report
printed (warnings only), 1 findings under --strict, 2 usage or unreadable file.
"""

import argparse
import json
import re
import sys
from pathlib import Path

STYLE = Path(__file__).resolve().parents[1] / "references" / "agent-style.md"
KINDS = {"Hedge": "hedge", "Filler": "filler", "Vague": "vague"}


def word_lists(text: str) -> dict[str, list[str]]:
    """The Hedge, Filler and Vague lists of agent-style.md's `## Word lists`, their one home."""
    section = re.search(r"(?ms)^## Word lists\n(.*?)(?=^## |\Z)", text)
    lists: dict[str, list[str]] = {kind: [] for kind in KINDS.values()}
    current = None
    for line in section.group(1).splitlines() if section else []:
        item = re.match(r"- (\w+): (.*)", line)
        if item and item.group(1) in KINDS:
            current, rest = KINDS[item.group(1)], item.group(2)
        elif current and line.startswith("  "):
            rest = line
        else:
            current = None
            continue
        lists[current] += [w.strip().lower() for w in rest.split(",") if w.strip()]
    return lists


NUMBER = re.compile(r"\d")
# An ID's digits are no measure; a cited rule (BR or NFR) is.
ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d+(?::L\d+(?:-L\d+)?)?\b")
RULE_ID = re.compile(r"\b(?:BR|NFR)-")
QUOTED = re.compile(r'"[^"]*"|“[^”]*”|`[^`]*`')
FENCE = re.compile(r"^\s*(```|~~~)")


def _patterns():
    out = []
    lists = word_lists(STYLE.read_text(encoding="utf-8")) if STYLE.is_file() else {}
    for kind, words in lists.items():
        for w in words:
            out.append((kind, w, re.compile(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", re.I)))
    return out


PATTERNS = _patterns()


def check_text(text: str, name: str) -> list[dict]:
    findings, fenced, front = [], False, False
    for number, line in enumerate(text.splitlines(), 1):
        if number == 1 and line.strip() == "---":
            front = True
            continue
        if front:
            front = line.strip() != "---"
            continue
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced or line.lstrip().startswith(("|---", "<!--")):
            continue
        plain = QUOTED.sub("", line)
        hits = []
        for kind, word, rx in PATTERNS:
            if rx.search(plain):
                if kind == "vague" and (
                    NUMBER.search(ID.sub("", plain)) or RULE_ID.search(plain)
                ):
                    continue  # the line already carries a measure or names its rule
                hits.append((kind, word))
        for kind, word in hits:
            if not any(word != other and word in other for _, other in hits):
                findings.append({"file": name, "line": number, "kind": kind, "word": word})
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)
    if not PATTERNS:
        print(f"error: no word lists in {STYLE}; reinstall the skill", file=sys.stderr)
        return 2
    findings = []
    try:
        for f in args.files:
            p = Path(f)
            if p.is_file():
                findings += check_text(p.read_text(encoding="utf-8"), f)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for x in findings:
            print(f"{x['file']}:{x['line']}: {x['kind']} '{x['word']}'")
        print(f"style: {len(findings)} warning(s)")
    return 1 if args.strict and findings else 0


if __name__ == "__main__":
    sys.exit(main())
