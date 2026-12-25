"""How the technologies of a stack are written for people, and what each one is used for.

`stack.yaml` keeps short lower-case names (`next`, `postgres`). The files written for the
product repository use the names their makers use (`Next.js`, `PostgreSQL`).
"""

from __future__ import annotations

import re
from typing import Any

NAMES = {
    "actix-web": "Actix Web",
    "alembic": "Alembic",
    "angular": "Angular",
    "aspnet": "ASP.NET Core",
    "astro": "Astro",
    "axum": "axum",
    "biome": "Biome",
    "bloc": "Bloc",
    "bundler": "Bundler",
    "c": "C",
    "cargo": "Cargo",
    "celery": "Celery",
    "checkstyle": "Checkstyle",
    "clippy": "Clippy",
    "cmake": "CMake",
    "composer": "Composer",
    "cpp": "C++",
    "csharp": "C#",
    "ctest": "CTest",
    "dart": "Dart",
    "detekt": "detekt",
    "diesel": "Diesel",
    "django": "Django",
    "dotnet": ".NET SDK",
    "drift": "Drift",
    "drizzle": "Drizzle",
    "echo": "Echo",
    "elasticsearch": "Elasticsearch",
    "errorprone": "Error Prone",
    "eslint": "ESLint",
    "expo": "Expo",
    "express": "Express",
    "fastapi": "FastAPI",
    "fastify": "Fastify",
    "fiber": "Fiber",
    "flask": "Flask",
    "flutter": "Flutter",
    "gin": "Gin",
    "go": "Go",
    "gorm": "GORM",
    "gradle": "Gradle",
    "graphql": "GraphQL",
    "hono": "Hono",
    "httpx": "HTTPX",
    "java": "Java",
    "javascript": "JavaScript",
    "jest": "Jest",
    "junit5": "JUnit 5",
    "kafka": "Kafka",
    "koa": "Koa",
    "kotlin": "Kotlin",
    "ktor": "Ktor",
    "laravel": "Laravel",
    "litestar": "Litestar",
    "maestro": "Maestro",
    "maven": "Maven",
    "mongodb": "MongoDB",
    "mongoose": "Mongoose",
    "mysql": "MySQL",
    "nestjs": "NestJS",
    "next": "Next.js",
    "nuxt": "Nuxt",
    "pandas": "pandas",
    "phoenix": "Phoenix",
    "php": "PHP",
    "php-cs-fixer": "PHP-CS-Fixer",
    "phpstan": "PHPStan",
    "phpunit": "PHPUnit",
    "pinia": "Pinia",
    "pino": "Pino",
    "playwright": "Playwright",
    "postgres": "PostgreSQL",
    "prettier": "Prettier",
    "prisma": "Prisma",
    "pydantic": "Pydantic",
    "python": "Python",
    "quarkus": "Quarkus",
    "rabbitmq": "RabbitMQ",
    "rails": "Rails",
    "react": "React",
    "react-native": "React Native",
    "react-router": "React Router",
    "redis": "Redis",
    "redux": "Redux Toolkit",
    "remix": "Remix",
    "riverpod": "Riverpod",
    "rocket": "Rocket",
    "rspec": "RSpec",
    "rubocop": "RuboCop",
    "ruby": "Ruby",
    "ruff": "Ruff",
    "ruff format": "Ruff",
    "rust": "Rust",
    "solid": "Solid",
    "spotbugs": "SpotBugs",
    "spotless": "Spotless",
    "spring-boot": "Spring Boot",
    "sqlalchemy": "SQLAlchemy",
    "sqlite": "SQLite",
    "svelte": "Svelte",
    "sveltekit": "SvelteKit",
    "swift": "Swift",
    "swiftlint": "SwiftLint",
    "swiftpm": "Swift Package Manager",
    "symfony": "Symfony",
    "tailwind": "Tailwind CSS",
    "tanstack-query": "TanStack Query",
    "testcontainers": "Testcontainers",
    "trpc": "tRPC",
    "typeorm": "TypeORM",
    "typescript": "TypeScript",
    "vapor": "Vapor",
    "vitest": "Vitest",
    "vue": "Vue",
    "xunit": "xUnit",
    "zod": "Zod",
    "zustand": "Zustand",
}
# Parts of a test preset that only measure coverage: the gate's own line says the number.
COVERAGE_TOOLS = re.compile(
    r"coverage|jacoco|kover|istanbul|pytest-cov|^cover$|llvm-cov|gcovr|simplecov|coverlet", re.I
)

# What a library means for the product's rules. `data`: it is in every query; `shape`: it decides
# how much of the code is written, so it may have rules of its own; a name that is in neither
# table and is no framework is small or hidden: at most one rule in another file.
LIBRARIES = {
    "bloc": "shape",
    "celery": "shape",
    "diesel": "data",
    "drift": "data",
    "drizzle": "data",
    "gorm": "data",
    "graphql": "shape",
    "mongoose": "data",
    "pandas": "shape",
    "pinia": "shape",
    "prisma": "data",
    "pydantic": "shape",
    "redux": "shape",
    "riverpod": "shape",
    "sqlalchemy": "data",
    "sqlx": "data",
    "styled-components": "shape",
    "tailwind": "shape",
    "tanstack-query": "shape",
    "trpc": "shape",
    "typeorm": "data",
}

