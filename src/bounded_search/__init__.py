"""Bounded Search: Token-Capped 4-Step Funnel for AI Coding Agents."""

from .funnel import BoundedSearchFunnel
from .searchkit import (
    check_exists,
    count_matches,
    locate_files,
    read_matches,
    read_window,
)

__version__ = "1.0.0"
__all__ = [
    "BoundedSearchFunnel",
    "check_exists",
    "count_matches",
    "locate_files",
    "read_matches",
    "read_window",
]
