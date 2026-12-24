"""Comments the product's code may hold: only the ones a tool reads.

Names, types and small functions say what the code does, and a commit message says why it was
changed. A comment stays only when a linter, a formatter, a type checker or the build reads
it. The list is per language, because each tool has its own words. One rule, one place: it
stands in every language's conventions file, or in `AGENTS.md` when the owner wants no
conventions files.
"""

from __future__ import annotations

from typing import Any

RULE = "Write no comment. The only exception is one that a tool reads."

# language -> what a tool reads there. The second word names the tool that must be in the
# project's own tooling for the entry to count; empty means the language itself reads it.
READ_BY_A_TOOL: dict[str, tuple[tuple[str, str], ...]] = {
    "java": (
        ("`// spotless:off` and `// spotless:on`", "spotless"),
        ("`// CHECKSTYLE:OFF <reason>` and `// CHECKSTYLE:ON`", "checkstyle"),
    ),
    "kotlin": (("`// spotless:off` and `// spotless:on`", "spotless"),),
    "typescript": (
        ("`// eslint-disable-next-line <rule> -- <reason>`", "eslint"),
        ("`// prettier-ignore`", "prettier"),
        ("`// biome-ignore <rule>: <reason>`", "biome"),
        ("`// @ts-expect-error <reason>`, in tests only", ""),
    ),
    "javascript": (
        ("`// eslint-disable-next-line <rule> -- <reason>`", "eslint"),
        ("`// prettier-ignore`", "prettier"),
        ("`// biome-ignore <rule>: <reason>`", "biome"),
    ),
    "python": (
        ("`# noqa: <code>`", "ruff"),
        ("`# fmt: skip`", "ruff"),
        ("`# type: ignore[<code>]`", "mypy"),
        ("a `#!` first line", ""),
    ),
    "go": (
        ("`//nolint:<linter> // <reason>`", "golangci-lint"),
        ("`//go:build`, `//go:embed` and `//go:generate`", ""),
    ),
    "dart": (
        ("`// ignore: <rule>`", "analyze"),
        ("`// dart format off` and `// dart format on`", "dart format"),
    ),
    "rust": (
        ("`// SAFETY: <reason>` above an `unsafe` block, when that lint is on", "clippy"),
        ("`/// # Safety` on a public `unsafe fn`", "clippy"),
    ),
    "c": (
        ("`// NOLINTNEXTLINE(<check>)`", "clang-tidy"),
        ("`// clang-format off` and `// clang-format on`", "clang-format"),
    ),
    "php": (
        ("`// @phpstan-ignore <identifier> (<reason>)`", "phpstan"),
        ("a PHPDoc type that PHP cannot write, such as `@param list<int> $ids`", "phpstan"),
    ),
    "ruby": (
        ("`# rubocop:disable <cop> -- <reason>`", "rubocop"),
        ("`# frozen_string_literal: true`", ""),
    ),
    "swift": (
        ("`// swiftlint:disable:next <rule>`", "swiftlint"),
        ("`// swift-format-ignore`", "swift-format"),
        ("`// swift-tools-version:` in `Package.swift`", ""),
    ),
    # C# turns a rule off with `#pragma warning disable`, which is code and not a comment.
    "csharp": (),
}
# language -> (a comment a tool reads, a comment that only explains, the same said by a name).
EXAMPLES: dict[str, tuple[str, str, str]] = {
    "java": (
        "`// spotless:off` above a table of test data",
        "`// add the days to the refund window`",
        "`boolean isInsideRefundWindow(Order order, Instant now)`",
    ),
    "kotlin": (
        "`// spotless:off` above a table of test data",
        "`// add the days to the refund window`",
        "`fun isInsideRefundWindow(order: Order, now: Instant): Boolean`",
    ),
    "typescript": (
        "`// eslint-disable-next-line no-console -- CLI output`",
        "`// add the days to the refund window`",
        "`function isInsideRefundWindow(order: Order, now: Date): boolean`",
    ),
    "javascript": (
        "`// eslint-disable-next-line no-console -- CLI output`",
        "`// add the days to the refund window`",
        "`function isInsideRefundWindow(order, now)`",
    ),
    "python": (
        "`import app.models  # noqa: F401`",
        "`# add the days to the refund window`",
        "`def is_inside_refund_window(order: Order, now: datetime) -> bool:`",
    ),
    "go": (
        "`//nolint:gosec // the path comes from our own config`",
        "`// add the days to the refund window`",
        "`func insideRefundWindow(order Order, now time.Time) bool`",
    ),
    "dart": (
        "`// ignore: avoid_print`",
        "`// add the days to the refund window`",
        "`bool isInsideRefundWindow(Order order, DateTime now)`",
    ),
    "rust": (
        "`// SAFETY: the pointer comes from Box::into_raw above`",
        "`// add the days to the refund window`",
        "`fn is_inside_refund_window(order: &Order, now: OffsetDateTime) -> bool`",
    ),
    "c": (
        "`// NOLINTNEXTLINE(bugprone-easily-swappable-parameters)`",
        "`// add the days to the refund window`",
        "`bool is_inside_refund_window(const struct order *order, time_t now)`",
    ),
    "php": (
        "`/** @param list<int> $orderIds */`",
        "`// add the days to the refund window`",
        "`function isInsideRefundWindow(Order $order, DateTimeImmutable $now): bool`",
    ),
    "ruby": (
        "`# rubocop:disable Metrics/MethodLength -- one row per country`",
        "`# add the days to the refund window`",
        "`def inside_refund_window?(order, now)`",
    ),
    "swift": (
        "`// swiftlint:disable:next force_try`",
        "`// add the days to the refund window`",
        "`func isInsideRefundWindow(_ order: Order, now: Date) -> Bool`",
    ),
    "csharp": (
        "`#pragma warning disable CA1822`, which is code",
        "`// add the days to the refund window`",
        "`bool IsInsideRefundWindow(Order order, DateTimeOffset now)`",
    ),
}


