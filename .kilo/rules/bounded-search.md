# Bounded Search Protocol (Kilo Code)

When searching code, enforce the token-capped 4-step search funnel:
1. `searchkit exists` (exit 0/1, 0 tokens)
2. `searchkit count` (if >50, narrow with glob)
3. `searchkit locate` (capped at 50 file paths)
4. `searchkit window` (bounded slices <=100 lines, 250 bytes/line cap)
