#!/usr/bin/env python3
"""funnel.py — High-Level 4-Step Bounded Search Funnel Orchestrator."""

from __future__ import annotations

from typing import Any

from .rust_core import execute_funnel_fast
from .search import MAX_RESULTS, SENTINEL


class BoundedSearchFunnel:
    """Executes the mandatory 4-step bounded search funnel."""

    def __init__(self, path: str = ".") -> None:
        self.path = path

    def execute_funnel(
        self,
        query: str,
        regex: bool = False,
        glob: str | None = None,
        max_matches_threshold: int = 50,
    ) -> dict[str, Any]:
        """Execute full 4-stage funnel in a single pass and return token-conserving summary."""
        raw = execute_funnel_fast(
            search_path=self.path,
            query=query,
            regex=regex,
            glob=glob,
            max_matches_threshold=max_matches_threshold,
        )
        if not raw["exists"]:
            return {
                "step": 1,
                "status": "NOT_FOUND",
                "exists": False,
                "tokens_consumed": 0,
                "message": f"Pattern '{query}' not found in target path.",
            }

        count = int(raw["total_matches"])
        if count > max_matches_threshold:
            return {
                "step": 2,
                "status": "OVERFLOW_WARNING",
                "exists": True,
                "count": count,
                "halt_reason": (
                    f"Match count ({count}) exceeds safe context limit ({max_matches_threshold})."
                ),
                "action_required": (
                    "Narrow search with specific glob patterns (e.g. --glob '*.py')"
                    " or subdirectories."
                ),
                "tokens_consumed": 5,
            }

        files = list(raw["files"])
        overflow = int(raw["file_overflow"])
        matches = list(raw["matches_preview"])

        return {
            "step": 4,
            "status": "SUCCESS",
            "exists": True,
            "total_matches": count,
            "file_count": len(files),
            "files": files,
            "matches_preview": matches,
            "tokens_consumed": min(len(matches) * 15, 600),
            "sentinel": SENTINEL.format(limit=MAX_RESULTS, more=overflow) if overflow > 0 else None,
        }
