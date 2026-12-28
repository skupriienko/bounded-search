# Architecture: `bounded-search` (v1.1.3)

`bounded-search` prevents unbounded `grep` dumps from exhausting LLM context windows by enforcing a deterministic **4-step search funnel** (`exists` -> `count` -> `locate` -> `window`) capped at **50 results**, **100 lines**, and **250-byte UTF-8-safe lines**, backed by a Pure Safe Rust (`#![forbid(unsafe_code)]`) core and exact-parity pure-Python fallback.

## System Pipeline (ASCII Architecture)

```text
+-----------------------------------------------------------------------+
|  Entrypoints: CLI (`searchkit` | `bounded-search`) | Python SDK | MCP |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 1: 4-Step Search Funnel (`funnel.py`)                          |
|    Step 1: exists  -> boolean presence check (fewest tokens)          |
|    Step 2: count   -> total match & file counts                       |
|    Step 3: locate  -> capped file/line coordinates (<= 50 results)    |
|    Step 4: window  -> bounded context slice (<= 100 lines)            |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 2: Bounded Execution Core (`search.py` | `rust_core/fallback`) |
|  - Pure Safe Rust scanner with exact pure-Python fallback parity      |
|  - Enforces 250-byte UTF-8-safe line truncation (no split codepoints) |
|  - Zero external Python runtime dependencies (`dependencies = []`)    |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Output Layer: Compact Bounded JSON / Text (safe for LLM contexts)    |
+-----------------------------------------------------------------------+
```

## Module Layout & Real Symbols

| Module Path | Responsibility | Key Symbols / Contracts |
| :--- | :--- | :--- |
| `src/bounded_search/cli.py` | CLI entrypoints (`searchkit`, `bounded-search`) | `main()` — funnel stage execution and bounded formatting |
| `src/bounded_search/funnel.py` | 4-step funnel orchestrator | Enforces `exists` -> `count` -> `locate` -> `window` progression; targeted by `mutmut` |
| `src/bounded_search/search.py` | Core search & cap enforcement | Applies 50-result, 100-line, and 250-byte UTF-8-safe caps; targeted by `mutmut` |
| `src/bounded_search/rust_core/fallback.py` | Pure-Python parity backend | Reference engine matching native Rust core; targeted by `mutmut` |
| `src/bounded_search/py.typed` | PEP 561 typing marker | Full typing metadata for Python 3.10–3.14 |
| `src/bounded_search/rust_core/py.typed` | PEP 561 typing marker | Typing metadata for the Rust bridge layer |

## Core Correctness Invariants

1. **Hard Result Cap (`<= 50` results):** `locate` never emits unbounded match lists that blow up agent token budgets.
2. **Hard Line Cap (`<= 100` lines):** `window` slices context strictly within 100 lines around target coordinates.
3. **UTF-8-Safe Byte Cap (`<= 250` bytes/line):** Truncation never splits a multi-byte UTF-8 character across byte boundaries.
4. **Zero Runtime Dependencies:** `dependencies = []` in `pyproject.toml`; pure stdlib fallback requires no external binaries.
5. **Dual-Backend Parity:** The Pure Safe Rust core and `src/bounded_search/rust_core/fallback.py` produce identical bounded results.
6. **Single-Pass Discipline:** Encourages agents to probe `exists` and `count` before pulling file lines into context.

## End-to-End Execution Flow

1. **Parse Request:** Receive pattern, root path, and funnel stage (`exists`, `count`, `locate`, or `window`) via `searchkit` or `bounded-search`.
2. **Guard Scope:** Traverse target directory respecting exclusions and avoiding binary bloat.
3. **Execute Funnel Stage:**
   - `exists`: Stop at first match and return boolean presence.
   - `count`: Aggregate match counts per file without emitting line bodies.
   - `locate`: Collect up to 50 matching `(file, line)` coordinates.
   - `window`: Slice up to 100 lines around requested target with 250-byte UTF-8-safe truncation.
4. **Format Output:** Emit deterministic bounded text or JSON ready for direct LLM context injection.