def allowed(language: str, tools: str = "") -> list[str]:
    """What a tool reads in this language, for the tools the project uses. Without a tool
    list every known one is returned."""
    tools = tools.lower()
    return [
        words
        for words, tool in READ_BY_A_TOOL.get(language, ())
        if not tools or not tool or tool in tools
    ]


def section(target: dict[str, Any]) -> list[str]:
    """The Comments part of a language's conventions file, complete: nothing is left to fill."""
    lang = target["language"]
    good, bad, named = EXAMPLES.get(
        lang,
        ("a line that turns off one lint rule", "a line that explains the code", "a clear name"),
    )
    lines = [
        "## Comments",
        "",
        f"- {RULE}",
        f"  - Good: {good}",
        f"  - Bad: {bad}",
        "- Say it with a name or a type first. A comment that explains means the name is not "
        "clear yet.",
        f"  - Good: {named}",
        "  - Bad: a function called `check`, with a comment that tells what it checks",
        "- Delete a lint or format exception that changes nothing in `make check`.",
        "  - Good: the exception is gone, because the rule no longer fires",
        "  - Bad: an exception kept in case the rule fires again",
        "",
    ]
    known = allowed(lang, str(target.get("tools") or ""))
    if known:
        lines += [f"Read by a tool here: {'; '.join(known)}.", ""]
    lines += [
        "A doc comment is written only where a lint rule that is on asks for it. Old comments "
        "stay on lines that do not change; when the code they explain is rewritten, they go.",
        "",
    ]
    return lines


def limit(language: str, tools: str = "") -> str:
    """The rule as one line of `AGENTS.md`, for a project without conventions files."""
    known = allowed(language, tools)
    return RULE[:-1] + (f", such as {known[0]}." if known else ".")
