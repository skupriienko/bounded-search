# bounded-search — Architecture

`bounded-search` enforces a deterministic 4-step search funnel (`exists -> count -> locate -> window`) capped at 50 results, 100-line slices, and 250-byte UTF-8-safe lines to protect LLM context windows from unbounded grep output.

## System Topology

```text
Query (query, path, glob, regex)
  -> BoundedSearchFunnel (exists -> count -> locate -> window)
  -> Dual Scanner Backend:
       - Rust (bounded-search-rs): #![forbid(unsafe_code)], zero external crates,
         persistent length-prefixed stdin/stdout worker
       - Python fallback: 1:1 parity for regex & worker-absent environments
  -> floor_char_boundary() UTF-8 safe 250-byte line truncation
  -> CLI (`searchkit exists|count|locate|window|funnel`) / Python API
```

## Key Design Decisions

1. **4-Step Bounded Funnel:** Caps discovery at 50 matching paths with an overflow sentinel and slices windows to at most 100 lines / 250 bytes per line.
2. **UTF-8 Boundary Safety:** `floor_char_boundary()` backs off to a valid UTF-8 leading byte before slicing at 250 bytes so multi-byte characters are never corrupted.
3. **Pure-Safe Rust Worker:** Zero external crates and `#![forbid(unsafe_code)]` over a persistent length-prefixed stdio pipe.

## Failure Modes & Mitigations (FMEA)

| Failure Mode | Impact | Mitigation |
| :--- | :--- | :--- |
| Unbounded match list floods context | LLM truncation / cost spike | Hard cap of 50 paths + overflow sentinel |
| Minified single-line bundle | Context overflow on single line | 250-byte per-line cap with `floor_char_boundary()` |
| Multi-byte UTF-8 split | Invalid UTF-8 crash downstream | Back off to valid leading byte before slicing |
| Rust worker unavailable | Runtime error | Automatic 1:1 pure-Python fallback |

See also: [spec.md](spec.md), [ARCHITECTURE_AND_RATIONALE.md](ARCHITECTURE_AND_RATIONALE.md), and [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md).

# Architecture: bounded-search

This document defines the dual-plane architecture, data flow, parity contract, operational invariants, and AIAG-VDA Failure Mode and Effects Analysis (FMEA) for `bounded-search`.

## 1. System Overview

`bounded-search` separates deterministic control-plane orchestration (zero-runtime-dependency Python `>=3.10`) from optional hot-path data-plane execution (Pure Safe Rust `#![forbid(unsafe_code)]` with exact pure-Python fallback).

## 2. End-to-End Pipeline

```text
  Caller (CLI / Python API / Stdio MCP)
                 |
                 v
  [Stage 1] Input Validation & Canonical Normalization
                 |     - Strict type/schema validation
                 |     - Control-byte & path-traversal guards
                 v
  [Stage 2] Deterministic Core Engine
                 |---> Optional Pure Safe Rust Worker (#![forbid(unsafe_code)])
                 |---> Pure-Python Reference Fallback (1:1 parity)
                 v
  [Stage 3] Structured Output & Verification Receipt
                 |     - Deterministic JSON ordering
                 |     - Reproducible exit codes (0 pass / non-zero fail)
                 v
  Downstream CI/CD Gate, Agent Harness, or Operator
```

## 3. Dual-Plane Parity Contract

1. **Zero mandatory runtime dependencies:** `pyproject.toml` keeps `dependencies = []` on the Python control plane.
2. **Bit-for-bit fallback parity:** Whenever a Rust worker binary is absent or disabled, the pure-Python fallback returns semantically identical results for shared golden fixtures.
3. **Fail-closed safety:** Invalid inputs, malformed payloads, or out-of-range parameters raise explicit typed errors or return non-zero exit codes rather than silently degrading.

## 4. Verification Pyramid

| Tier | Scope | Guarantee |
| :--- | :--- | :--- |
| Unit | Core functions, parsers, validators | Deterministic edge-case correctness |
| Integration | CLI, API, MCP, and fallback paths | End-to-end contract parity |
| Property | Randomized valid/invalid inputs | Idempotence & invariant preservation |
| Security / Fuzz | Malformed / hostile inputs | Zero unhandled crashes or injections |
| Documentation | `README.md` + `docs/*.md` | Reader-first accuracy & zero drift |

## 5. AIAG-VDA Failure Mode & Effects Analysis (FMEA)

| Failure Mode | Potential Effect | Root Cause | Severity | Mitigation | Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Malformed input payload | Incorrect verdict or crash | Missing boundary check | High | Strict schema & type validation | Unit + fuzz tests |
| Rust/Python plane drift | Divergent outputs | Unsynced edit in one plane | High | Shared golden-fixture parity tests | CI parity gate |
| Worker binary missing | Slightly higher latency | Release crate not built | Low | Automatic pure-Python fallback | Fallback test |
| Unbounded input size | Memory/CPU exhaustion | No ceiling on input | High | Explicit size limits & timeouts | Stress/edge test |
| Non-deterministic ordering | Flaky CI receipts | Unsorted dicts/sets | Medium | Canonical sorted-key serialization | Property test |
| Doc/API drift | Operator misuse | Undocumented flag change | Medium | Automated doc quality audit | `audit_doc_quality.py` |

## 6. Operational Constraints

- Local-first, offline-safe execution with no mandatory external SaaS calls.
- Explicit exit codes and JSON output modes for CI/CD integration.
- No `unsafe` Rust blocks and no hidden global mutable state.

## 7. Related Documentation

- [README](../README.md)
- [Competitive Research](COMPETITIVE_RESEARCH.md)
