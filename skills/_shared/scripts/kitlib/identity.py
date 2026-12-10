"""Who is working: the person behind every change, sign-off and history line.

Each person keeps one small file on their own machine, never in the spec:

    ~/.specwright/identity.json   {"version": 1, "username": "tuyen", "name": "Tuyen Nguyen",
                                   "source": "git", "created": "2026-12-10"}

(`SPECWRIGHT_HOME` moves the folder, as it does for the runtime.) No email is kept anywhere: git's
email is read once to suggest a username and then dropped.

`current()` answers in this order, first hit wins:

    1. SPECWRIGHT_USER (and SPECWRIGHT_USER_NAME)   a CI job or a test pins it
    2. the repository's own git identity, when it differs from the global one: a person with a
       work and a private identity on one machine is named as this repository knows them
    3. ~/.specwright/identity.json                  the person chose it (`identity.py set`)
    4. global git config                            unconfirmed: nobody chose it yet
    5. the operating-system user                    unconfirmed
    6. "unknown"                                    unconfirmed

A person is *confirmed* by 1, 2 or 3. Creating and editing never wait for that; a sign-off
(accept, confirm, decide) is refused for an unconfirmed person when the project's `signoff` is
`required` (`require_confirmed`).

The person is one half of "who"; the other is *via*, the agent or tool that did the typing
(`claude-code`, `codex`, `console`, `git`). A sign-off keeps both and the old `mode`
(human, agent or both) in one map:

    confirmed_by: {user: tuyen, name: Tuyen Nguyen, via: claude-code, mode: human,
                   at: 2026-12-10T03:40:00Z}

Older files hold only the mode (`confirmed_by: human`); `parse` reads both shapes.
"""

from __future__ import annotations

import functools
import getpass
import json
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

FILE = "identity.json"
VERSION = 1
USER_ENV = "SPECWRIGHT_USER"
NAME_ENV = "SPECWRIGHT_USER_NAME"
HOME_ENV = "SPECWRIGHT_HOME"
ACTOR_ENV = "SPECWRIGHT_ACTOR"  # set by the console server for the person's own actions
AGENT_ENV = "SPECWRIGHT_AGENT"
UNKNOWN = "unknown"
MODES = ("human", "agent", "both")
# Sources that name a person who chose to be named this way.
CONFIRMED = ("env", "git-local", "file")
SOURCES = (*CONFIRMED, "git", "os", UNKNOWN)
# Best effort when the agent did not name itself: an environment variable its host sets.
HOSTS = (
    ("CLAUDECODE", "claude-code"),
    ("CODEX_SANDBOX", "codex"),
    ("CODEX_SANDBOX_NETWORK_DISABLED", "codex"),
    ("GEMINI_CLI", "gemini-cli"),
    ("CURSOR_AGENT", "cursor"),
)
_SLUG = re.compile(r"[^a-z0-9._-]+")
_NAME_MAX = 60


class IdentityError(ValueError):
    """A username or name that cannot be saved, or a sign-off that needs a confirmed person."""


@dataclass(frozen=True)
class Person:
    username: str
    name: str
    source: str
    note: str = ""  # one line worth telling the person (an identity taken from the repo's git)

    @property
    def confirmed(self) -> bool:
        return self.source in CONFIRMED

    def as_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "name": self.name,
            "source": self.source,
            "confirmed": self.confirmed,
            "note": self.note,
        }


# ----------------------------------------------------------------------------- names


def slug(text: str) -> str:
    """A short, safe username: lower case letters, digits, dot, dash and underscore."""
    return _SLUG.sub("-", (text or "").strip().lower()).strip("-._")[:32]


def clean_name(text: str) -> str:
    """A display name on one line, without control characters."""
    return " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", text or "").split())[:_NAME_MAX]


def home() -> Path:
    base = os.environ.get(HOME_ENV)
    return Path(base) if base else Path.home() / ".specwright"


def path() -> Path:
    return home() / FILE


# ----------------------------------------------------------------------------- sources


def _git(key: str, where: str, cwd: Path | None) -> str:
    """One git config value (`--global` or `--local`); empty when git or the key is missing."""
    try:
        done = subprocess.run(
            ["git", "config", where, "--get", key],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def _from_git(name: str, email: str) -> tuple[str, str]:
    """(username, name) from a git name and email: the email's local part names the user."""
    user = slug(email.split("@", 1)[0]) if email else ""
    return user or slug(name.replace(" ", ".")), clean_name(name) or user


def load_file() -> dict[str, Any] | None:
    """The saved identity, or None when there is none or it cannot be read."""
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not slug(str(data.get("username") or "")):
        return None
    return data


def suggest(cwd: Path | None = None) -> dict[str, str]:
    """What `set` would save if the person took git's word: username, name and where from."""
    name, email = _git("user.name", "--global", cwd), _git("user.email", "--global", cwd)
    if name or email:
        user, display = _from_git(name, email)
        return {"username": user, "name": display, "source": "git"}
    user = slug(_os_user())
    return {"username": user, "name": user, "source": "os" if user else UNKNOWN}


def _os_user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):
        return ""


