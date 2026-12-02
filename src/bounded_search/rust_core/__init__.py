"""Pure safe Rust core bridge with 1:1 Python fallback for bounded_search."""

from .fallback import execute_funnel_py, truncate_line_py, walk_files_py
from .worker import execute_funnel_fast, find_rust_binary, truncate_line_fast

__all__ = [
    "execute_funnel_fast",
    "execute_funnel_py",
    "find_rust_binary",
    "truncate_line_fast",
    "truncate_line_py",
    "walk_files_py",
]
