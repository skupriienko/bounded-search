# Architecture and Rationale

## 1. CS / OS / I/O Fundamentals
Unbounded `grep` or recursive directory walks can emit megabytes of minified JavaScript or lockfiles into an LLM context window. `bounded-search` enforces hard upper bounds: `MAX_RESULTS = 50`, `MAX_WINDOW = 100` lines, and `MAX_LINE_WIDTH = 250` UTF-8 bytes.

## 2. Threat Model & Failure Modes
1. **Context Window Exhaustion:** A single 80 KB minified line blows past token budgets.
2. **Multi-Pass I/O Amplification:** Running `exists`, `count`, `locate`, and `read` sequentially scans the tree four times.
3. **Broken UTF-8 Slicing:** Naive byte slicing `[:250]` can split multi-byte UTF-8 codepoints.

## 3. Engineering Trade-off & Design Choice
We added a `#![forbid(unsafe_code)]` Rust worker (`bounded-search-rs`) communicating over a persistent length-prefixed stdin/stdout pipe (`<len>\n<json>`) with a 1:1 pure-Python fallback (`fallback.py`). Literal searches execute in a single Rust filesystem pass; regex searches use the single-pass Python fallback.

## 4. Language Runtime & Stdlib Implementation
- `floor_char_boundary()` in Rust (`rust/src/lib.rs`) and Python (`rust_core/fallback.py`) backs off to a valid UTF-8 leading byte before decoding.
- `walk_files()` uses `fnmatch.fnmatch()` for accurate glob filtering while pruning `IGNORED_DIRS`.

## 5. Use Cases & Edge Cases
- If `bounded-search-rs` is absent, `worker.py` transparently falls back to `execute_funnel_py` and `truncate_line_py`.
- `read_window(path, start=1, lines=100)` clamps `lines` to `MAX_WINDOW = 100`.
