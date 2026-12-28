# Competitive Research: `bounded-search`

## Executive Summary

Modern AI coding agents (Claude Code, Aider, Cursor, SWE-agent) rely on **search funnels** rather than dumping entire repositories into million-token context windows, because unbounded `grep` output causes token exhaustion and attention dilution. Industry-standard binaries—**ripgrep (`rg`)**, **ast-grep (`sg`)**, and **Zoekt**—deliver raw search speed, structural matching, and trigram-indexed monorepo scale, respectively. `bounded-search` (`searchkit` / `bounded-search`) complements them by enforcing **hard, UTF-8-safe, token-bounded 4-step funnel caps** (`exists` -> `count` -> `locate` -> `window`, `<=50` results, `<=100` lines, `<=250` bytes/line) with zero runtime dependencies.

## Key Research Findings (Cited)

1. **ripgrep (`rg`), ast-grep (`sg`), and Zoekt serve distinct layers of agent code search.** `rg` (MIT/Unlicense) handles unindexed literal/regex search; `sg` (MIT) performs on-the-fly Tree-sitter structural matching; `Zoekt` (Apache-2.0) maintains persistent positional trigram indexes for sub-second monorepo search ([menuagentic.com](https://menuagentic.com/), [xerj.org](https://xerj.org/)).
2. **Unbounded grep output exhausts agent token budgets and pollutes attention.** Common symbol names return thousands of irrelevant lines across tests, docs, and comments; modern harnesses emphasize bounded schemas and staged discovery over raw line dumps ([reddit.com](https://www.reddit.com/), [habr.com](https://habr.com/)).
3. **Russ Cox pioneered trigram inverted indexes for sub-second regex code search.** By extracting 3-byte trigrams from regex queries and intersecting posting lists before running RE2, Google Code Search reduced candidate files by 100x+ ([swtch.com](https://swtch.com/~rsc/regexp/regexp4.html)).
4. **Zoekt extends trigram indexing with positional byte offsets and sharding.** Storing exact trigram offsets enables fast phrase-distance evaluation and sub-50ms parallel queries across multi-gigabyte codebases ([thomastay.dev](https://thomastay.dev/)).
5. **Leading coding agents use staged search funnels evaluated on SWE-bench / Terminal-Bench.** SWE-agent (`open`, `goto`, `search_grep`), Aider (tree-sitter repo maps), and Cursor (hybrid embeddings + IDE state) show that cost per task and redundant search calls are primary efficiency metrics ([morphllm.com](https://morphllm.com/), [benched.ai](https://benched.ai/), [seoscout.co](https://seoscout.co/)).
6. **Zero-dependency Rust-accelerated CLIs minimize agent harness friction.** Pairing a Pure Safe Rust core with a pure-Python stdlib fallback ensures predictable cross-platform execution without external index daemons.

## Competitor Profiles

### 1. `ripgrep` (`rg` — BurntSushi)
- **Architecture:** Line-oriented, unindexed Rust binary supporting literal strings, regexes, and `.gitignore` filtering (MIT / Unlicense).
- **Strengths:** Fastest raw unindexed text search on developer laptops; universal default in AI coding agents.
- **Limitations:** Output is unbounded by default unless callers carefully wrap flags (`-l`, `-c`, `head`, `cut`), which risks splitting multi-byte UTF-8 lines or blowing context windows.

### 2. `ast-grep` (`sg`)
- **Architecture:** Tree-sitter on-the-fly structural AST pattern matcher in Rust (MIT).
- **Strengths:** Finds code shapes (e.g., async functions without error handling) with far fewer false positives than regex.
- **Limitations:** Requires grammar parsing per language and does not enforce a staged `exists`/`count`/`locate`/`window` token-budget contract.

### 3. `Zoekt` (Sourcegraph)
- **Architecture:** Persistent sharded positional trigram inverted index in Go (Apache-2.0).
- **Strengths:** Sub-50ms ranked regex and Boolean queries across thousands of repositories and multi-gigabyte monorepos.
- **Limitations:** Requires building and maintaining an on-disk index service; overkill for single-repo agent loops.

### 4. `SWE-agent` / `Aider` Repo-Map Search Loops
- **Architecture:** Agent-harness wrappers combining shell commands (`grep`, `open`, `goto`) or tree-sitter repository maps.
- **Strengths:** Tightly integrated with LLM edit loops and benchmarked on SWE-bench.
- **Limitations:** Coupled to a specific agent framework rather than packaged as a standalone zero-dependency MIT CLI/SDK.

## Competitive Comparison Matrix

| Dimension | `bounded-search` | `ripgrep` (`rg`) | `ast-grep` (`sg`) | `Zoekt` | Raw `grep` | Agent Embeddings/RAG |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Hard Result Cap (`<=50`)** | **Built-in** | Manual flag | Manual | Configurable | Manual | Top-k |
| **Hard Line Cap (`<=100`)** | **Built-in** | Manual | Manual | Configurable | Manual | Chunk-based |
| **UTF-8-Safe Byte Cap (`<=250 B`)** | **Built-in** | No | No | No | No | Token-based |
| **4-Step Funnel (`exists->window`)** | **First-class** | Ad-hoc flags | No | No | Ad-hoc flags | No |
| **Persistent Index Required** | **No** | No | No | Yes (trigram) | No | Yes (vector DB) |
| **Structural AST Matching** | No | No | **Yes** | Limited | No | No |
| **Multi-GB Monorepo Scale** | Single-repo | Fast local | Local | **Sub-50ms** | Slow | Scalable |
| **Runtime Dependencies** | `dependencies = []` | Single binary | Single binary | Go server | OS built-in | Vector DB + LLM |
| **License** | MIT | MIT/Unlicense | MIT | Apache-2.0 | GPL | Varies |

## When Competitors Are Strictly Superior

- **Choose `ripgrep` (`rg`)** for human interactive terminal searching or raw maximum regex throughput when you do not need enforced 4-step UTF-8-safe agent caps.
- **Choose `ast-grep` (`sg`)** when you need structural, syntax-aware queries or AST refactoring rules across multiple programming languages.
- **Choose `Zoekt`** when searching thousands of repositories or multi-gigabyte monorepos where a persistent sharded trigram index delivers sub-50ms latency.
- **Choose BM25 / vector retrieval** when searching natural-language documentation by semantic meaning rather than exact symbols or patterns.

## Verified Primary Sources

1. Regular Expression Matching with a Trigram Index — Russ Cox: https://swtch.com/~rsc/regexp/regexp4.html
2. Zoekt positional trigram index deep dive: https://thomastay.dev/
3. ripgrep vs. ast-grep vs. Zoekt comparison: https://menuagentic.com/
4. Code search engines for AI agents: https://xerj.org/
5. SWE-bench / Terminal-Bench agent evaluation overview: https://morphllm.com/
6. AI coding agent comparison (Claude Code, Aider, Cursor): https://benched.ai/
7. Coding agent benchmarks overview: https://seoscout.co/
8. `modelcontextprotocol/python-sdk` (MCP transport reference): https://github.com/modelcontextprotocol/python-sdk

## Evaluation & Adoption Rubric

| Criterion | Question to Ask Before Adopting `bounded-search` | Target Answer |
| :--- | :--- | :--- |
| **Context Safety** | Are unbounded grep dumps exhausting LLM token limits? | Yes — capped at 50 results / 100 lines / 250 B |
| **UTF-8 Safety** | Could naive byte slicing split multi-byte characters? | Yes — truncation respects UTF-8 boundaries |
| **Zero-Daemon Setup** | Do you need search inside a single repo without running Zoekt? | Yes — zero index service, zero runtime deps |
| **AST Queries Needed** | Do you need syntax-tree shape matching? | No — pair with `ast-grep` (`sg`) |

## Recommended Integration Workflow

1. Default agent code exploration to `bounded-search` / `searchkit`: run `exists` -> `count` -> `locate` before requesting a `window`.
2. Pair with `ast-grep` when a task requires structural syntax matching across functions or classes.
3. Reserve `Zoekt` for organization-wide multi-repository search infrastructure.

## Summary of Differentiators

1. **Deterministic 4-step funnel:** Prevents premature full-file dumps by separating `exists`, `count`, `locate`, and `window`.
2. **Hard triple cap:** Enforces `<= 50` results, `<= 100` lines, and `<= 250` bytes per line.
3. **UTF-8-safe truncation:** Never emits invalid UTF-8 sequences when clipping long minified lines.
4. **Pure Safe Rust + Python parity:** `#![forbid(unsafe_code)]` acceleration backed by `fallback.py`.
5. **Mutation-tested core:** `mutmut` directly audits `search.py`, `funnel.py`, and `rust_core/fallback.py`.
6. **Zero runtime dependencies:** `dependencies = []`, MIT licensed, Python 3.10–3.14 on Linux & macOS.
7. **Dual CLI aliases:** Ships both `searchkit` and `bounded-search`.
8. **Read-only local execution:** Safe for air-gapped and confidential repositories.

## Quick Selection Guide
- **Token-bounded agent search in a single repo** -> `bounded-search` (`searchkit`)
- **Unindexed raw regex speed for humans** -> `ripgrep` (`rg`)
- **Syntax-tree structural patterns** -> `ast-grep` (`sg`)
- **Multi-GB monorepo / multi-repo search** -> `Zoekt`
- **Semantic natural-language retrieval** -> Vector / BM25 index

## Open Questions for Ongoing Evaluation
1. Measuring average token savings per SWE-bench task when enforcing `exists -> count -> locate -> window` vs. raw `rg`.
2. Profiling `searchkit` cap overhead on repositories with deeply nested minified JS/JSON bundles.
3. Verifying Rust vs. Python parity across edge-case Unicode combining marks and emoji grapheme clusters.
4. Standardizing `.gitignore` alignment rules so `bounded-search` matches developer expectations alongside `rg`.
5. Tracking integration metrics in local Stdio MCP coding-agent harnesses.

## Benchmark Context: Code Search Engines & Agent Funnels
| Tool / Architecture | Index Model | Query Latency Profile | Primary Strength |
| :--- | :--- | :--- | :--- |
| **`bounded-search`** | None (single-repo) | Instant early-exit | Hard UTF-8-safe 4-step token caps |
| **`ripgrep` (`rg`)** | None (line-oriented) | Fast local CPU scan | Raw regex throughput + `.gitignore` |
| **`ast-grep` (`sg`)** | None (Tree-sitter) | Parse-time linear | Structural AST shape queries |
| **`Zoekt`** | Sharded positional trigrams | 5–50 ms multi-GB | Monorepo / multi-repo ranked search |
| **Google Code Search (Russ Cox)** | Trigram inverted index | 100x+ candidate cut | Seminal regex trigram design |

## Why Token-Bounded Funnels Outperform Raw Grep in Agents
1. **Predictable Cost Envelope:** Capping `locate` at 50 hits and `window` at 100 lines / 250 bytes prevents single tool calls from blowing session budgets.
2. **Reduced Attention Dilution:** Keeping irrelevant test/doc hits out of the prompt preserves model focus on the target module.
3. **Fail-Safe Encoding:** Multi-byte UTF-8 safety avoids JSON-RPC serialization errors on non-ASCII repositories.
4. **Zero Infrastructure Overhead:** Works in ephemeral CI containers and local dev laptops without deploying Zoekt or vector databases.
5. **Composable with Existing Tools:** Pairs naturally with `ast-grep` for structural edits and `git` for history inspection.
6. **Transparent Trade-Offs:** Explicitly directs monorepo-scale queries to Zoekt and semantic queries to BM25/vector indexes.

## Adoption Checklist
- [ ] Replace raw unbounded `grep -r` tool calls in agent harnesses with `searchkit` / `bounded-search`.
- [ ] Instruct agents to run `exists` and `count` before calling `window`.
- [ ] Keep `ast-grep` available for structural syntax queries.
- [ ] Add `Zoekt` only if searching across dozens or hundreds of large repositories.
- [ ] Monitor token-per-task savings on representative repo debugging workflows.
- [ ] Verify `pytest -W error` and `mutmut` pass on `search.py`, `funnel.py`, and `fallback.py`.
- [ ] Retain MIT license compliance notice in downstream distributions.