# What a person or an agent is changing when a framework's own rules count.
CHANGES = {
    "bloc": "The state of a screen",
    "celery": "A background job",
    "graphql": "The API schema or a resolver",
    "pandas": "Code that works on tables of data",
    "pinia": "Shared state",
    "pydantic": "A model of data from outside",
    "redux": "Shared state",
    "riverpod": "The state of a screen",
    "styled-components": "The style of a component",
    "tailwind": "The style of a component",
    "tanstack-query": "Data that a screen loads",
    "trpc": "An API procedure",
    "angular": "A component or a service",
    "aspnet": "An endpoint, a service or a query",
    "astro": "A page or a component",
    "django": "A model, a view or a template",
    "express": "An endpoint or a middleware",
    "fastapi": "An endpoint or a dependency",
    "fastify": "An endpoint or a plugin",
    "flask": "An endpoint or a template",
    "expo": "A screen or a component",
    "flutter": "A widget or its state",
    "gin": "An endpoint or a middleware",
    "koa": "An endpoint or a middleware",
    "laravel": "A model, a controller or a view",
    "nestjs": "An endpoint, a module or a provider",
    "next": "A route, a component or an action",
    "nuxt": "A page, a component or a server route",
    "quarkus": "An endpoint, a service or a query",
    "rails": "A model, a controller or a view",
    "react": "A component or a hook",
    "react-native": "A screen or a component",
    "react-router": "A route or a component",
    "remix": "A route or a component",
    "spring-boot": "An endpoint, a service or a query",
    "svelte": "A component or a store",
    "sveltekit": "A route or a component",
    "symfony": "A controller, a service or a template",
    "vue": "A component or a composable",
}


def written(name: str) -> str:
    """`next` -> `Next.js`; a name the kit does not know stays as the owner wrote it."""
    return NAMES.get(str(name).strip().lower(), str(name).strip())


def role(name: str) -> str:
    """`framework`, `data`, `shape` or `small`."""
    key = str(name).strip().lower()
    return LIBRARIES.get(key) or ("framework" if key in CHANGES else "small")


def changed(name: str) -> str:
    if role(name) == "data":
        return "A query or the database schema"
    return CHANGES.get(str(name).strip().lower(), f"Code that uses {written(name)}")


def frameworks(values: dict[str, Any]) -> list[tuple[str, str]]:
    """The frameworks a stack layer names, each with its version (empty when not known). The
    version saved beside the layer belongs to the first one only."""
    out: list[tuple[str, str]] = []
    for part in re.split(r"\s*[,;+]\s*", str(values.get("framework") or "")):
        name, _, version = part.partition(" ")
        if version and not re.match(r"v?\d", version):
            name, version = part, ""
        if name and all(name.lower() != seen.lower() for seen, _ in out):
            own = version or ("" if out else str(values.get("framework_version") or ""))
            out.append((name, own))
    return out


def extras(values: dict[str, Any]) -> list[tuple[str, str]]:
    """The other frameworks and libraries of a layer (`with`), each with its own version."""
    out = []
    for item in values.get("with") or []:
        name, _, version = str(item).strip().rpartition(" ")
        out.append((name, version) if name and version[:1].isdigit() else (str(item).strip(), ""))
    return out


def _tools(value: Any) -> list[str]:
    """`eslint (typescript-eslint)` -> `ESLint`; `pytest + pytest-cov` -> `pytest`. A command of
    a tool already named (`go test`, `dart format`) adds nothing."""
    out = []
    for part in re.split(r"\s\+\s", str(value or "")):
        plain = re.sub(r"\s*\(.*?\)", "", part).strip()
        command = " " in plain and plain not in NAMES
        if plain and plain != "none" and not command and not COVERAGE_TOOLS.search(plain):
            out.append(written(plain))
    return out


def stack_words(profile: dict[str, Any] | None, tooling: dict[str, Any], tools: bool = True) -> str:
    """The stack of one app in one line: `TypeScript 5.9, Next.js 15, pnpm, Vitest, ESLint`.

    Without `tools`: the language and the frameworks only, for a table of projects."""
    layers = (profile or {}).get("layers") or {}
    words: list[str] = []

    def add(*items: str) -> None:
        words.extend(item for item in items if item and item not in words)

    entries = tooling.get("layers") or {}
    for layer, entry in entries.items():
        values = layers.get(layer) or entry
        lang = str(entry.get("language") or values.get("language") or "")
        version = str(values.get("version") or "")
        if lang == "javascript" and version:
            add(written(lang), f"Node.js {version}")
        else:
            add(f"{written(lang)} {version}".strip())
        add(*(f"{written(n)} {v}".strip() for n, v in frameworks(values) if n.lower() != lang))
    if not tools:
        return ", ".join(words)
    for layer, entry in entries.items():
        more = extras(layers.get(layer) or entry)
        add(*(f"{written(n)} {v}".strip() for n, v in more))
    if "backend" in entries or tooling.get("shape") == "single":
        add(*(f"{written(n)} {v}".strip() for n, v in frameworks(layers.get("data") or {})))
    for entry in entries.values():
        if entry.get("build") != entry.get("language"):
            add(written(entry.get("build") or ""))
        add(*_tools(entry.get("test")))
    e2e = tooling.get("e2e")
    add(*_tools(e2e.get("tool") if isinstance(e2e, dict) else e2e))
    for entry in entries.values():
        add(*_tools(entry.get("format")), *_tools(entry.get("lint")))
    return ", ".join(words)


def versioned(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> bool:
    return bool(re.search(r"\d", stack_words(profile, tooling, tools=False)))
