"""Help a non-technical owner choose a technology stack: intent first, then options.

The owner is asked about the app, never about technology: who uses it, where, how many, what
it keeps, what it must connect to, budget and who looks after it. With enough answers the agent
researches current versions and proposes two or three complete stacks, each with what it is
good for, its tradeoffs and why it fits these answers. The owner picks one (it becomes the
proposed profile, locked on a fresh yes) or decides later: sw-forge then asks before it plans
the first feature that writes code. Everything is kept in `stack.yaml` under `advisor`, so the
choice can be explained later.
"""

from __future__ import annotations

import datetime
import re
from typing import Any

# Plain words only. `settles` names what an answer decides, so the agent can skip questions
# that earlier answers already settled; ask at most two rounds.
QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "users",
        "q": "Who will use it?",
        "options": ["only me", "my team or company", "our customers", "anyone on the internet"],
        "settles": "sign-in, security level, scale",
    },
    {
        "id": "devices",
        "q": "Where will people use it?",
        "options": [
            "in a web browser",
            "as a phone app (iPhone and Android)",
            "as a computer app",
            "several of these",
        ],
        "multi": True,
        "settles": "web, mobile or desktop layers",
    },
    {
        "id": "offline",
        "q": "Must it keep working without internet?",
        "options": ["no", "yes, for reading", "yes, fully, then sync later"],
        "settles": "local storage and sync",
    },
    {
        "id": "scale",
        "q": "How many people will use it at the same time in the first year?",
        "options": ["up to 100", "up to 10,000", "more than 10,000", "no idea yet"],
        "settles": "hosting size and database",
    },
    {
        "id": "data",
        "q": "What will it keep?",
        "options": [
            "simple lists and forms",
            "files, photos or videos",
            "money or payments",
            "personal, health or other sensitive data",
        ],
        "multi": True,
        "settles": "database, file storage, compliance",
    },
    {
        "id": "accounts",
        "q": "How do people sign in?",
        "options": [
            "no sign-in",
            "email and password",
            "company login (Google, Microsoft)",
            "social login (Apple, Google, Facebook)",
        ],
        "multi": True,
        "settles": "auth provider",
    },
    {
        "id": "connect",
        "q": "Must it work with other services?",
        "options": [
            "nothing else",
            "payments",
            "email or messages",
            "our existing company systems",
            "AI features",
        ],
        "multi": True,
        "settles": "integrations",
    },
    {
        "id": "live",
        "q": "Must screens update by themselves, like a chat or a live board?",
        "options": ["no", "yes"],
        "settles": "realtime",
    },
    {
        "id": "budget",
        "q": "What can running it cost each month?",
        "options": ["as close to free as possible", "a small amount", "company cloud budget"],
        "settles": "hosting choice",
    },
    {
        "id": "people",
        "q": "Who will build it and look after it later?",
        "options": [
            "AI agents, with me checking",
            "a developer or team we have",
            "a company we will hire",
        ],
        "settles": "familiar languages, hiring",
        "follow_up": "Do they already know a language or tool well? Name it.",
    },
    {
        "id": "rules",
        "q": "Does your company require anything (a cloud, a language, where data is kept)?",
        "options": ["no", "yes (say what)"],
        "settles": "hard constraints",
    },
    {
        "id": "when",
        "q": "When do you need a first version people can use?",
        "options": ["in weeks", "in a few months", "no rush"],
        "settles": "speed versus flexibility",
    },
]
QUESTION_IDS = tuple(q["id"] for q in QUESTIONS)
# Without these the options would be guesses.
REQUIRED_ANSWERS = ("users", "devices", "data", "people")
TRADEOFFS = ("cost", "speed", "hiring", "hosting", "lock_in", "risk")
OPTION_FIELDS = ("id", "name", "summary", "layers", "hosting", "good_for", "tradeoffs", "why")


class AdvisorError(ValueError):
    pass


def section(data: dict[str, Any]) -> dict[str, Any]:
    advisor = data.get("advisor")
    if not isinstance(advisor, dict):
        advisor = {"answers": {}, "options": [], "chosen": None, "deferred": False}
        data["advisor"] = advisor
    advisor.setdefault("answers", {})
    advisor.setdefault("options", [])
    return advisor


