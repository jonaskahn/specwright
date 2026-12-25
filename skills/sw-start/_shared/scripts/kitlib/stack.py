"""Technology stack profile: detect it from the code, lock it, and check tasks against it.

The profile lives in ``stack.yaml`` beside a project's ``project.yaml``; a program may keep one
at its root, inherited by every project (a project layer replaces the program layer of the same
name). Features never name technology (sw-craft's leakage rule); the stack binds plans, tasks
and the prompts given to implementing agents.

A locked profile carries ``locked.hash``, the hash of its content. Locking needs that hash back
as confirmation, so a yes is bound to the exact profile shown. Any later change unlocks it and
is logged in ``history`` with a reason.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from kitlib import fsio, miniyaml, workspace

FILE = "stack.yaml"
SCHEMA_VERSION = 1
CODE_LAYERS = ("backend", "frontend", "mobile", "data", "devops")
# Crates that make a Rust program a user interface, and the ones that make it a web service.
RUST_UI = ("gpui", "tauri", "egui", "eframe", "iced", "dioxus", "slint", "leptos", "yew")
RUST_WEB = ("axum", "actix-web", "rocket", "warp", "tonic", "poem")
# `with`: the other frameworks and libraries of the layer, each with its own version.
LAYER_KEYS = (
    "language",
    "version",
    "framework",
    "framework_version",
    "with",
    "build",
    "test",
    "notes",
)

# Libraries a build file may name: dependency -> (name, the side of the app that uses it).
# What each one means for the product's rules is in kitlib/stacknames.py.
NPM = {
    "tailwindcss": ("tailwind", "ui"),
    "styled-components": ("styled-components", "ui"),
    "@tanstack/react-query": ("tanstack-query", "ui"),
    "@tanstack/vue-query": ("tanstack-query", "ui"),
    "@reduxjs/toolkit": ("redux", "ui"),
    "zustand": ("zustand", "ui"),
    "pinia": ("pinia", "ui"),
    "@prisma/client": ("prisma", "data"),
    "prisma": ("prisma", "data"),
    "drizzle-orm": ("drizzle", "data"),
    "typeorm": ("typeorm", "data"),
    "mongoose": ("mongoose", "data"),
    "graphql": ("graphql", "data"),
    "@trpc/server": ("trpc", "data"),
    "zod": ("zod", "data"),
    "date-fns": ("date-fns", "data"),
    "pino": ("pino", "data"),
}
PYTHON = ("sqlalchemy", "pydantic", "celery", "pandas", "alembic", "httpx", "structlog")
RUST_LIBS = ("sqlx", "diesel", "tokio", "serde")
GO_LIBS = {"gorm.io/gorm": "gorm", "github.com/jmoiron/sqlx": "sqlx"}
DART_LIBS = {"flutter_riverpod": "riverpod", "flutter_bloc": "bloc", "drift": "drift"}
NODE_UI = ("next", "nuxt", "@angular/core", "react", "vue", "svelte")

# Known technologies: name -> (layer, aliases). Used to detect stray technology in tasks.
CATALOG: dict[str, tuple[str, tuple[str, ...]]] = {
    "java": ("backend", ()),
    "kotlin": ("backend", ()),
    "spring-boot": ("backend", ("spring boot", "springboot")),
    "quarkus": ("backend", ()),
    "micronaut": ("backend", ()),
    "node": ("backend", ("node.js", "nodejs")),
    "express": ("backend", ("express.js", "expressjs")),
    "nestjs": ("backend", ("nest.js",)),
    "fastify": ("backend", ()),
    "python": ("backend", ()),
    "django": ("backend", ()),
    "fastapi": ("backend", ()),
    "flask": ("backend", ()),
    "go": ("backend", ("golang",)),
    "gin": ("backend", ()),
    "dotnet": ("backend", (".net", "asp.net", "c#")),
    "ruby": ("backend", ()),
    "rails": ("backend", ("ruby on rails",)),
    "php": ("backend", ()),
    "laravel": ("backend", ()),
    "rust": ("backend", ()),
    "react": ("frontend", ("reactjs", "react.js")),
    "next": ("frontend", ("next.js", "nextjs")),
    "vue": ("frontend", ("vue.js", "vuejs")),
    "nuxt": ("frontend", ()),
    "angular": ("frontend", ()),
    "svelte": ("frontend", ("sveltekit",)),
    "typescript": ("frontend", ()),
    "tailwind": ("frontend", ("tailwindcss",)),
    "flutter": ("mobile", ()),
    "react-native": ("mobile", ("react native",)),
    "swift": ("mobile", ("swiftui",)),
    "postgres": ("data", ("postgresql",)),
    "mysql": ("data", ("mariadb",)),
    "mongodb": ("data", ("mongo",)),
    "redis": ("data", ()),
    "elasticsearch": ("data", ("opensearch",)),
    "kafka": ("data", ()),
    "rabbitmq": ("data", ()),
    "sqlite": ("data", ()),
    "docker": ("devops", ()),
    "kubernetes": ("devops", ("k8s",)),
    "terraform": ("devops", ()),
    "github-actions": ("devops", ("github actions",)),
    "gitlab-ci": ("devops", ("gitlab ci",)),
    "aws": ("devops", ()),
    "gcp": ("devops", ("google cloud",)),
    "azure": ("devops", ()),
}


class StackError(ValueError):
    """The request is invalid or would bypass the lock."""


def _today() -> str:
    return datetime.date.today().isoformat()


def path_for(root: Path, scope: str | None) -> Path:
    return (workspace.scope_dir(root, scope) if scope else root) / FILE


def empty() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "proposed",
        "layers": {},
        "libraries": {"allowed": [], "forbidden": [], "needs_approval": []},
        "conventions": [],
        "history": [],
        # `tooling` is the part of the stack a project declares without a build file: ci,
        # hooks, per-layer build/format/lint/test commands. `effective()` carries it, so a plan
        # naming it is not reported as a stray technology.
        "tooling": {},
    }


def load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    data = miniyaml.loads(path.read_text(encoding="utf-8"))
    base = empty()
    base.update(data)
    return base


def save(path: Path, data: dict[str, Any]) -> None:
    fsio.atomic_write(path, miniyaml.dumps(data))


def content_hash(data: dict[str, Any]) -> str:
    body = {k: data.get(k) for k in ("layers", "libraries", "conventions")}
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()[:12]


def effective(root: Path, scope: str | None) -> dict[str, Any] | None:
    """Program profile merged with the project profile; None when neither exists."""
    program = load(root / FILE) if scope and workspace.mode_of(root) == "program" else None
    project = load(path_for(root, scope))
    if program is None and project is None:
        return None
    merged = empty()
    for part in (program, project):
        if not part:
            continue
        merged["layers"].update(part.get("layers") or {})
        for key in ("allowed", "forbidden", "needs_approval"):
            merged["libraries"][key] = sorted(
                set(merged["libraries"][key]) | set((part.get("libraries") or {}).get(key) or [])
            )
        merged["conventions"] += [c for c in part.get("conventions") or [] if c]
        merged["tooling"].update(part.get("tooling") or {})
    owner = project or program
    merged["status"] = owner.get("status", "proposed")
    merged["locked"] = owner.get("locked")
    merged["source"] = "project" if project else "program"
    if program and project:
        merged["source"] = "program+project"
        # A project lock only counts when the program part it inherits is locked too.
        if program.get("status") != "locked":
            merged["status"] = "proposed"
    return merged


# ---- detection ---------------------------------------------------------------------------------


def _line_of(text: str, needle: str) -> int:
    for number, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return number
    return 1


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _major(version: str) -> str:
    m = re.search(r"\d+(\.\d+)?", version or "")
    return m.group(0) if m else ""


def _wanted(text: str, name: str) -> str:
    """The version a build file asks of `name` on the line that names it, major and minor."""
    found = re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])([^\n,;]*)", text)
    return _major(found.group(1)) if found else ""


def detect(code: Path) -> dict[str, Any]:
    """Proposed layers with evidence (file:line), read from build and config files only."""
    layers: dict[str, dict[str, Any]] = {}
    seen_data: list[str] = []
    node_pin = ""

    def put(layer: str, evidence: str, extras: Any = (), **values: str) -> None:
        entry = layers.setdefault(layer, {"evidence": []})
        have = [str(x).split(" ")[0] for x in entry.get("with") or []]
        for lib, lib_version in extras:
            if lib not in (*have, entry.get("framework"), values.get("framework")):
                have.append(lib)
                entry.setdefault("with", []).append(f"{lib} {lib_version}".strip())
        for k, v in values.items():
            if v and not entry.get(k):
                entry[k] = v
        if evidence not in entry["evidence"]:
            entry["evidence"].append(evidence)

    def rel(p: Path) -> str:
        return p.relative_to(code).as_posix()

    skip = {"node_modules", ".git", ".venv", "venv", "dist", "build", "target", ".specwright"}
    files = [
        p
        for p in sorted(code.rglob("*"))
        if p.is_file()
        and not any(part in skip for part in p.relative_to(code).parts)
        and len(p.relative_to(code).parts) <= 4
    ]
    for p in files:
        name, text = p.name, None
        if name == "pom.xml":
            text = _read(p)
            java = re.search(r"<(?:java\.version|maven\.compiler\.release)>([^<]+)<", text)
            boot = re.search(
                r"<artifactId>spring-boot-starter-parent</artifactId>\s*<version>([^<]+)<", text
            )
            put(
                "backend",
                f"{rel(p)}:{_line_of(text, java.group(0) if java else '<project')}",
                language="java",
                version=java.group(1).strip() if java else "",
                framework="spring-boot" if "spring-boot" in text else "",
                framework_version=_major(boot.group(1)) if boot else "",
                build="maven",
                test="mvn test",
            )
        elif name in ("build.gradle", "build.gradle.kts"):
            text = _read(p)
            boot = re.search(
                r"org\.springframework\.boot['\"]?\)?\s*version\s*['\"]([^'\"]+)", text
            )
            java = re.search(
                r"(?:JavaLanguageVersion\.of\(|sourceCompatibility\s*=\s*['\"]?(?:JavaVersion\.VERSION_)?)(\d+)",
                text,
            )
            put(
                "backend",
                f"{rel(p)}:1",
                language="kotlin" if name.endswith(".kts") and "kotlin(" in text else "java",
                version=java.group(1) if java else "",
                framework="spring-boot" if "springframework.boot" in text else "",
                framework_version=_major(boot.group(1)) if boot else "",
                build="gradle",
                test="./gradlew test",
            )
        elif name == "package.json":
            text = _read(p)
            try:
                pkg = json.loads(text)
            except ValueError:
                continue
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            node = _major((pkg.get("engines") or {}).get("node", ""))
            test = "npm test" if (pkg.get("scripts") or {}).get("test") else ""
            if "typescript" in deps:
                # Node only runs TypeScript: its version is a note, never the language's.
                tongue = {
                    "language": "typescript",
                    "version": _major(deps["typescript"]),
                    "notes": f"node {node}" if node else "",
                }
            else:
                tongue = {"language": "javascript", "version": node}
            back = next((f for f in ("@nestjs/core", "express", "fastify", "koa") if f in deps), "")
            # React inside React Native is part of the mobile app, not an app of its own.
            native = "react-native" in deps
            fronts = [f for f in NODE_UI if f in deps and not (native and f == "react")]
            front = fronts[0] if fronts else ""
            # React Router and Remix decide the folders only as a framework, with their dev tool.
            whole = next((d for d in ("@react-router/dev", "@remix-run/dev") if d in deps), "")
            if front == "react" and whole:
                front = whole
            libs: dict[str, list[tuple[str, str]]] = {"ui": [], "data": []}
            for dep, (lib, side) in NPM.items():
                found_lib = (lib, _major(deps.get(dep, "")))
                if dep in deps and all(lib != seen for seen, _ in libs[side]):
                    libs[side].append(found_lib)
            if front:
                fw = {
                    "@angular/core": "angular",
                    "@react-router/dev": "react-router",
                    "@remix-run/dev": "remix",
                }.get(front, front)
                # React inside Next.js is part of it; Vue beside Next.js is a second framework.
                others = [
                    ({"@angular/core": "angular"}.get(f, f), _major(deps[f]))
                    for f in fronts[0 if whole else 1 :]
                    if f not in IMPLIES.get(fw, set())
                ]
                put(
                    "frontend",
                    f"{rel(p)}:{_line_of(text, chr(34) + front + chr(34))}",
                    **tongue,
                    framework=fw,
                    framework_version=_major(deps[front]),
                    build="npm",
                    test=test,
                    extras=[*others, *libs["ui"], *(libs["data"] if not back else [])],
                )
            if native:
                # Expo decides the folders when it routes by file.
                app = "expo" if "expo" in deps and "expo-router" in deps else "react-native"
                put(
                    "mobile",
                    f"{rel(p)}:{_line_of(text, chr(34) + app + chr(34))}",
                    **tongue,
                    framework=app,
                    framework_version=_major(deps[app]),
                    build="npm",
                    test=test,
                    extras=[
                        *(libs["ui"] if not front else []),
                        *(libs["data"] if not back else []),
                    ],
                )
            if back:
                fw = {"@nestjs/core": "nestjs"}.get(back, back)
                put(
                    "backend",
                    f"{rel(p)}:{_line_of(text, chr(34) + back + chr(34))}",
                    **tongue,
                    framework=fw,
                    framework_version=_major(deps[back]),
                    build="npm",
                    test=test,
                    extras=libs["data"],
                )
        elif name in (".nvmrc", ".node-version"):
            v = _major(_read(p).strip())
            if v:
                node_pin = v
        elif name in ("pyproject.toml", "requirements.txt", "setup.cfg"):
            text = _read(p).lower()
            fws = [f for f in ("fastapi", "django", "flask") if re.search(rf"\b{f}\b", text)]
            fw = fws[0] if fws else ""
            py = re.search(r"requires-python\s*=\s*['\"][^0-9]*([0-9.]+)", text)
            put(
                "backend",
                f"{rel(p)}:{_line_of(text, fw) if fw else 1}",
                language="python",
                version=_major(py.group(1)) if py else "",
                framework=fw,
                build="pip"
                if name == "requirements.txt"
                else ("poetry" if "[tool.poetry" in text else "pip"),
                test="pytest" if "pytest" in text else "",
                framework_version=_wanted(text, fw) if fw else "",
                extras=[
                    (lib, _wanted(text, lib))
                    for lib in (*fws[1:], *PYTHON)
                    if re.search(rf"(?<![\w-]){lib}(?![\w-])", text)
                ],
            )
        elif name == "Cargo.toml":
            text = _read(p)
            pin = ""
            for pin_file in ("rust-toolchain.toml", "rust-toolchain"):
                found = re.search(
                    r"channel\s*=\s*\"([^\"]+)\"|^([0-9][0-9.]*)\s*$", _read(code / pin_file), re.M
                )
                if found:
                    pin = found.group(1) or found.group(2)
                    break
            if not pin:
                msrv = re.search(r"^rust-version\s*=\s*\"([0-9.]+)\"", text, re.M)
                pin = msrv.group(1) if msrv else ""
            ui = next((c for c in RUST_UI if re.search(rf"^{re.escape(c)}\b", text, re.M)), "")
            web = next((c for c in RUST_WEB if re.search(rf"^{re.escape(c)}\b", text, re.M)), "")
            if ui or web or "[package]" in text or "[workspace]" in text:
                put(
                    "frontend" if ui else "backend",
                    f"{rel(p)}:{_line_of(text, ui or web) if (ui or web) else 1}",
                    language="rust",
                    version=pin,
                    framework=ui or web,
                    build="cargo",
                    test="cargo test",
                    extras=[
                        (lib, _wanted(text, lib))
                        for lib in RUST_LIBS
                        if re.search(rf"^{lib}\b", text, re.M)
                    ],
                )
        elif name == "Gemfile":
            text = _read(p)
            ruby = re.search(r"^ruby\s+['\"]([0-9.]+)", text, re.M) or re.search(
                r"([0-9][0-9.]+)", _read(code / ".ruby-version")
            )
            rails = re.search(r"gem\s+['\"]rails['\"]", text)
            put(
                "backend",
                f"{rel(p)}:{_line_of(text, 'rails') if rails else 1}",
                language="ruby",
                version=ruby.group(1) if ruby else "",
                framework="rails" if rails else "",
                build="bundler",
                test="rspec" if "rspec" in text else "",
            )
        elif name == "composer.json":
            text = _read(p)
            php = re.search(r'"php"\s*:\s*"[^0-9"]*([0-9.]+)', text)
            fw = (
                "laravel"
                if "laravel/framework" in text
                else ("symfony" if "symfony/" in text else "")
            )
            put(
                "backend",
                f"{rel(p)}:{_line_of(text, fw) if fw else 1}",
                language="php",
                version=php.group(1) if php else "",
                framework=fw,
                build="composer",
                test="phpunit" if "phpunit" in text else "",
            )
        elif name == "go.mod":
            text = _read(p)
            go = re.search(r"^go\s+([0-9.]+)", text, re.M)
            fw = "gin" if "gin-gonic/gin" in text else ""
            put(
                "backend",
                f"{rel(p)}:1",
                language="go",
                version=go.group(1) if go else "",
                framework=fw,
                build="go",
                test="go test ./...",
                extras=[(lib, _wanted(text, dep)) for dep, lib in GO_LIBS.items() if dep in text],
            )
        elif name == "pubspec.yaml":
            text = _read(p)
            if "flutter" in text:
                sdk = re.search(r"sdk:\s*['\"]?[>=^]*\s*([0-9.]+)", text)
                put(
                    "mobile",
                    f"{rel(p)}:{_line_of(text, 'flutter')}",
                    language="dart",
                    version=_major(sdk.group(1)) if sdk else "",
                    framework="flutter",
                    build="flutter",
                    test="flutter test",
                    extras=[
                        (lib, _wanted(text, dep))
                        for dep, lib in DART_LIBS.items()
                        if re.search(rf"^\s+{dep}:", text, re.M)
                    ],
                )
        elif name.endswith(".csproj"):
            text = _read(p)
            tf = re.search(r"<TargetFramework>net([0-9.]+)<", text)
            put(
                "backend",
                f"{rel(p)}:1",
                language="csharp",
                version=tf.group(1) if tf else "",
                framework="aspnet" if "Microsoft.NET.Sdk.Web" in text else "",
                build="dotnet",
                test="dotnet test",
            )
        elif name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            text = _read(p).lower()
            for img, tech in (
                ("postgres", "postgres"),
                ("mysql", "mysql"),
                ("mariadb", "mysql"),
                ("mongo", "mongodb"),
                ("redis", "redis"),
                ("kafka", "kafka"),
                ("rabbitmq", "rabbitmq"),
                ("elasticsearch", "elasticsearch"),
            ):
                if (
                    f"image: {img}" in text or f'image: "{img}' in text or f"/{img}:" in text
                ) and tech not in seen_data:
                    seen_data.append(tech)
                    put("data", f"{rel(p)}:{_line_of(text, img)}")
            put("devops", f"{rel(p)}:1", framework="docker")
        elif name == "Dockerfile":
            put("devops", f"{rel(p)}:1", framework="docker")
        elif name.endswith(".tf"):
            put("devops", f"{rel(p)}:1", build="terraform")
        elif p.parent.name == "workflows" and p.parent.parent.name == ".github":
            put("devops", f"{rel(p)}:1", notes="github-actions")
    if seen_data:
        layers["data"]["framework"] = ", ".join(seen_data)
    for entry in layers.values() if node_pin else ():
        # `.nvmrc` sorts before package.json, so the pin is given out once every file is read.
        if entry.get("language") == "javascript" and not entry.get("version"):
            entry["version"] = node_pin
        elif entry.get("language") == "typescript" and not entry.get("notes"):
            entry["notes"] = f"node {node_pin}"
    return layers


# ---- edits ------------------------------------------------------------------------------------


def _unlock(data: dict[str, Any], change: str, reason: str | None) -> None:
    if data.get("status") == "locked":
        if not reason:
            raise StackError("the stack is locked; pass --reason to change it (it unlocks)")
        data["status"] = "proposed"
        data.pop("locked", None)
    data.setdefault("history", []).append(
        {"date": _today(), "change": change, "reason": reason or "initial profile"}
    )


def apply_detected(data: dict[str, Any], detected: dict[str, Any], reason: str | None) -> None:
    _unlock(data, "detected layers: " + ", ".join(sorted(detected)), reason)
    for layer, values in detected.items():
        current = data["layers"].setdefault(layer, {})
        for k, v in values.items():
            if v and not current.get(k):
                current[k] = v


def set_value(data: dict[str, Any], key: str, value: str, reason: str | None) -> None:
    layer, _, field = key.partition(".")
    if layer not in CODE_LAYERS + ("qa", "design", "docs") or field not in LAYER_KEYS:
        raise StackError(f"key must be <layer>.<field>; fields: {', '.join(LAYER_KEYS)}")
    _unlock(data, f"{key} = {value}", reason)
    stored = [v.strip() for v in value.split(",") if v.strip()] if field == "with" else value
    data["layers"].setdefault(layer, {})[field] = stored


def set_library(data: dict[str, Any], kind: str, name: str, reason: str | None) -> None:
    _unlock(data, f"{kind} += {name}", reason)
    libs = data["libraries"]
    for k in ("allowed", "forbidden", "needs_approval"):
        libs[k] = [x for x in libs.get(k) or [] if x != name]
    libs[kind] = sorted({*libs.get(kind, []), name})


def add_convention(data: dict[str, Any], text: str, reason: str | None) -> None:
    _unlock(data, "convention added", reason)
    data["conventions"].append(text)


def lock(data: dict[str, Any], confirm: str | None) -> dict[str, Any]:
    """Preview (no confirm) or lock; confirm must equal the content hash just shown."""
    digest = content_hash(data)
    missing = [
        layer
        for layer, v in data["layers"].items()
        if layer in CODE_LAYERS and not v.get("framework") and not v.get("language")
    ]
    if not data["layers"]:
        raise StackError("no layers; run detect --write or set values first")
    if confirm is None:
        return {"applied": False, "hash": digest, "incomplete_layers": missing}
    if confirm != digest:
        raise StackError(f"confirmation {confirm} does not match the current profile {digest}")
    data["status"] = "locked"
    data["locked"] = {"hash": digest, "by": "owner (self)", "date": _today()}
    data.setdefault("history", []).append({"date": _today(), "change": "locked", "reason": digest})
    return {"applied": True, "hash": digest, "incomplete_layers": missing}


# ---- checks -----------------------------------------------------------------------------------


# Names that are also ordinary words match only in these exact, case-sensitive spellings.
AMBIGUOUS = {
    "go": ("Golang", "golang", "Go 1."),
    "next": ("Next.js", "NextJS", "nextjs"),
    "react": ("React", "ReactJS", "React.js"),
    "express": ("Express.js", "ExpressJS", "expressjs"),
    "node": ("Node.js", "NodeJS", "nodejs"),
    "swift": ("Swift", "SwiftUI"),
    "rust": ("Rust",),
    "gin": ("Gin",),
    "ruby": ("Ruby",),
    "flask": ("Flask",),
    "rails": ("Rails", "Ruby on Rails"),
    "vue": ("Vue", "Vue.js", "vuejs"),
    "angular": ("Angular",),
    "svelte": ("Svelte", "SvelteKit"),
}


# A framework brings its runtime and language with it.
IMPLIES = {
    "spring-boot": {"java"},
    "quarkus": {"java"},
    "micronaut": {"java"},
    "nestjs": {"node", "typescript"},
    "express": {"node"},
    "fastify": {"node"},
    "next": {"react", "node"},
    "nuxt": {"vue", "node"},
    "react-native": {"react", "node"},
    "expo": {"react-native", "react", "node"},
    "react-router": {"react", "node"},
    "remix": {"react", "node"},
    "django": {"python"},
    "fastapi": {"python"},
    "flask": {"python"},
    "gin": {"go"},
    "rails": {"ruby"},
    "laravel": {"php"},
}


def _mentions(text: str) -> set[str]:
    """Catalog technologies a free text names."""
    found = set()
    low = text.lower()
    for name, (_layer, aliases) in CATALOG.items():
        if name in AMBIGUOUS:
            if any(
                re.search(r"(?<![\w])" + re.escape(w) + r"(?![\w])", text) for w in AMBIGUOUS[name]
            ):
                found.add(name)
            continue
        for word in (name, *aliases):
            if re.search(r"(?<![\w.-])" + re.escape(word) + r"(?![\w-])", low):
                found.add(name)
                break
    return found


def _canon(value: str) -> set[str]:
    """Catalog names a profile value stands for ('react', 'Spring Boot', 'postgres, redis')."""
    out = set()
    for part in re.split(r"[,;/]| \+ ", value.lower()):
        part = part.strip()
        for name, (_layer, aliases) in CATALOG.items():
            if part == name or part in aliases:
                out.add(name)
    return out | _mentions(value)


def _profile_words(profile: dict[str, Any]) -> set[str]:
    words: set[str] = set()
    for values in (profile.get("layers") or {}).values():
        for key, v in values.items():
            if key == "evidence":
                continue
            for item in v if isinstance(v, list) else [v]:
                if isinstance(item, str):
                    words |= _canon(item)
    for lib in (profile.get("libraries") or {}).get("allowed") or []:
        words |= _canon(lib)
    # `tooling` names the stack a project really runs on (ci, hooks, ai_workflow, per-layer
    # build/format/lint/test). A plan that says `github-actions` is naming the locked
    # profile, so those values count as known, exactly like a layer value.
    # Facts about the app and folder names are words about it, not technology it uses.
    tooling = {
        k: v for k, v in (profile.get("tooling") or {}).items() if k not in ("facts", "tree")
    }
    for value in tooling.values():
        for item in value.values() if isinstance(value, dict) else [value]:
            for leaf in item if isinstance(item, list) else [item]:
                if isinstance(leaf, str):
                    words |= _canon(leaf)
    for name in list(words):
        words |= IMPLIES.get(name, set())
    return words


def check_tasks(
    profile: dict[str, Any] | None, blocks: dict, layer_of, plan_text: dict[str, str] | None = None
) -> list[str]:
    """Findings for one feature: technology outside the locked stack, or forbidden, named in a
    task or in its plan section (`plan_text`, task ID to section text)."""
    if profile is None:
        return ["no stack profile: run stack.py detect --write, review it, then lock it"]
    findings = []
    if profile.get("status") != "locked":
        findings.append("stack profile is not locked; lock it before implementation starts")
    known = _profile_words(profile)
    libs = profile.get("libraries") or {}
    for tid, block in blocks.items():
        text = " ".join([block.title, *block.fields.values(), (plan_text or {}).get(tid, "")])
        for tech in sorted(_mentions(text) - known):
            findings.append(f"{tid}: names {tech}, which is not in the locked stack")
        low = text.lower()
        for lib in libs.get("forbidden") or []:
            if lib.lower() in low:
                findings.append(f"{tid}: uses forbidden library {lib}")
        for lib in libs.get("needs_approval") or []:
            if lib.lower() in low:
                findings.append(f"{tid}: {lib} needs approval before use (stop and ask)")
    return findings


def layer_line(profile: dict[str, Any] | None, layer: str | None) -> str:
    """One `Stack:` value, e.g. 'java 21 · spring-boot 3.3 · maven · test: mvn test'."""
    if not profile or not layer:
        return ""
    v = (profile.get("layers") or {}).get(layer) or {}
    parts = [
        " ".join(x for x in (v.get("language"), v.get("version")) if x),
        " ".join(x for x in (v.get("framework"), v.get("framework_version")) if x),
        "with " + ", ".join(v["with"]) if v.get("with") else "",
        v.get("build", ""),
        f"test: {v['test']}" if v.get("test") else "",
    ]
    return " · ".join(p for p in parts if p)
