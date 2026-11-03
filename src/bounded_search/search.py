#!/usr/bin/env python3
"""searchkit.py — Bounded Search Funnel Sensor & Driver for AI Coding Agents.

Implements the mandatory 4-step token-capped search funnel:
  1. exists: exit code 0 if query matches in path, 1 if not (0 tokens in context)
  2. count:  total number of match lines across files (~5 tokens)
  3. locate: list of files containing matches (strictly capped at 50 paths)
  4. window: surgical slice reader (start line, up to 100 lines, 250 bytes width cap)
  5. read:   matching lines with context (capped at 50 lines, 250 bytes width)

Caps & Invariants:
- Search results: max 50 lines. Over 50 emits loud sentinel.
- Window size: max 100 lines.
- Line width: max 250 bytes (truncated with preview if longer to protect LLM context).
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator

MAX_RESULTS = 50
MAX_WINDOW = 100
MAX_LINE_WIDTH = 250
SENTINEL = "[[search: output capped at {limit}; {more}+ more matches. Narrow with type/glob/path]]"

# Standard paths to ignore by default
IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".gemini",
    ".idea",
    ".vscode",
    "dist",
    "build",
    ".mesh",
}


def truncate_line(line: str, max_bytes: int = MAX_LINE_WIDTH) -> str:
    """Truncate line to max_bytes to avoid polluting LLM context with minified blobs."""
    encoded = line.encode("utf-8", errors="replace")
    if len(encoded) > max_bytes:
        truncated = encoded[:max_bytes].decode("utf-8", errors="ignore")
        return truncated + f" ... [truncated {len(encoded) - max_bytes} bytes]"
    return line


def walk_files(search_path: str, glob_pattern: str | None = None) -> Iterator[str]:
    """Iterate through target files while pruning build artifacts and dependency trees."""
    if os.path.isfile(search_path):
        yield search_path
        return

    for root, dirs, files in os.walk(search_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for f in sorted(files):
            if glob_pattern and not f.endswith(glob_pattern.lstrip("*")):
                continue
            yield os.path.join(root, f)


def check_exists(query: str, path: str = ".", regex: bool = False, glob: str | None = None) -> int:
    """Check existence of pattern in path. Returns 0 if found, 1 if absent."""
    pattern = re.compile(query if regex else re.escape(query))
    for fpath in walk_files(path, glob):
        try:
            with open(fpath, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if pattern.search(line):
                        return 0
        except OSError:
            continue
    return 1


def count_matches(query: str, path: str = ".", regex: bool = False, glob: str | None = None) -> int:
    """Count total matching lines across target files."""
    pattern = re.compile(query if regex else re.escape(query))
    total = 0
    for fpath in walk_files(path, glob):
        try:
            with open(fpath, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if pattern.search(line):
                        total += 1
        except OSError:
            continue
    return total


def locate_files(
    query: str, path: str = ".", regex: bool = False, glob: str | None = None
) -> tuple[list[str], int]:
    """Return matching file paths strictly capped at MAX_RESULTS, plus overflow count."""
    pattern = re.compile(query if regex else re.escape(query))
    matched_files = []
    overflow = 0

    for fpath in walk_files(path, glob):
        try:
            with open(fpath, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if pattern.search(line):
                        if len(matched_files) < MAX_RESULTS:
                            matched_files.append(fpath)
                        else:
                            overflow += 1
                        break
        except OSError:
            continue

    return matched_files, overflow


def read_matches(
    query: str, path: str = ".", regex: bool = False, glob: str | None = None
) -> tuple[list[str], int]:
    """Read matching lines with line numbers strictly capped at MAX_RESULTS."""
    pattern = re.compile(query if regex else re.escape(query))
    results = []
    overflow = 0

    for fpath in walk_files(path, glob):
        try:
            with open(fpath, encoding="utf-8", errors="ignore") as f:
                for idx, line in enumerate(f, start=1):
                    if pattern.search(line):
                        if len(results) < MAX_RESULTS:
                            clean_line = truncate_line(line.rstrip("\r\n"))
                            results.append(f"{fpath}:{idx}:{clean_line}")
                        else:
                            overflow += 1
        except OSError:
            continue

    return results, overflow


def read_window(path: str, start: int = 1, lines: int = 100) -> list[str]:
    """Read a bounded slice of a file (up to MAX_WINDOW lines, 250 bytes/line width)."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File not found: {path}")

    lines = min(lines, MAX_WINDOW)
    end = start + lines - 1
    output = []

    with open(path, encoding="utf-8", errors="ignore") as f:
        for idx, line in enumerate(f, start=1):
            if start <= idx <= end:
                cleaned_line = truncate_line(line.rstrip("\r\n"))
                output.append(f"{idx}: {cleaned_line}")
            elif idx > end:
                break

    return output
