# bounded-search Technical Specification

## 1. Purpose and Scope
`bounded-search` (SearchKit) prevents unbounded `grep` output and minified files from exhausting LLM context windows. It enforces a 4-step search funnel (`exists -> count -> locate -> window`) with hard upper bounds:
- `MAX_RESULTS = 50`
- `MAX_WINDOW = 100` lines
- `MAX_LINE_WIDTH = 250` UTF-8 bytes

## 2. Public Interfaces

### Python API (`bounded_search`)
- `BoundedSearchFunnel(path)`: Single-pass funnel executor (`execute_funnel(query, regex=False, glob=None) -> dict`).
- `check_exists`, `count_matches`, `locate_files`, `read_matches`, `read_window`, `truncate_line`, `walk_files`.
- `truncate_line(line)` backs off to a valid UTF-8 character boundary (`floor_char_boundary`) before slicing at `MAX_LINE_WIDTH`.
- `walk_files()` prunes `IGNORED_DIRS` and filters with `fnmatch.fnmatch()`.

### CLI (`searchkit` / `bounded-search`)
- `searchkit exists -q Q [-p PATH] [-g GLOB]`: Exit `0` if found, `1` if absent.
- `searchkit count -q Q [-p PATH] [-g GLOB]`: Print `COUNT:<N>`.
- `searchkit locate -q Q [-p PATH] [-g GLOB]`: Print up to `50` matching paths plus overflow `SENTINEL`.
- `searchkit window -p FILE -s START -l LINES`: Print bounded slice (clamped to `100` lines, `250` bytes/line).
- `searchkit funnel -q Q [-p PATH] [--json]`: Single-pass 4-step bounded funnel.
- `searchkit benchmark`: Run built-in funnel benchmark.

## 3. Rust Core & Fallback (`bounded-search-rs`)
- `rust/src/lib.rs` uses `#![forbid(unsafe_code)]` with zero external crates.
- Literal searches run in a single Rust filesystem pass over a persistent `--worker` pipe (`<len>\n<json>`), while regex searches use the 1:1 single-pass pure-Python fallback (`bounded_search.rust_core.fallback`).

## 4. Invariants
- Every returned line is valid UTF-8 and at most `250` bytes (excluding line numbering prefix if added).
- `locate_files` and `funnel` cap file lists at `50` entries and set an overflow flag when truncated.
- Zero `unsafe` code in Rust sources.
