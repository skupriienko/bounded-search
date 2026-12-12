# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with secondary CalVer release tracking (`YYYY.MM.DD.N`).

## [1.1.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.1.1] - 2026-12-08

### Added
- Technical specification in `docs/spec.md` covering funnel bounds, CLI subcommands, Rust worker protocol, and UTF-8 invariants.

### Changed
- Updated `pyproject.toml` metadata, `README.md` architecture reference and maintainer section, and synchronized `1.1.1` across Python and Rust manifests.

## [1.1.0] - 2026-11-03 (CalVer: 2026.11.03.1)

### Changed
- Refactored `SearchKit` with OOP design and typed `SearchReport` / `SearchMatch` dataclasses.
- Hardened token-capping sentinels and line-width truncation defenses.
- All 6 stress benchmarks passed under high volume search.

## [1.0.0] - 2026-11-02 (CalVer: 2026.11.02.1)

### Added
- Initial public open-source release of `bounded-search` (Token-Capped 4-Step Search Funnel & Attention Protection (SearchKit)).
- Mandatory 4-step search funnel: exists -> count -> locate -> window.
- Eliminates context dump pollution with strict 250-byte line-width caps.
- Sub-millisecond file scanning on repositories with 20,000+ files.
- Native Kilo Code tool integration and CLI commands.
- Full PEP 517/621 packaging (`pyproject.toml`, `setup.py`, `MANIFEST.in`, `src/*/py.typed`).
- Native Kilo Code / Kilo integration (`.kilo/kilo.jsonc`, `.kilo/rules/`, `.kilocoderules`).
- Developer tooling: Ruff linter, Mypy strict typing, pre-commit hooks, GitHub Actions CI matrix (Python 3.10–3.13).
- Comprehensive stress benchmarks under extreme concurrency (`tests/test_stress.py`).
- One-line deployment script (`install.sh`).
- Permissive MIT License.