def record_answers(data: dict[str, Any], answers: dict[str, str]) -> dict[str, Any]:
    unknown = sorted(set(answers) - set(QUESTION_IDS))
    if unknown:
        raise AdvisorError(
            f"unknown question: {', '.join(unknown)}; ids: {', '.join(QUESTION_IDS)}"
        )
    advisor = section(data)
    advisor["answers"].update({k: str(v).strip() for k, v in answers.items() if str(v).strip()})
    return advisor


def missing_answers(data: dict[str, Any]) -> list[str]:
    answers = section(data)["answers"]
    return [q for q in REQUIRED_ANSWERS if not answers.get(q)]


def validate_options(options: list[dict[str, Any]]) -> list[str]:
    """Two or three complete options; every tradeoff named; versions backed by a source."""
    problems = []
    if not 2 <= len(options) <= 3:
        problems.append("propose two or three options")
    seen = set()
    for n, option in enumerate(options, 1):
        name = option.get("id") or f"option {n}"
        for field in OPTION_FIELDS:
            if not option.get(field):
                problems.append(f"{name}: {field} is missing")
        if option.get("id") in seen:
            problems.append(f"{name}: duplicate id")
        seen.add(option.get("id"))
        tradeoffs = option.get("tradeoffs") or {}
        problems += [f"{name}: tradeoff {t} is missing" for t in TRADEOFFS if not tradeoffs.get(t)]
        layers = option.get("layers") or {}
        for layer, values in layers.items():
            if not isinstance(values, dict) or not (
                values.get("language") or values.get("framework")
            ):
                problems.append(f"{name}: layer {layer} needs a language or framework")
            elif values.get("framework") and not values.get("framework_version"):
                problems.append(f"{name}: layer {layer} needs the current framework_version")
        sources = option.get("sources") or []
        if not sources or not all(re.match(r"https?://", str(s)) for s in sources):
            problems.append(f"{name}: sources must list the pages that confirm current versions")
    return problems


def record_options(data: dict[str, Any], options: list[dict[str, Any]]) -> dict[str, Any]:
    missing = missing_answers(data)
    if missing:
        raise AdvisorError("ask about the app first; still unanswered: " + ", ".join(missing))
    problems = validate_options(options)
    if problems:
        raise AdvisorError("; ".join(problems))
    advisor = section(data)
    advisor["options"] = options
    advisor["researched"] = datetime.date.today().isoformat()
    advisor["chosen"] = None
    return advisor


def choose(data: dict[str, Any], option_id: str) -> dict[str, Any]:
    """Make one option the proposed profile. Locking still needs the owner's fresh yes."""
    advisor = section(data)
    option = next((o for o in advisor["options"] if str(o.get("id")) == option_id), None)
    if option is None:
        ids = ", ".join(str(o.get("id")) for o in advisor["options"]) or "none yet"
        raise AdvisorError(f"no option {option_id}; options: {ids}")
    keep = (
        "language",
        "version",
        "framework",
        "framework_version",
        "with",
        "build",
        "test",
        "notes",
    )
    data["layers"] = {
        layer: {k: v for k, v in values.items() if k in keep}
        for layer, values in option["layers"].items()
    }
    data["status"] = "proposed"
    data.pop("locked", None)
    advisor["chosen"] = option_id
    advisor["deferred"] = False
    data.setdefault("history", []).append(
        {
            "date": datetime.date.today().isoformat(),
            "change": f"chose option {option_id}: {option.get('name')}",
            "reason": str(option.get("why", ""))[:300],
        }
    )
    return option


def defer(data: dict[str, Any]) -> None:
    section(data)["deferred"] = True


def decision(data: dict[str, Any] | None) -> str:
    """`locked`, `proposed` (layers waiting for the owner's yes), `deferred` or `open`."""
    if not data:
        return "open"
    if data.get("status") == "locked":
        return "locked"
    if data.get("layers"):
        return "proposed"
    if (data.get("advisor") or {}).get("deferred"):
        return "deferred"
    return "open"
