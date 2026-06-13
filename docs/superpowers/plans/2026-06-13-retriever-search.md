# Retriever Search Improvement Implementation Plan

> **Status:** Implemented 2026-06-13

**Goal:** Fix 0 memory hits on repeat/broad questions by improving wiki search and retriever layering.

**Design spec:** `docs/superpowers/specs/2026-06-13-retriever-search-design.md`

## Summary of changes

| File | Change |
|------|--------|
| `backend/app/wiki/index.py` | Token overlap scoring, `search_for_question()`, `known_slugs()` |
| `backend/app/agents/retriever.py` | Question-first search, validated targets, 5 queries × 3 hits, cap 8 |
| `backend/app/agents/planner.py` | `validate_wiki_targets()`, stricter prompt |
| `backend/tests/test_index.py` | AI + RL search tests |
| `backend/tests/test_retriever.py` | Retriever integration tests |

## Verification

```bash
cd backend && pytest -q   # 45 passed
```

Manual: Run `"what is ai"` twice with memory ON → Run 2 should show memory hits > 0.
