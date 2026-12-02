"""Mutation testing readiness and sharp boundary tests for bounded_search."""

from __future__ import annotations

from pathlib import Path

import tomllib

from bounded_search import MAX_LINE_WIDTH, MAX_RESULTS, BoundedSearchFunnel, truncate_line


def test_mutmut_configuration_present() -> None:
    pyproj_path = Path(__file__).resolve().parents[2] / "pyproject.toml"
    cfg = tomllib.loads(pyproj_path.read_text(encoding="utf-8"))
    mut = cfg["tool"]["mutmut"]
    assert isinstance(mut["paths_to_mutate"], list)
    assert len(mut["paths_to_mutate"]) >= 1
    assert all((pyproj_path.parent / p).exists() for p in mut["paths_to_mutate"])
    assert mut["tests_dir"] == ["tests/"]
    assert "-m" in mut["pytest_add_cli_args_test_selection"]


def test_boundary_killers_for_truncation_and_funnel(tmp_path: Path) -> None:
    exact = "a" * MAX_LINE_WIDTH
    assert truncate_line(exact) == exact
    over = "a" * (MAX_LINE_WIDTH + 1)
    assert "[truncated 1 bytes]" in truncate_line(over)

    for i in range(MAX_RESULTS):
        (tmp_path / f"m_{i:02d}.py").write_text("BOUNDARY\n", encoding="utf-8")
    res = BoundedSearchFunnel(str(tmp_path)).execute_funnel("BOUNDARY", max_matches_threshold=50)
    assert res["status"] == "SUCCESS"
    assert res["total_matches"] == 50
    assert res["sentinel"] is None
