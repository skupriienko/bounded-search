---
name: bounded-search
type: Skill
description: Token-capped search driver executing the mandatory 4-step bounded search funnel (Exist, How much, Which files, What) to eliminate context pollution.
version: 2.0.0
status: stable
tags:
- search
- bounded-search
- token-saving
- context-protection
- searchkit
---

# Bounded Search Funnel (Anti-Wandering & Token-Capped)

High-efficiency, token-conserving repository search protocol. Intercepts runaway context bloat, enforces strict output bounds, and protects the agent's attention window from raw search flooding.

---

## 🛑 The Core Problem: Search-Induced Context Pollution

Traditional agent grep tools dump hundreds of matching lines into the prompt context. This causes:
1. **Attention Saturation:** The LLM loses track of primary task instructions (the "lost in the middle" effect).
2. **Context Window Inflation:** Massive token consumption without semantic insight.
3. **Poisoning from Non-Code Blobs:** Accidental ingestion of minified JS, SVG paths, database dumps, or lockfiles that consume tens of thousands of tokens in a single tool call.

---

## 🔍 The Mandatory 4-Step Bounded Funnel

Every code search or investigation MUST proceed sequentially through these four stages:

```
Query / Pattern
      │
      ▼
[ Step 1: Exist? ] ──► Exit code only (0 or 1) | Tokens: 0
      │ (Found: Exit 0)
      ▼
[ Step 2: How Much? ] ──► Match count aggregation | Tokens: ~5
      │
      ├─► If Count > 50: ⚠️ HALT! Narrow with glob or directory.
      ▼ (Count <= 50)
[ Step 3: Which Files? ] ──► File paths list only (max 50) | Tokens: ~50
      │
      ▼
[ Step 4: What? ] ──► Bounded window read (max 100 lines, 250 bytes/line cap)
      │
      ▼
[ Surgical Action / Edit ]
```

### CLI Tool Usage:
```bash
# Step 1: Exist?
searchkit exists --query "AuthManager" --path "src"

# Step 2: Count?
searchkit count --query "AuthManager" --path "src"

# Step 3: Locate?
searchkit locate --query "AuthManager" --path "src"

# Step 4: Window?
searchkit window --path "src/auth.py" --start 1 --lines 50
```
