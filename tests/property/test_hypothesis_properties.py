"""Property-based tests using Hypothesis for bounded_search and Rust parity."""

from __future__ import annotations

import tempfile
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

from bounded_search import BoundedSearchFunnel, truncate_line
from bounded_search.rust_core import execute_funnel_py, truncate_line_py


@given(line=st.text(min_size=0, max_size=600), max_bytes=st.integers(min_value=1, max_value=300))
@settings(max_examples=25)
def test_truncate_line_rust_python_parity(line: str, max_bytes: int) -> None:
    rs = truncate_line(line, max_bytes=max_bytes)
    py = truncate_line_py(line, max_bytes=max_bytes)
    assert rs == py
    assert isinstance(rs.encode("utf-8"), bytes)


class FunnelStateMachine(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.expected_hits = 0
        self.counter = 0

    def teardown(self) -> None:
        self._tmp.cleanup()

    @rule(has_hit=st.booleans())
    def add_file(self, has_hit: bool) -> None:
        self.counter += 1
        p = self.root / f"f_{self.counter}.py"
        if has_hit:
            p.write_text("PROP_TOKEN\n", encoding="utf-8")
            self.expected_hits += 1
        else:
            p.write_text("other\n", encoding="utf-8")

    @invariant()
    def rust_matches_python_funnel(self) -> None:
        rs = BoundedSearchFunnel(str(self.root)).execute_funnel("PROP_TOKEN")
        py = execute_funnel_py(str(self.root), "PROP_TOKEN")
        assert rs["exists"] == py["exists"]
        if self.expected_hits == 0:
            assert rs["status"] == "NOT_FOUND"
        elif self.expected_hits <= 50:
            assert rs["total_matches"] == self.expected_hits
            assert rs["files"] == py["files"]


TestFunnelStateMachine = FunnelStateMachine.TestCase
TestFunnelStateMachine.settings = settings(max_examples=15, stateful_step_count=10)
