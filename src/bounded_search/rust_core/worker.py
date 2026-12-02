"""Persistent length-prefixed pipe worker for bounded-search-rs."""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess  # nosec B404
import threading
from pathlib import Path
from typing import Any

from .fallback import MAX_LINE_WIDTH, execute_funnel_py, truncate_line_py

_LOCK = threading.Lock()
_PROC: subprocess.Popen[bytes] | None = None


def find_rust_binary() -> str | None:
    """Locate the bounded-search-rs binary via env var, repo target/, or PATH."""
    env_bin = os.environ.get("BOUNDED_SEARCH_RS_BIN")
    if env_bin and os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
        return env_bin

    exe_name = "bounded-search-rs.exe" if os.name == "nt" else "bounded-search-rs"
    for base in Path(__file__).resolve().parents:
        for profile in ("release", "debug"):
            candidate = base / "rust" / "target" / profile / exe_name
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)

    return shutil.which("bounded-search-rs")


def _shutdown_worker() -> None:
    global _PROC
    proc = _PROC
    _PROC = None
    if proc is not None and proc.poll() is None:
        try:
            if proc.stdin:
                proc.stdin.close()
            proc.wait(timeout=2)
        except (OSError, subprocess.SubprocessError):
            proc.kill()


atexit.register(_shutdown_worker)


def _get_worker() -> subprocess.Popen[bytes] | None:
    global _PROC
    if _PROC is not None and _PROC.poll() is None:
        return _PROC
    binary = find_rust_binary()
    if not binary:
        return None
    _PROC = subprocess.Popen(  # nosec B603
        [binary, "--worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return _PROC


def _call_worker(payload: dict[str, Any]) -> dict[str, Any] | None:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    header = f"{len(raw)}\n".encode("ascii")
    with _LOCK:
        proc = _get_worker()
        if proc is None or proc.stdin is None or proc.stdout is None:
            return None
        try:
            proc.stdin.write(header + raw)
            proc.stdin.flush()
            resp_header = proc.stdout.readline()
            if not resp_header:
                _shutdown_worker()
                return None
            resp_len = int(resp_header.decode("ascii").strip())
            resp_bytes = proc.stdout.read(resp_len)
            newline = proc.stdout.read(1)
            if newline != b"\n":
                # Drain optional trailing newline if already buffered
                pass
            data = json.loads(resp_bytes.decode("utf-8"))
            if isinstance(data, dict) and data.get("ok"):
                return data
            return None
        except (OSError, ValueError, json.JSONDecodeError, subprocess.SubprocessError):
            _shutdown_worker()
            return None


def truncate_line_fast(line: str, max_bytes: int = MAX_LINE_WIDTH) -> str:
    """Truncate line via Rust worker if available, else pure-Python fallback."""
    if len(line.encode("utf-8", errors="replace")) <= max_bytes:
        return line
    resp = _call_worker({"op": "truncate", "line": line, "max_bytes": max_bytes})
    if resp is not None and isinstance(resp.get("result"), str):
        return str(resp["result"])
    return truncate_line_py(line, max_bytes)


def execute_funnel_fast(
    search_path: str,
    query: str,
    regex: bool = False,
    glob: str | None = None,
    max_matches_threshold: int = 50,
) -> dict[str, Any]:
    """Execute single-pass funnel via Rust worker (for literal queries) or Python fallback."""
    if not regex:
        resp = _call_worker(
            {
                "op": "funnel",
                "path": search_path,
                "query": query,
                "glob": glob,
                "max_matches": max_matches_threshold,
            }
        )
        if resp is not None:
            return resp
    return execute_funnel_py(
        search_path=search_path,
        query=query,
        regex=regex,
        glob=glob,
        max_matches_threshold=max_matches_threshold,
    )
