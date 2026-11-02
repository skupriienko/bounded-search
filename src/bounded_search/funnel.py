#!/usr/bin/env python3
"""funnel.py — High-Level 4-Step Bounded Search Funnel Orchestrator."""

from __future__ import annotations

from typing import Any

from .searchkit import (
    check_exists,
    count_matches,
    locate_files,
    read_matches,
    read_window,
    SENTINEL,
    MAX_RESULTS,
)


class BoundedSearchFunnel:
    """Executes the mandatory 4-step bounded search funnel."""

    def __init__(self, path: str = "."):
        self.path = path

    def execute_funnel(
        self,
        query: str,
        regex: bool = False,
        glob: str | None = None,
        max_matches_threshold: int = 50,
    ) -> dict[str, Any]:
        """Execute full 4-stage funnel and return token-conserving summary."""
        # Step 1: Exist?
        exists = check_exists(query, self.path, regex=regex, glob=glob) == 0
        if not exists:
            return {
                "step": 1,
                "status": "NOT_FOUND",
                "exists": False,
                "tokens_consumed": 0,
                "message": f"Pattern '{query}' not found in target path.",
            }

        # Step 2: How Much?
        count = count_matches(query, self.path, regex=regex, glob=glob)
        if count > max_matches_threshold:
            return {
                "step": 2,
                "status": "OVERFLOW_WARNING",
                "exists": True,
                "count": count,
                "halt_reason": f"Match count ({count}) exceeds safe context limit ({max_matches_threshold}).",
                "action_required": "Narrow search with specific glob patterns (e.g. --glob '*.py') or subdirectories.",
                "tokens_consumed": 5,
            }

        # Step 3: Which Files?
        files, overflow = locate_files(query, self.path, regex=regex, glob=glob)

        # Step 4: What? (Bounded matches read)
        matches, _ = read_matches(query, self.path, regex=regex, glob=glob)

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
