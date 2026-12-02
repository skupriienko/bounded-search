"""Real-world pipeline: overflow sentinel protection on large repositories."""

from __future__ import annotations

import tempfile
from pathlib import Path

from bounded_search import BoundedSearchFunnel


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i in range(75):
            (root / f"mod_{i:02d}.py").write_text("TARGET_CALL()\n", encoding="utf-8")

        funnel = BoundedSearchFunnel(str(root))
        res = funnel.execute_funnel("TARGET_CALL", glob="*.py", max_matches_threshold=50)
        print(f"Status: {res['status']} (step {res['step']})")
        print(f"Halt reason: {res.get('halt_reason')}")


if __name__ == "__main__":
    main()
