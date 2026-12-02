"""Integration tests for bounded_search CLI and Rust worker binary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from bounded_search.rust_core import find_rust_binary


def _run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    src_dir = str(Path(__file__).resolve().parents[2] / "src")
    env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{env.get('PYTHONPATH', '')}"
    return subprocess.run(
        [sys.executable, "-m", "bounded_search.cli", *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_full_funnel_workflow(tmp_path: Path) -> None:
    target = tmp_path / "sample.py"
    target.write_text("def hello():\n    return 'BOUNDED_HIT'\n", encoding="utf-8")

    ex = _run_cli(["exists", "-q", "BOUNDED_HIT", "-p", str(tmp_path)], tmp_path)
    assert ex.returncode == 0

    cnt = _run_cli(["count", "-q", "BOUNDED_HIT", "-p", str(tmp_path)], tmp_path)
    assert cnt.returncode == 0
    assert cnt.stdout.strip() == "COUNT:1"

    loc = _run_cli(["locate", "-q", "BOUNDED_HIT", "-p", str(tmp_path), "-g", "*.py"], tmp_path)
    assert loc.returncode == 0
    assert "sample.py" in loc.stdout

    win = _run_cli(["window", "-p", str(target), "-s", "1", "-l", "2"], tmp_path)
    assert win.returncode == 0
    assert "1: def hello():" in win.stdout

    fun = _run_cli(["funnel", "-q", "BOUNDED_HIT", "-p", str(tmp_path), "--json"], tmp_path)
    assert fun.returncode == 0
    payload = json.loads(fun.stdout)
    assert payload["status"] == "SUCCESS"
    assert payload["total_matches"] == 1


def test_rust_binary_version_and_benchmark_cli(tmp_path: Path) -> None:
    binary = find_rust_binary()
    assert binary is not None
    ver = subprocess.run([binary, "--version"], capture_output=True, text=True, check=False)
    assert ver.returncode == 0
    assert "bounded-search-rs" in ver.stdout

    bench = _run_cli(["benchmark"], tmp_path)
    assert bench.returncode == 0
    data = json.loads(bench.stdout)
    assert "after_bounded_search" in data
