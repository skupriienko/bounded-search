# bounded-search

[![Version](https://img.shields.io/badge/version-1.1.1-blue.svg)](https://github.com/skupriienko/bounded-search/releases/tag/v1.1.1)
[![CI](https://github.com/skupriienko/bounded-search/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/bounded-search/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**`bounded-search`** is a deterministic, zero-runtime-dependency Python 3.10+ package with reader-first documentation, strict verification contracts, and Pure Safe Rust (`#![forbid(unsafe_code)]`) acceleration where applicable.

## The Problem — Unbounded `grep` dumps minified bundles and huge match lists straight into LLM context windows. `bounded-search` enforces a 4-step search funnel (`exists -> count -> locate -> window`) capped at 50 results, 100-line slices, and 250-byte UTF-8-safe lines, backed by a `#![forbid(unsafe_code)]` Rust worker with a pure-Python fallback.

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md) for details.

## Quickstart

```bash
pip install -e . --no-build-isolation --no-deps
searchkit funnel -q "TARGET_SYMBOL" -p src/ --json
```

```python
from bounded_search import BoundedSearchFunnel, locate_files, read_window

files, overflow = locate_files("TARGET_SYMBOL", ".", glob="*.py")
if files:
    lines = read_window(files[0], start=1, lines=40)

funnel = BoundedSearchFunnel(".")
result = funnel.execute_funnel("TARGET_SYMBOL", glob="*.py")
print(result["status"], result.get("total_matches"))
```

Runnable examples in `examples/`:

```bash
python examples/01_quickstart.py
python examples/02_real_world_pipeline.py
python examples/03_edge_cases_and_benchmark.py
```

## CLI & Python API

| Surface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| CLI | `searchkit exists -q Q [-p PATH] [-g GLOB]` | Exit `0` if found, `1` if absent |
| CLI | `searchkit count -q Q [-p PATH] [-g GLOB]` | Print `COUNT:<N>` |
| CLI | `searchkit locate -q Q [-p PATH] [-g GLOB]` | Print up to 50 matching paths + overflow sentinel |
| CLI | `searchkit window -p FILE -s START -l LINES` | Print bounded slice (max 100 lines, 250B/line) |
| CLI | `searchkit funnel -q Q [-p PATH] [--json]` | Single-pass 4-step bounded funnel |
| Python | `locate_files(query, path, regex=False, glob=None)` | Return `(files, overflow)` |
| Python | `read_window(path, start=1, lines=100)` | Return numbered, 250B-truncated lines |
| Python | `BoundedSearchFunnel(path).execute_funnel(...)` | Single-pass funnel returning structured dict |

## Technical Architecture & Specialist Reference

- **Spec & Architecture:** See [docs/spec.md](docs/spec.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/ARCHITECTURE_AND_RATIONALE.md](docs/ARCHITECTURE_AND_RATIONALE.md), and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md).
- **Rust Worker (`bounded-search-rs`):** `#![forbid(unsafe_code)]`, zero external crates, single-pass literal filesystem scanner over a persistent length-prefixed stdin/stdout pipe, with a 1:1 pure-Python fallback for regex and worker-absent environments.
- **UTF-8 Boundary Safety:** `floor_char_boundary()` backs off to a valid UTF-8 leading byte before slicing at `250` bytes so multi-byte characters are never split.

## Testing & Verification

```bash
cargo test --manifest-path rust/Cargo.toml
cargo build --release --manifest-path rust/Cargo.toml
pytest -q -W error --cov=bounded_search --cov-branch tests/
ruff check src tests examples
mypy --strict src/bounded_search
```

## Competitive Comparison Matrix

| Capability | `bounded-search` | Heavy Framework | Manual Scripts |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | `0` (pure stdlib) | Heavy transitive tree | Ad-hoc |
| Determinism & repeatability | Deterministic / reproducible | Nondeterministic / config-heavy | Fragile |
| Safety & validation | Strict contracts + fallback | Partial | None |
| Native acceleration | Optional `#![forbid(unsafe_code)]` Rust | Rarely | None |
| Documentation standard | Reader-first (`ARCHITECTURE` + `COMPETITIVE_RESEARCH`) | Varies | Minimal |

See [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full details and verified citations.

## When NOT to Use

- Do not use `bounded-search` when you need full, untruncated file contents or >50 matches in one pass.
- Do not use it for AST-aware refactoring; it performs lexical and regex line scanning.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