def save(username: str, name: str = "", source: str = "file") -> dict[str, Any]:
    """Write ~/.specwright/identity.json; refuses an empty username."""
    user = slug(username)
    if not user:
        raise IdentityError("a username needs letters or digits")
    display = clean_name(name) or user
    known = load_file() or {}
    data = {
        "version": VERSION,
        "username": user,
        "name": display,
        "source": source if source in ("file", "git", "os") else "file",
        "created": str(known.get("created") or date.today().isoformat()),
        "updated": date.today().isoformat(),
    }
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    current.cache_clear()
    return data


# ----------------------------------------------------------------------------- who now


def _repo_override(cwd: Path | None) -> Person | None:
    """The repository's own git identity, only when it differs from the global one."""
    if cwd is None:
        return None
    name, email = _git("user.name", "--local", cwd), _git("user.email", "--local", cwd)
    if not (name or email):
        return None
    gname, gemail = _git("user.name", "--global", cwd), _git("user.email", "--global", cwd)
    if (name or gname, email or gemail) == (gname, gemail):
        return None
    user, display = _from_git(name or gname, email or gemail)
    if not user:
        return None
    # The identity used everywhere else: the saved file, else global git.
    saved = load_file() or {}
    usual = slug(str(saved.get("username") or "")) or _from_git(gname, gemail)[0]
    if user == usual:
        return None
    return Person(
        user,
        display,
        "git-local",
        f"this repository's git identity names you {display} ({user}); "
        "your global identity is used everywhere else",
    )


@functools.lru_cache(maxsize=16)
def _resolve(cwd: str) -> Person:
    where = Path(cwd) if cwd else None
    env_user = slug(os.environ.get(USER_ENV, ""))
    if env_user:
        return Person(env_user, clean_name(os.environ.get(NAME_ENV, "")) or env_user, "env")
    local = _repo_override(where)
    if local is not None:
        return local
    saved = load_file()
    if saved:
        user = slug(str(saved["username"]))
        return Person(user, clean_name(str(saved.get("name") or "")) or user, "file")
    guess = suggest(where)
    if guess["username"]:
        return Person(guess["username"], guess["name"], guess["source"])
    return Person(UNKNOWN, UNKNOWN, UNKNOWN)


def current(cwd: Path | str | None = None) -> Person:
    """The person working now, for the repository at `cwd` (see the module docstring)."""
    return _resolve(str(Path(cwd).resolve()) if cwd else "")


current.cache_clear = _resolve.cache_clear  # type: ignore[attr-defined]


def agent() -> str:
    """The agent doing the typing: SPECWRIGHT_AGENT, else a known host, else "agent"."""
    own = slug(os.environ.get(AGENT_ENV, ""))
    if own:
        return own
    for var, host in HOSTS:
        if os.environ.get(var):
            return host
    return "agent"


def via() -> str:
    """`console` for the person's own console actions; otherwise the agent's name."""
    return "console" if os.environ.get(ACTOR_ENV) else agent()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stamp(mode: str | None = None, cwd: Path | str | None = None) -> dict[str, Any]:
    """A sign-off map: who, through what, in which mode, and when."""
    person = current(cwd)
    out: dict[str, Any] = {"user": person.username, "name": person.name, "via": via()}
    if mode:
        if mode not in MODES:
            raise IdentityError(f"mode must be one of {', '.join(MODES)}")
        out["mode"] = mode
    if not person.confirmed:
        out["unconfirmed"] = True
    out["at"] = now()
    return out


def require_confirmed(signoff: str, what: str, cwd: Path | str | None = None) -> None:
    """Refuse a sign-off by an unconfirmed person when the project requires sign-off."""
    if signoff != "required":
        return
    person = current(cwd)
    if not person.confirmed:
        raise IdentityError(
            f"{what} needs a confirmed person under signoff: required; you are "
            f"{person.username!r} ({person.source}). Run identity.py set --username <you> "
            "--name '<Your Name>' (identity.py suggest shows what git says)"
        )


# ----------------------------------------------------------------------------- reading


def parse(value: Any) -> dict[str, Any]:
    """A sign-off in either shape as a map; the old `human|agent|both` keeps its mode only."""
    if isinstance(value, dict):
        out = {k: value[k] for k in ("user", "name", "via", "mode", "at") if value.get(k)}
        if value.get("unconfirmed"):
            out["unconfirmed"] = True
        return out
    text = str(value or "").strip()
    if not text:
        return {}
    if text in MODES:
        return {"mode": text}
    return {"name": text}


def mode_of(value: Any) -> str:
    """`human`, `agent` or `both` from a sign-off in either shape; empty when none."""
    return str(parse(value).get("mode") or "")


def words(value: Any) -> str:
    """A sign-off as a person reads it: "Tuyen Nguyen (tuyen) via claude-code, human"."""
    data = parse(value)
    if not data:
        return ""
    who = data.get("name") or data.get("user") or ""
    if data.get("user") and data.get("name") and data["user"] != data["name"]:
        who = f"{data['name']} ({data['user']})"
    bits = [who] if who else []
    if data.get("via"):
        bits.append(f"via {data['via']}")
    if data.get("mode"):
        bits.append(str(data["mode"]))
    if data.get("unconfirmed"):
        bits.append("unconfirmed")
    return " · ".join(bits)


def short(cwd: Path | str | None = None) -> str:
    """One line for a task's `Status by:`: "tuyen via codex, 2026-12-10T03:40:00Z"."""
    person = current(cwd)
    return f"{person.username} via {via()}, {now()}"
