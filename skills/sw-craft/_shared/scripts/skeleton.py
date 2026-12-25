#!/usr/bin/env python3
"""The skeleton per app: the frame every business feature lives in (kitlib/skeleton.py).

    skeleton.py status                          apps and kinds, the decision, each app's
                                                items, feature and screen map, the next step;
                                                FEAT-000 and skeletons reserved but not yet
                                                accepted (`foundation_pending`, `ask`)
    skeleton.py questions                       the owner's questions, in batches of five
    skeleton.py set --yes | --later | --no      the decision (with the foundation's)
    skeleton.py set --app LAYER [--kind K] [--items a,b,...]
    skeleton.py reserve                         the accept-split command that reserves one
                                                feature per app in the group `foundation`
    skeleton.py draft --app LAYER --feat FEAT-NNN
                                                write the feature; a UI app gets its screen map
    skeleton.py screens-check FEAT-NNN          the screen map is whole and reachable
    skeleton.py map-check --dir PATH            the change map in docs/architecture.md of each
                                                app: every row is whole and names paths that
                                                exist; `hints` lists shared parts without a row

Common: --cwd <project> [--scope S]. Answers are saved in stack.yaml under `skeleton:`.
Exit codes: 0 done, 1 problems found (screens-check, map-check), 2 usage or data error.
"""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

from kitlib import (  # noqa: E402
    changemap,
    foundation,
    frontmatter,
    fsio,
    ids,
    labels,
    live,
    paths,
    repopaths,
    skeleton,
    stack,
    workspace,
)


def _splice(text: str, sections: dict[str, str]) -> str:
    import re

    for name, body in sections.items():
        pattern = re.compile(rf"(^## {re.escape(name)}\n)(.*?)(?=^## |\Z)", re.M | re.S)
        if not pattern.search(text):
            raise ValueError(f"feature has no '## {name}' section")
        text = pattern.sub(lambda m, b=body: m.group(1) + "\n" + b.strip() + "\n\n", text, 1)
    return foundation.drop_empty_decisions(text)


