"""Unit tests for bounded_search core search and funnel APIs."""

from __future__ import annotations

from pathlib import Path

import pytest

from bounded_search import (
    MAX_LINE_WIDTH,
    MAX_RESULTS,
    MAX_WINDOW,
    BoundedSearchFunnel,
    __version__,
    check_exists,
    count_matches,
    locate_files,
    read_matches,
    read_window,
    truncate_line,
    walk_files,
)
from bounded_search.rust_core import (
    execute_funnel_py,
    find_rust_binary,
    truncate_line_py,
)


def test_version_and_constants() -> None:
    assert __version__ == "1.1.1"
    assert MAX_RESULTS == 50
    assert MAX_WINDOW == 100
    assert MAX_LINE_WIDTH == 250


def test_truncate_line_short_and_long() -> None:
    assert truncate_line("hello") == "hello"
    long_line = "a" * 300
    out = truncate_line(long_line, max_bytes=250)
    assert out.startswith("a" * 250)
    assert "[truncated 50 bytes]" in out


def test_truncate_line_utf8_boundary_parity() -> None:
    s = ("x" * 249) + "😀tail"
    rust_out = truncate_line(s, max_bytes=250)
    py_out = truncate_line_py(s, max_bytes=250)
    assert rust_out == py_out
    assert rust_out.startswith("x" * 249)


def test_walk_files_fnmatch_glob_and_ignored_dirs(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("x", encoding="utf-8")
    (tmp_path / "test_app.py").write_text("x", encoding="utf-8")
    (tmp_path / "notes.md").write_text("x", encoding="utf-8")
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "ignored.py").write_text("x", encoding="utf-8")

    found = [Path(p).name for p in walk_files(str(tmp_path), "test_*.py")]
    assert found == ["test_app.py"]


def test_walk_files_single_file_with_glob(tmp_path: Path) -> None:
    f = tmp_path / "module.py"
    f.write_text("ok", encoding="utf-8")
    assert list(walk_files(str(f), "*.py")) == [str(f)]
    assert list(walk_files(str(f), "*.rs")) == []


def test_check_exists_and_count_matches(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("NEEDLE\nother\nNEEDLE\n", encoding="utf-8")
    assert check_exists("NEEDLE", str(tmp_path)) == 0
    assert check_exists("ABSENT", str(tmp_path)) == 1
    assert count_matches("NEEDLE", str(tmp_path)) == 2


def test_locate_files_and_read_matches_cap_and_overflow(tmp_path: Path) -> None:
    for i in range(60):
        (tmp_path / f"f_{i:02d}.py").write_text("HIT\n", encoding="utf-8")
    files, overflow = locate_files("HIT", str(tmp_path))
    assert len(files) == MAX_RESULTS
    assert overflow == 10

    lines, line_overflow = read_matches("HIT", str(tmp_path))
    assert len(lines) == MAX_RESULTS
    assert line_overflow == 10


def test_read_window_bounds_and_missing_file(tmp_path: Path) -> None:
    f = tmp_path / "slice.txt"
    f.write_text("\n".join(f"line {i}" for i in range(1, 150)), encoding="utf-8")
    window = read_window(str(f), start=10, lines=120)
    assert len(window) == MAX_WINDOW
    assert window[0] == "10: line 10"

    with pytest.raises(FileNotFoundError):
        read_window(str(tmp_path / "nope.txt"))


def test_funnel_not_found_and_overflow_warning(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("\n".join("DUP" for _ in range(60)), encoding="utf-8")
    funnel = BoundedSearchFunnel(str(tmp_path))

    miss = funnel.execute_funnel("NO_SUCH_TOKEN")
    assert miss["status"] == "NOT_FOUND"
    assert miss["step"] == 1

    over = funnel.execute_funnel("DUP", max_matches_threshold=50)
    assert over["status"] == "OVERFLOW_WARNING"
    assert over["step"] == 2
    assert over["count"] == 60


def test_funnel_regex_mode(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("err_101\nerr_202\n", encoding="utf-8")
    funnel = BoundedSearchFunnel(str(tmp_path))
    res = funnel.execute_funnel(r"err_\d{3}", regex=True)
    assert res["status"] == "SUCCESS"
    assert res["total_matches"] == 2


def test_rust_binary_present_and_parity(tmp_path: Path) -> None:
    assert find_rust_binary() is not None
    (tmp_path / "p.py").write_text("ALPHA\n", encoding="utf-8")
    py_res = execute_funnel_py(str(tmp_path), "ALPHA")
    funnel = BoundedSearchFunnel(str(tmp_path))
    rs_res = funnel.execute_funnel("ALPHA")
    assert rs_res["total_matches"] == py_res["total_matches"]
    assert rs_res["files"] == py_res["files"]


def test_regex_matching_in_count_and_locate(tmp_path: Path) -> None:
    (tmp_path / "b.py").write_text("val=42\nval=99\n", encoding="utf-8")
    assert count_matches(r"val=\d+", str(tmp_path), regex=True) == 2
    files, overflow = locate_files(r"val=\d+", str(tmp_path), regex=True)
    assert len(files) == 1
    assert overflow == 0
