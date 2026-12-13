#!/usr/bin/env python3
"""Check local Markdown links and GitHub-style heading anchors."""

from __future__ import annotations

import os
import re
import string
import sys
from pathlib import Path
from urllib.parse import unquote

ATX_RE = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+|$)(.*)$")
SETEXT_RE = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
ESCAPABLE = frozenset(string.punctuation)


def blank_line(line: str) -> str:
    return "".join(char if char in "\r\n" else " " for char in line)


def mask_fenced_code(text: str) -> str:
    """Hide fenced code while preserving offsets and line numbers."""
    masked: list[str] = []
    fence_char = ""
    fence_length = 0
    for line in text.splitlines(keepends=True):
        content = line.rstrip("\r\n")
        if fence_char:
            masked.append(blank_line(line))
            closing = re.match(
                rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_length},}}[ \t]*$",
                content,
            )
            if closing:
                fence_char = ""
            continue

        match = FENCE_RE.match(content)
        if match:
            marker, info = match.groups()
            if marker[0] == "`" and "`" in info:
                masked.append(line)
                continue
            fence_char = marker[0]
            fence_length = len(marker)
            masked.append(blank_line(line))
        else:
            masked.append(line)
    return "".join(masked)


def unescape(value: str) -> str:
    result: list[str] = []
    index = 0
    while index < len(value):
        if (
            value[index] == "\\"
            and index + 1 < len(value)
            and value[index + 1] in ESCAPABLE
        ):
            index += 1
        result.append(value[index])
        index += 1
    return "".join(result)


def is_escaped(text: str, index: int) -> bool:
    backslashes = 0
    index -= 1
    while index >= 0 and text[index] == "\\":
        backslashes += 1
        index -= 1
    return backslashes % 2 == 1


def iter_headings(text: str):
    lines = mask_fenced_code(text).splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        atx = ATX_RE.match(line)
        if atx:
            title = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", atx.group(1)).strip()
            yield title
            index += 1
            continue
        if (
            line.strip()
            and not line.startswith(("    ", "\t"))
            and index + 1 < len(lines)
            and SETEXT_RE.match(lines[index + 1])
        ):
            yield line.strip()
            index += 2
            continue
        index += 1


def heading_slugs(text: str) -> set[str]:
    """Return unique anchors using GitHub's suffixes for duplicate headings."""
    used: set[str] = set()
    for title in iter_headings(text):
        base = re.sub(r"[^\w\- ]", "", title.strip().lower(), flags=re.UNICODE)
        base = base.replace(" ", "-")
        slug = base
        suffix = 0
        while slug in used:
            suffix += 1
            slug = f"{base}-{suffix}"
        used.add(slug)
    return used


def bracket_end(text: str, start: int) -> int | None:
    depth = 0
    index = start
    while index < len(text):
        char = text[index]
        if char == "\\" and index + 1 < len(text):
            index += 2
            continue
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def parenthesis_end(text: str, start: int) -> int | None:
    depth = 0
    quote = ""
    angle = False
    index = start + 1
    while index < len(text):
        char = text[index]
        if char == "\\" and index + 1 < len(text):
            index += 2
            continue
        if quote:
            if char == quote:
                quote = ""
        elif angle:
            if char == ">":
                angle = False
        elif char == "<" and not text[start + 1 : index].strip():
            angle = True
        elif char in "\"'" and text[index - 1].isspace():
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                return index
            depth -= 1
        index += 1
    return None


def inline_links(text: str):
    """Yield (raw destination, source offset) for inline Markdown links."""
    masked = mask_fenced_code(text)
    index = 0
    while index < len(masked):
        if (
            masked[index] != "["
            or is_escaped(masked, index)
            or (
                index > 0
                and masked[index - 1] == "!"
                and not is_escaped(masked, index - 1)
            )
        ):
            index += 1
            continue
        label_end = bracket_end(masked, index)
        if label_end is None or label_end + 1 >= len(masked):
            index += 1
            continue
        if masked[label_end + 1] != "(":
            index = label_end + 1
            continue
        end = parenthesis_end(masked, label_end + 1)
        if end is None:
            index = label_end + 1
            continue
        yield masked[label_end + 2 : end], index
        index = end + 1


def link_target(raw: str) -> str:
    """Remove an optional Markdown link title from a target."""
    raw = raw.strip()
    if raw.startswith("<") and ">" in raw:
        return raw[1 : raw.index(">")]
    return raw.split(maxsplit=1)[0] if raw else ""


def split_target(target: str) -> tuple[str, bool, str]:
    """Split path, query, and fragment without treating escaped # as syntax."""
    path: list[str] = []
    fragment: list[str] = []
    mode = "path"
    has_fragment = False
    index = 0
    while index < len(target):
        char = target[index]
        if (
            char == "\\"
            and index + 1 < len(target)
            and target[index + 1] in ESCAPABLE
        ):
            if mode == "path":
                path.extend((char, target[index + 1]))
            elif mode == "fragment":
                fragment.extend((char, target[index + 1]))
            index += 2
            continue
        if mode == "path" and char == "?":
            mode = "query"
        elif mode != "fragment" and char == "#":
            mode = "fragment"
            has_fragment = True
        elif mode == "path":
            path.append(char)
        elif mode == "fragment":
            fragment.append(char)
        index += 1
    return unescape("".join(path)), has_fragment, unescape("".join(fragment))


def markdown_documents(root: Path) -> list[Path]:
    """Markdown in this repository, skipping nested checkouts such as worktrees."""
    root = root.resolve()
    documents: list[Path] = []
    for directory, children, files in os.walk(root):
        folder = Path(directory)
        children[:] = [
            name for name in children
            if name != ".git" and not (folder / name / ".git").exists()
        ]
        documents.extend(folder / name for name in files if name.endswith(".md"))
    return sorted(documents)


def find_errors(root: Path, documents: list[Path] | None = None) -> list[str]:
    root = root.resolve()
    if documents is None:
        documents = markdown_documents(root)
    headings = {
        path.resolve(): heading_slugs(path.read_text(encoding="utf-8"))
        for path in documents
    }
    errors: list[str] = []

    for document in documents:
        text = document.read_text(encoding="utf-8")
        for raw, offset in inline_links(text):
            target = link_target(raw)
            if not target or target.startswith("//") or SCHEME_RE.match(target):
                continue

            line = text.count("\n", 0, offset) + 1
            location = f"{document.relative_to(root)}:{line}"
            raw_path, has_fragment, raw_fragment = split_target(target)
            try:
                resolved = (
                    (document.parent / unquote(raw_path)).resolve()
                    if raw_path
                    else document.resolve()
                )
                outside = not resolved.is_relative_to(root)
                exists = resolved.exists()
            except (OSError, ValueError):
                errors.append(f"{location}: invalid target: {target}")
                continue
            if outside:
                errors.append(f"{location}: link leaves repository: {target}")
                continue
            if not exists:
                errors.append(f"{location}: missing target: {target}")
                continue
            if has_fragment and resolved.suffix.lower() == ".md":
                fragment = unquote(raw_fragment).lower()
                if fragment not in headings.get(resolved, set()):
                    errors.append(f"{location}: missing heading anchor: {target}")

    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    documents = markdown_documents(root)
    errors = find_errors(root, documents)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"FAILED: {len(errors)} documentation link error(s).", file=sys.stderr)
        return 1
    count = len(documents)
    print(f"OK: local links and heading anchors in {count} Markdown files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
