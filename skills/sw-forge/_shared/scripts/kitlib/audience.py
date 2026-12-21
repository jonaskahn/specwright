"""Who the spec is presented for: the one place that says what each audience changes.

`fusion` (the default) presents the work for the owner, the team and the coding agent.
`agents` keeps every human gate (Purpose agreement, split, accept, tasks confirm, decisions)
and every hashed section, and presents less for people: no persona reviewers, no
`experience` lens suggestion, no illustration warning, no manual-test offer; a named design
skill's screen files name the stories and criteria they serve.

Scripts ask `profile(base)` or `profile_of(name)`; none reads `governance.audience` itself
(the shared reference audience.md says the same in words). Both audiences share one
contract grammar, so a switch never changes a hash or an accept.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import schema, workspace

DEFAULT = schema.DEFAULT_GOVERNANCE["audience"]

# One row per key, one value per audience. A key added for one audience only is a bug
# (workshop/tests/test_audience.py checks every key has both).
PROFILES: dict[str, dict[str, Any]] = {
    "fusion": {
        # Review: persona reviewers from the agreed idea brief's People.
        "personas": True,
        # Review: lenses debate.py never suggests (still available when named).
        "lenses_not_suggested": (),
        # Lint: warn when a feature needs a picture and has none (L-064).
        "illustration_warning": True,
        # sw-start capability card: offer manual test cases (sw-proof).
        "proof_offer": True,
        # Design handoff: screen files of a named design skill list the stories and criteria
        # they serve by ID (design-handoff.md, Audience). Fusion keeps design files ID-free.
        "design_trace": False,
    },
    "agents": {
        "personas": False,
        "lenses_not_suggested": ("experience",),
        "illustration_warning": False,
        "proof_offer": False,
        "design_trace": True,
    },
}


def name_of(manifest: dict[str, Any]) -> str:
    """The audience a loaded manifest names; absent or unknown reads as the default."""
    return workspace.governance_of(manifest)["audience"]


def of(base: Path) -> str:
    """The audience of the project folder `base` (the folder that holds project.yaml)."""
    try:
        return name_of(workspace.load(Path(base) / workspace.FLAT_MANIFEST))
    except workspace.WorkspaceError:
        return DEFAULT


def profile_of(name: str) -> dict[str, Any]:
    return dict(PROFILES.get(name, PROFILES[DEFAULT]))


def profile(base: Path) -> dict[str, Any]:
    """The profile of the project folder `base`, with its audience under `audience`."""
    name = of(base)
    return {"audience": name, **profile_of(name)}
