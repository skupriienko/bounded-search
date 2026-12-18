"""Quickstart example: 4-step bounded search funnel on a temporary workspace."""

from __future__ import annotations

import tempfile
from pathlib import Path

from bounded_search import BoundedSearchFunnel, locate_files, read_window


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "auth.py").write_text(
            "def verify_token(tok):\n    return tok == 'ok'\n", encoding="utf-8"
        )
        (root / "notes.md").write_text("verify_token docs\n", encoding="utf-8")

        files, overflow = locate_files("verify_token", str(root), glob="*.py")
        print(f"Located {len(files)} file(s), overflow={overflow}")
        if files:
            print("Window:", read_window(files[0], start=1, lines=5))

        funnel = BoundedSearchFunnel(str(root))
        res = funnel.execute_funnel("verify_token", glob="*.py")
        print(f"Funnel status={res['status']}, total_matches={res['total_matches']}")


if __name__ == "__main__":
    main()
