"""Edge cases and benchmark: minified line truncation and 50-funnel latency."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from bounded_search import BoundedSearchFunnel, truncate_line


def main() -> None:
    minified = "x" * 20000
    clipped = truncate_line(minified, max_bytes=250)
    print(f"Truncated 20,000B line -> {len(clipped)} chars: {clipped[-30:]}")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i in range(100):
            (root / f"f_{i:03d}.py").write_text("TOKEN_A\nother\n", encoding="utf-8")
        funnel = BoundedSearchFunnel(str(root))
        t0 = time.perf_counter()
        for _ in range(50):
            res = funnel.execute_funnel("TOKEN_A", glob="*.py", max_matches_threshold=200)
            assert res["status"] == "SUCCESS"
        elapsed = time.perf_counter() - t0
        print(f"50 single-pass funnels over 100 files took {elapsed:.4f}s")


if __name__ == "__main__":
    main()
