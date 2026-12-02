"""Pure-Python 1:1 fallback implementations for bounded_search.rust_core."""

from __future__ import annotations

import fnmatch
import os
import re
from collections.abc import Iterator
from typing import Any

MAX_RESULTS = 50
MAX_LINE_WIDTH = 250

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


def floor_char_boundary(encoded: bytes, max_bytes: int) -> int:
    """Return the largest byte index <= max_bytes on a UTF-8 character boundary."""
    if max_bytes >= len(encoded):
        return len(encoded)
    idx = max_bytes
    while idx > 0 and (encoded[idx] & 0xC0) == 0x80:
        idx -= 1
    return idx


def truncate_line_py(line: str, max_bytes: int = MAX_LINE_WIDTH) -> str:
    """Truncate line to max_bytes UTF-8 bytes without splitting codepoints."""
    encoded = line.encode("utf-8", errors="replace")
    if len(encoded) > max_bytes:
        cut = floor_char_boundary(encoded, max_bytes)
        truncated = encoded[:cut].decode("utf-8", errors="ignore")
        return truncated + f" ... [truncated {len(encoded) - cut} bytes]"
    return line


def walk_files_py(search_path: str, glob_pattern: str | None = None) -> Iterator[str]:
    """Iterate through target files while pruning build artifacts and matching glob_pattern."""
    if os.path.isfile(search_path):
        if not glob_pattern or fnmatch.fnmatch(os.path.basename(search_path), glob_pattern):
            yield search_path
        return

    for root, dirs, files in os.walk(search_path):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for fname in sorted(files):
            if glob_pattern and not fnmatch.fnmatch(fname, glob_pattern):
                continue
            yield os.path.join(root, fname)


def execute_funnel_py(
    search_path: str,
    query: str,
    regex: bool = False,
    glob: str | None = None,
    max_matches_threshold: int = 50,
) -> dict[str, Any]:
    """Single-pass pure-Python implementation of the 4-stage bounded search funnel."""
    pattern = re.compile(query if regex else re.escape(query))
    total_matches = 0
    files: list[str] = []
    file_overflow = 0
    matches_preview: list[str] = []
    match_overflow = 0

    for fpath in walk_files_py(search_path, glob):
        file_matched = False
        try:
            with open(fpath, encoding="utf-8", errors="ignore") as f:
                for idx, line in enumerate(f, start=1):
                    if pattern.search(line):
                        total_matches += 1
                        if not file_matched:
                            file_matched = True
                            if len(files) < MAX_RESULTS:
                                files.append(fpath)
                            else:
                                file_overflow += 1
                        if total_matches <= max_matches_threshold:
                            if len(matches_preview) < MAX_RESULTS:
                                clean_line = truncate_line_py(
                                    line.rstrip("\r\n"), MAX_LINE_WIDTH
                                )
                                matches_preview.append(f"{fpath}:{idx}:{clean_line}")
                            else:
                                match_overflow += 1
        except OSError:
            continue

    return {
        "exists": total_matches > 0,
        "total_matches": total_matches,
        "files": files,
        "file_overflow": file_overflow,
        "matches_preview": matches_preview,
        "match_overflow": match_overflow,
    }
