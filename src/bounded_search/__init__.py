"""Bounded Search: Token-Capped 4-Step Funnel for AI Coding Agents."""

from .funnel import BoundedSearchFunnel
from .search import (
    MAX_LINE_WIDTH,
    MAX_RESULTS,
    MAX_WINDOW,
    SENTINEL,
    check_exists,
    count_matches,
    locate_files,
    read_matches,
    read_window,
    truncate_line,
    walk_files,
)

__version__ = "1.1.0"
__all__ = [
    "MAX_LINE_WIDTH",
    "MAX_RESULTS",
    "MAX_WINDOW",
    "SENTINEL",
    "BoundedSearchFunnel",
    "__version__",
    "check_exists",
    "count_matches",
    "locate_files",
    "read_matches",
    "read_window",
    "truncate_line",
    "walk_files",
]
