# Retriever Search Improvement — Design Spec

> **Status:** Approved for planning (2026-06-13)
> **Parent product:** Multi-Agent Deep Researcher (CI/MI)
> **Problem:** Intelligence Memory toggle is ON and wiki pages exist, but Retriever returns 0 memory hits for broad/repeat questions (`what is ai`, reinforcement learning) because search uses full-string substring matching and Planner hallucinates slugs.

## Goals

- Repeat or related questions should produce `memory_hits > 0` when relevant wiki pages exist
- Run 2+ should show `memory_leverage > 0` for demo questions
- No new dependencies (no embeddings for v1)
- Hero CI preset must not regress

## Architecture: 3-layer retrieval

1. **Direct question match** — tokenize user question, score all index entries
2. **Token overlap search** — replace naive `q in title` substring
3. **Validated planner targets** — resolve `wiki_targets` against real index slugs

## Non-goals

- Vector/embedding search
- Restructuring `market-src_*` slug naming
- New API endpoints

## Acceptance criteria

- [ ] `"what is ai"` with populated wiki → memory_hits ≥ 1
- [ ] `"reinforcement learning"` → hits pages with RL in title
- [ ] Hero CI question → ≥ 2 hits (regression)
- [ ] All backend tests pass