def _create_feature(base: Path, scope: str, feat: str, title: str) -> None:
    if paths.feature_doc(base, feat).is_file():
        return
    spec = importlib.util.spec_from_file_location(
        "sw_new_feature", foundation._new_feature_script(_here)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.create(
        base, scope, title, template=module.default_template(), group=skeleton.GROUP, reserved=feat
    )


def _design_step(design: dict) -> str:
    """What to do before a UI skeleton is drafted from mockups that have no component files."""
    if not design.get("pictures") or design.get("components"):
        return ""
    if design.get("skill"):
        # A named skill draws the shared components; nobody writes them by hand.
        return (
            f"have {design['skill']} draw the project design set and its shared components "
            "(design_handoff.py brief --mode system, then result and confirm), then draft "
            "again so the skeleton builds them"
        )
    return (
        "document the parts the mockups repeat (app bar, navigation, page header, buttons, "
        "fields, cards, lists or tables, dialogs, notices, empty and error states) with "
        "foundation.py design-new --component <name>, run foundation.py design-check, then "
        "draft again so the skeleton builds them"
    )


def _status(base: Path, data: dict, design: dict | None = None) -> dict:
    profile = data
    block = skeleton.saved(data)
    built = skeleton.features(base)
    have = skeleton.reserved(base)
    apps = {}
    for layer, kind in skeleton.apps(profile).items():
        entry = (block.get("apps") or {}).get(layer, {})
        feat = entry.get("feature") or have.get(layer)
        row = {
            "kind": entry.get("kind") or kind,
            "items": entry.get("items") or [],
            "feature": feat,
            "feature_status": (built.get(feat) or {}).get("status") if feat else None,
        }
        if feat and row["kind"] in skeleton.UI_KINDS and paths.feature_doc(base, feat).is_file():
            screen_map = paths.feature_doc(base, feat).parent / skeleton.SCREEN_MAP
            row["screen_map"] = (
                skeleton.check_screen_map(
                    screen_map, [m["name"] for m in labels.milestones(base)] or None
                )
                or "ok"
            )
        apps[layer] = row
    decision = skeleton.decision(data)
    if not apps:
        step = "no app layer in the stack: lock the stack first (stack.py)"
    elif decision == "unanswered":
        step = "ask: skeleton.py questions, then set"
    elif decision == "yes" and skeleton.reserve_items(data, base):
        step = (
            "reserve now, with the foundation and before any business split: skeleton.py "
            "reserve, then run the command it prints"
        )
    elif decision == "yes":
        waiting = [k for k, r in apps.items() if not r["feature_status"]]
        ui = [k for k in waiting if apps[k]["kind"] in skeleton.UI_KINDS]
        other = [k for k in waiting if k not in ui]
        step = (
            "; ".join(
                part
                for part in (
                    f"draft now: {', '.join(other)} (skeleton.py draft --app <layer>)"
                    if other
                    else "",
                    f"draft after the first product split, when the screens are agreed: "
                    f"{', '.join(ui)}"
                    if ui
                    else "",
                )
                if part
            )
            or "review each app's skeleton (sw-craft)"
        )
    else:
        step = f"nothing: the skeleton is {decision}"
    out = {"decision": decision, "apps": apps, "next": step}
    pending = skeleton.foundation_pending(base)
    if pending:
        # A question, never a gate: business features go on whatever the answer.
        names = ", ".join(p["feature"] for p in pending)
        out["foundation_pending"] = pending
        out["ask"] = (
            f"{names} {'is' if len(pending) == 1 else 'are'} reserved but not written and "
            "accepted yet: write them now, or leave them for later? Business features go on "
            "either way."
        )
    if design is not None and any(r["kind"] in skeleton.UI_KINDS for r in apps.values()):
        out["design"] = {
            k: design[k] for k in ("design_md", "tokens", "components", "screens", "mockups")
        }
        before = _design_step(design)
        if before and decision == "yes":
            out["next"] = f"{before}; {step}"
    return out


def _map_check(folder: Path, tooling: dict) -> dict:
    """The change map of every app of a repository against its code."""
    apps = [foundation.layer_folder(tooling, k) for k in foundation.sub_projects(tooling)]
    repo = repopaths.Repo(folder)
    out: dict = {"dir": str(folder), "maps": [], "problems": [], "hints": []}
    for at in dict.fromkeys(apps or ["."]):
        home = "" if at == "." else f"{at}/"
        body = changemap.section(changemap.read(folder / at))
        if body is not None:
            out["maps"].append(f"{home}{changemap.FILE}")
        out["problems"] += [f"{home}{p}" for p in changemap.problems(repo, folder / at)]
        out["hints"] += [f"{home}{h}" for h in changemap.hints(repo, folder / at)]
    return out


@live.fresh_after
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=[
            "status",
            "questions",
            "set",
            "reserve",
            "draft",
            "screens-check",
            "map-check",
        ],
    )
    parser.add_argument("feat_arg", nargs="?", help="screens-check: FEAT-NNN")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--yes", action="store_true", help="one skeleton per app")
    choice.add_argument("--later", action="store_true", help="decide later (asked again)")
    choice.add_argument("--no", action="store_true", help="no skeleton in this scope")
    parser.add_argument("--app", help="the app's stack layer: frontend, mobile or backend")
    parser.add_argument("--kind", choices=list(skeleton.KINDS))
    parser.add_argument("--items", help="comma-separated item keys (see questions)")
    parser.add_argument("--feat", help="draft: the reserved feature")
    parser.add_argument("--dir", help="map-check: the repository")
    a = parser.parse_args(argv)
    try:
        cwd = Path(a.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run the sw-start setup first")
        scope = workspace.resolve(root, a.scope, a.feat or a.feat_arg, cwd, False)
        base = workspace.scope_dir(root, scope)
        path = stack.path_for(root, scope)
        data = stack.load(path) or stack.empty()
        design = skeleton.design_of(base, [root], data.get("tooling"))
        if a.command == "status":
            print(json.dumps(_status(base, data, design), indent=2))
            return 0
        if a.command == "questions":
            print(json.dumps(skeleton.questions(data, data, design), indent=2))
            return 0
        if a.command == "set":
            value = "yes" if a.yes else "deferred" if a.later else "declined" if a.no else None
            if not (value or a.app):
                raise ValueError("set needs --yes, --later, --no, or --app with --kind/--items")
            items = [i.strip() for i in a.items.split(",") if i.strip()] if a.items else None
            block = skeleton.set_answers(data, data, value, a.app, a.kind, items, None, design)
            stack.save(path, data)
            print(json.dumps({"saved": str(path.relative_to(root)), "skeleton": block}, indent=2))
            return 0
        if a.command == "reserve":
            if skeleton.decision(data) != "yes":
                raise ValueError("the skeleton is not decided yes: skeleton.py set --yes first")
            items = skeleton.reserve_items(data, base)
            if not items:
                print(json.dumps({"reserve": [], "why": "every app has its feature"}, indent=2))
                return 0
            command = (
                f"record.py accept-split --group {skeleton.GROUP} "
                + " ".join(f"--item '{i}'" for i in items)
                + f" --by human --cwd {base} --dry-run"
            )
            print(json.dumps({"reserve": items, "run": command}, indent=2))
            return 0
        if a.command == "draft":
            if not a.app:
                raise ValueError("draft needs --app LAYER (and --feat FEAT-NNN when not reserved)")
            feat = (a.feat or skeleton.reserved(base).get(a.app) or "").split(":")[-1]
            if not feat:
                raise ValueError(f"no skeleton feature for {a.app}: skeleton.py reserve first")
            block = skeleton.set_answers(data, data, None, a.app, None, None, feat, design)
            entry = block["apps"][a.app]
            if not entry.get("items"):
                entry["items"] = skeleton.core_items(entry["kind"], design)
            kind = entry["kind"]
            added = skeleton.design_additions(entry, design)
            title = f"{skeleton.KINDS[kind]['title']} ({a.app})"
            _create_feature(base, scope, feat, title)
            feature_doc = paths.feature_doc(base, feat)
            if paths.group_of(base, feat) != skeleton.GROUP:
                raise ValueError(
                    f"{feat} is not in group {skeleton.GROUP}: reserve it with skeleton.py "
                    f"reserve, or move it (record.py regroup {feat} --group {skeleton.GROUP})"
                )
            written = []
            screens = None
            if kind in skeleton.UI_KINDS:
                screen_map = feature_doc.parent / skeleton.SCREEN_MAP
                if not screen_map.is_file():
                    fsio.atomic_write(screen_map, skeleton.screen_map_template(kind))
                    written.append(skeleton.SCREEN_MAP)
                rows = skeleton.read_screen_map(screen_map)
                screens = [r for r in rows if "<" not in r.get("Screen", "<")]
            e2e = foundation.e2e_of(data.get("tooling"))
            text = _splice(
                feature_doc.read_text(encoding="utf-8"),
                skeleton.feature_sections(
                    a.app,
                    entry,
                    feat,
                    screens,
                    e2e,
                    ids.FOUNDATION_FEAT
                    if paths.feature_doc(base, ids.FOUNDATION_FEAT).is_file()
                    else None,
                    design,
                    (data.get("tooling") or {}).get("ai_workflow", "none") != "none",
                ),
            )
            meta = {"kind": "skeleton", "app": a.app, "app_kind": kind}
            if kind in skeleton.UI_KINDS and design["mockups"]:
                meta["assets"] = design["mockups"]
            text = frontmatter.update(text, meta)
            fsio.atomic_write(feature_doc, text)
            stack.save(path, data)
            print(
                json.dumps(
                    {
                        "feature": feature_doc.relative_to(base).as_posix(),
                        "files": [
                            (feature_doc.parent / w).relative_to(base).as_posix() for w in written
                        ],
                        "added": added,
                        "next": (
                            f"fill {skeleton.SCREEN_MAP} from the brief and the mockups, run "
                            f"skeleton.py screens-check {feat}, then draft again so the feature "
                            "lists the screens"
                            if screens is not None and not screens
                            else (kind in skeleton.UI_KINDS and _design_step(design))
                            or "review it with the owner (sw-craft review)"
                        ),
                    },
                    indent=2,
                )
            )
            return 0
        if a.command == "map-check":
            if not a.dir:
                raise ValueError("map-check needs --dir PATH, the repository")
            out = _map_check(Path(a.dir).resolve(), data.get("tooling") or {})
            print(json.dumps(out, indent=2, ensure_ascii=False))
            return 1 if out["problems"] else 0
        # screens-check
        feat = (a.feat_arg or a.feat or "").split(":")[-1]
        if not feat:
            raise ValueError("screens-check needs FEAT-NNN")
        problems = skeleton.check_screen_map(
            paths.feature_doc(base, feat).parent / skeleton.SCREEN_MAP,
            [m["name"] for m in labels.milestones(base)] or None,
        )
        print(json.dumps({"feature": feat, "problems": problems}, indent=2))
        return 1 if problems else 0
    except (ValueError, OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