## Typing, Quality & Verification Gates

- **Type Checking:** `mypy` (`python_version = "3.10"`, `warn_return_any = true`, `warn_unused_configs = true`).
- **Linting & Style:** `ruff` (`line-length = 100`, `target-version = "py310"`).
- **Testing Matrix:** `pytest -W error` across `tests/test_*.py`, `pytest-cov>=5.0.0`, property-based (`hypothesis>=6.100.0`), and `fuzz_long` fuzzing.
- **Mutation Testing:** `mutmut` mutates `src/bounded_search/search.py`, `src/bounded_search/funnel.py`, and `src/bounded_search/rust_core/fallback.py`.
- **Compatibility:** POSIX Linux & macOS, Python 3.10, 3.11, 3.12, 3.13, and 3.14. MIT licensed.

## Performance & Resource Profile

| Stage | Output Bound | Context Cost | Scaling Behavior |
| :--- | :--- | :--- | :--- |
| `exists` | 1 boolean | Minimal (`< 50` tokens) | Early-exit on first hit |
| `count` | File/total counts | Low (`< 500` tokens) | Single pass over tree |
| `locate` | `<= 50` coordinates | Medium (bounded) | Early-stop at cap |
| `window` | `<= 100` lines, `<= 250 B/line` | Strictly capped (`<= 25 KB`) | Direct offset slice |

## AIAG-VDA FMEA (Failure Modes & Effects Analysis)

| # | Failure Mode | Effect | S | O | D | RPN | Mitigation |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | Byte truncation splits multi-byte UTF-8 char | Invalid UTF-8 crash in caller | 8 | 3 | 2 | 48 | UTF-8 boundary-aware truncation + Hypothesis fuzz tests |
| 2 | Uncapped match list on common symbol | Token exhaustion in LLM context | 8 | 2 | 2 | 32 | Hard 50-result cap enforced in `funnel.py` & `search.py` |
| 3 | Rust vs. Python fallback divergence | Different hits across environments | 7 | 2 | 2 | 28 | Parity tests comparing native core and `fallback.py` |
| 4 | Binary or minified file matched | Garbled 250-byte line noise | 5 | 3 | 3 | 45 | UTF-8-safe cap and clean non-text handling |
| 5 | Off-by-one window slice boundary | Missing target line or `>100` lines | 6 | 3 | 2 | 36 | `mutmut` mutation testing on `funnel.py` & `search.py` |
| 6 | Non-existent root path passed to CLI | Unhandled traceback | 4 | 3 | 2 | 24 | Explicit path guard with clean non-zero exit |

## Security & Operational Boundaries

- **Read-Only by Construction:** Never modifies files in the searched repository.
- **Zero Egress:** Strictly local filesystem traversal with no network calls or telemetry.
- **Non-Goals:** `bounded-search` is not a persistent distributed trigram index for multi-gigabyte monorepos (use Zoekt) and not a structural AST pattern matcher (use `ast-grep`).

## Funnel Stage Contracts
- **`exists`:** Returns `true`/`false` presence indicator and stops on first match.
- **`count`:** Returns total match count and file count without emitting line text.
- **`locate`:** Returns at most `50` `(path, line)` coordinates.
- **`window`:** Returns at most `100` lines centered around requested line, truncated at `250` UTF-8-safe bytes per line.

## Dual-Backend Parity Strategy
- Native Pure Safe Rust scanner handles hot-path scanning without `unsafe`.
- `src/bounded_search/rust_core/fallback.py` provides an identical pure-Python stdlib implementation.
- Parity tests run both backends on identical fixtures to guarantee identical counts, coordinates, and UTF-8-safe truncation.

## CLI & Packaging Details
- Console scripts: `searchkit` and `bounded-search` both resolve to `bounded_search.cli:main`.
- Build backend: `setuptools>=75.0.0` (`pyproject.toml` PEP 621/639).
- Zero external runtime dependencies (`dependencies = []`).
- License: MIT (`LICENSE`).
