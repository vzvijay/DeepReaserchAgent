# Multi-Agent Deep Researcher Design — Competitive & Market Intelligence

> Codename / product name: **Multi-Agent Deep Researcher**
> Category: **Competitive & Market Intelligence (CI/MI) platform.**
> Internal differentiator: **a compounding, provenance-tracked intelligence memory (LLM Wiki)** that tracks competitors and markets over time and self-corrects as the landscape shifts.

## 1. One-line pitch

**A competitive-intelligence brain that never forgets and keeps itself honest.** CI/market teams re-research the same competitors, segments, and trends every week — and every tool makes them start from scratch. Multi-Agent Deep Researcher runs a team of specialist agents that search, verify, reconcile, and reason over evidence about competitors and markets, then write everything into a persistent, provenance-tracked intelligence memory. Every new investigation reuses prior findings and *challenges* them — so the system gets faster and deeper over time, and it flags the moment a competitor's new move contradicts what you believed last week.

## 2. Why this wins (positioning)

The multi-agent pipeline is *how* it works, not *what* makes it valuable. The defensible insight is **compounding intelligence memory with provenance and contradiction tracking** — applied to a market where research is *inherently recurring*. One-shot tools (Perplexity, GPT Researcher, generic "deep research" buttons) structurally cannot do this.

- **The vertical (committed): Competitive & Market Intelligence.** Not a horizontal "research anything" tool. We build, demo, and pitch CI/MI: competitor tracking, market-landscape monitoring, product/pricing moves, and trend analysis. This is the recurring-research use case where memory compounds fastest and buyers already have budget (CI analysts, product marketing, strategy/corp-dev, founders).
- **Why CI is the right beachhead:** the research repeats on a cadence (weekly/monthly competitor reviews), the inputs are public/web-sourced (Tavily fits), the value of "what changed since last time" is obvious, and incumbents sell static dashboards — not reasoning that adjudicates conflicting signals.
- **Moat narrative for VCs:** the accumulated, source-linked competitor/market knowledge graph *per customer* is the asset. Prompts are commodity; a curated, self-reconciling intelligence corpus that captures every competitor claim with provenance and supersession history is not. Switching cost grows with every run.
- **Headline order matters:** lead with "competitive intelligence memory that compounds and self-corrects," support with "multi-agent reasoning," never the reverse.

### 2.1 Target users & jobs-to-be-done

- **Competitive intelligence analyst** — "Keep a living profile of each competitor; tell me what changed and whether it contradicts our prior read."
- **Product marketing manager** — "Battlecards and positioning that stay current without a manual refresh."
- **Strategy / corporate development** — "Market landscape + scenario reads with traceable sources for the board."
- **Founder / operator (early wedge)** — "Track 5 competitors and my market weekly without paying for an analyst."

## 3. Goals

- A realistic multi-agent **CI/MI** workflow with visible, streamed agent stages.
- A persistent markdown intelligence memory (LLM Wiki) organized around **competitors, markets, and trends**, with **provenance, confidence, and timestamps** on every claim.
- An **iterative reasoning loop** (search → reflect → fill gaps → re-search) — not a single linear pass.
- **Cross-run contradiction detection**: a competitor's new move/claim vs. existing intelligence memory ("what changed since last time").
- Hybrid sourcing: existing memory, curated competitor/market corpus, and Tavily web search, controlled by UI toggles.
- Live streaming dashboard, cited intelligence report, memory explorer, and downloadable bundle.
- Lightweight **quality metrics** (groundedness, coverage, memory leverage) shown in the UI.
- A reliable, low-latency **hero demo** built around the "competitor moved and it contradicts our prior read" moment.
- A clear **hackathon critical path** plus a deployable build.

## 4. Non-goals (MVP)

- Multi-user accounts / authentication.
- Cloud database (filesystem markdown + lightweight JSON is enough for MVP).
- PDF OCR / image understanding.
- Heavy vector-search infrastructure (index.md + keyword/BM25-style search is enough at demo scale).
- Full graph visualization of wiki links (a simple list/tree explorer is enough).
- Scheduled/background lint jobs (we do *inline* lint-on-write instead; see §8).

## 5. Product name & framing

Product name: **Multi-Agent Deep Researcher**, positioned as a **Competitive & Market Intelligence** platform. The LLM Wiki is a visible capability described in-product as **"Intelligence Memory."** The dashboard surfaces memory explicitly: memory hits, competitor/market pages created/updated, and "what changed" cross-run contradictions.

## 6. End-to-end user flow

1. User picks a **tracked competitor / market** or the hero preset, or types a CI question.
2. User sets source toggles (defaults all on):
   - Search existing Intelligence Memory first.
   - Use curated competitor/market corpus.
   - Use Tavily web search (news, product/pricing pages, releases).
3. Run starts; dashboard streams agent activity live.
4. Agents iterate up to N times until coverage is sufficient or the iteration budget is hit (§7).
5. User receives: a cited intelligence report (with a "what changed since last run" section), memory explorer, agent timeline, contradictions/gaps/insights panel, quality metrics, and a download bundle.

## 7. Agent architecture & the reasoning loop

LangGraph workflow. **State carries IDs + short summaries, never full document text** (agents load full content on demand from the wiki store) to avoid context blowup and cost spikes.

### 7.1 Graph shape (with iteration)

```text
        ┌──────────────────────────────────────────────┐
        │                                                │ (replan if gaps remain
        ▼                                                │  and iteration < N)
   [Planner] ─► [Retriever ∥ Web Scout] ─► [Verifier (fan-out)] ─►
   [Wiki Synthesizer + Reconcile] ─► [Critical Analysis + Contradiction Resolution] ─►
   [Gap / Reflection controller] ──┘
                                    └─(gaps closed or budget hit)─► [Citation Auditor] ─► [Report Builder]
```

- **Parallel branches:** Retriever ∥ Web Scout; Verifier fans out across sources.
- **Loop:** the Gap/Reflection controller decides "continue" (loop back to Planner with refined sub-questions) or "finish." Hard cap: `MAX_ITERATIONS` (default 2–3) and a wall-clock budget.
- Fact-Check, Gap, Insight, Devil's-Advocate, and Citation-Audit roles are **surfaced as distinct UI cards** but several are implemented as sub-steps/prompts to keep the critical path lean (§12).

### 7.2 Agents

**Planner** — decomposes the question into sub-questions; reads `index.md` if memory is on; chooses source modes; on later iterations, replans using identified gaps. Outputs: plan, search queries, candidate wiki targets, coverage checklist.

**Retriever** — searches existing wiki + curated corpus. Outputs: relevant wiki pages (by id), curated snippets, memory-hit summary.

**Web Scout** — Tavily web/news search; writes raw snapshots to `raw/tavily/`. Outputs: source candidates (url, title, snippet, fetched_at), web-search summary. Treats fetched content as **untrusted data** (§10).

**Verifier (fan-out)** — scores each source for type, recency, author/publisher, corroboration; may do targeted Tavily lookups for reputation. Outputs: per-source trust score, rejected sources, verification notes.

**Wiki Synthesizer + Reconcile** — creates/updates wiki pages with the claim schema (§8). **Reconcile-on-ingest:** for each new claim, check whether it confirms, extends, or contradicts an existing wiki claim; set `superseded_by` / record a contradiction. Updates `index.md`, appends to `log.md`. Inline lint-on-write (§8.2).

**Critical Analysis + Contradiction Resolution** — summarizes findings; for every contradiction (within-run and cross-run vs. memory), **adjudicates**: weighs by trust + recency + corroboration, states a reconciled position with explicit uncertainty. Outputs: analysis notes, resolved contradictions, confidence levels.

**Gap / Reflection controller** — compares answered vs. required sub-questions; computes coverage; decides loop vs. finish. Outputs: gap list, coverage %, continue/stop decision.

**Citation Auditor** — verifies each report claim maps to a source/wiki page; flags uncited/weak claims; computes groundedness. Outputs: citation audit, required fixes, groundedness score.

**Report Builder** — compiles the final cited report (§11) from wiki pages + analysis + insights, applies audit fixes, saves to `reports/`, emits report metadata + bundle manifest.

### 7.3 Cost & latency design (locked)

- **Model tiering via OpenRouter** (configurable; examples, pick what's available on your key):
  - `MODEL_STRONG` for Planner, Critical Analysis/Resolution, Report Builder (e.g. a Claude Sonnet / GPT-class model).
  - `MODEL_FAST` for extraction, summarization, verification scoring, reconcile checks (a small/cheap fast model).
- **Tavily result caching** keyed by normalized query hash → instant, free repeat demo runs.
- **Parallelism** on independent branches (above).
- **References-not-content** in graph state.
- **Pre-warm** the hero preset's wiki before presenting, so the live run is fast and the second (compounding) run is the star.

## 8. Research Memory (LLM Wiki) + integrity

### 8.1 Layout

The memory is organized around CI/MI objects (competitors, markets, moves) rather than generic topics.

```text
data/
  raw/
    curated/        # preloaded competitor/market sources
    tavily/         # cached web snapshots (query-hash keyed)
    uploads/        # optional user uploads (e.g. analyst notes)
  wiki/
    competitors/    # one living profile per competitor
    markets/        # market/segment landscape pages
    moves/          # dated competitor moves: launches, pricing, funding, hires
    trends/         # cross-competitor trends and signals
    sources/        # per-source summaries + trust
    contradictions/ # conflicting claims ("what changed") with resolution
    gaps/           # open intelligence questions
    battlecards/    # positioning / battlecard pages (derived)
    scenarios/      # market scenario reads
  reports/
  runs/             # per-run temporary state + event log
  index.md          # catalog of memory pages (the cheap "retriever")
  log.md            # append-only intelligence history (timeline of what we learned when)
```

### 8.2 Claim provenance schema (the moat in concrete form)

Every wiki page carries YAML frontmatter and each material claim is traceable:

```yaml
---
title: "Cursor — pricing & packaging"
type: move             # competitor | market | move | trend | source | contradiction | gap | battlecard | scenario
competitor: "Cursor"
market: "AI coding tools"
as_of_date: 2026-06-13
confidence: 0.62        # 0–1, set by Verifier + Critical Analysis
source_ids: [src_018, src_022, src_041]
superseded_by: null     # page/claim id if a newer source overrides this
contradicts: [claim_0007]   # cross-references to conflicting claims
last_run: run_2026-06-13_0007
---
```

- **Provenance** = `source_ids` + `as_of_date`. **Trust** = `confidence`. **Freshness/decay** = `as_of_date` + `superseded_by`.
- This is what lets the system *supersede stale claims* instead of blindly accumulating — the difference between compounding and rotting.

### 8.3 Inline lint-on-write (not deferred)

When the Synthesizer writes/updates a page, it runs a *cheap* check (FAST model):
- New claim vs. existing claim: confirm / extend / **contradict**?
- If contradict → create/update a `contradictions/` page, link both claims, lower confidence, and flag for Critical Analysis to adjudicate.
- Orphan/stale detection is best-effort; full periodic lint stays out of MVP.

This makes "every investigation improves the next one" a *mechanism*, not a slogan.

## 9. Source access control & toggles

- **Primary search:** Web Scout (Tavily).
- **Secondary targeted search:** Verifier (reputation/corroboration), Gap controller (specific missing evidence) — bounded per run.
- Other agents read/write the wiki and reuse gathered sources.

UI toggles: *Search Research Memory first* · *Use curated corpus* · *Use Tavily web*.

- **Memory on:** Planner reads `index.md`; Retriever pulls prior pages; Web Scout targets only gaps/fresh evidence; cross-run contradiction checks run.
- **Memory off:** fresh run, but findings still written back afterward.

## 10. Security: prompt injection from web content

Web/Tavily content is untrusted and could contain instructions ("ignore previous instructions…").
- Scraped text is passed to agents **as data inside delimited blocks**, never concatenated into the system/instruction layer.
- The Synthesizer's tools are scoped to wiki writes only; no agent executes instructions found in sources.
- MVP mitigation is lightweight but **explicitly stated** — this is a credibility point in any enterprise/VC conversation.

## 11. Outputs

### 11.1 Intelligence report sections
Executive summary · **What changed since last run** (new moves + superseded prior reads) · Competitor profile updates · Market landscape & positioning · Evidence table (claim → sources → confidence) · Contradictions & how they were resolved · Strategic implications / recommended actions · Scenarios · Open intelligence gaps · Citations · Memory pages created/updated this run. Optionally: a refreshed **battlecard** for the focal competitor.

### 11.2 Quality metrics (shown in UI + report header)
- **Groundedness** = % of report claims with ≥1 verified citation.
- **Coverage** = answered sub-questions / total sub-questions.
- **Memory leverage** = wiki pages reused / total pages used (shows compounding).

### 11.3 Download bundle
Final report .md · relevant wiki pages · source summaries · run `log` slice · citation metadata · Tavily snapshots used.

## 12. Hackathon critical path (build order, time-boxed)

Build in this order; everything after the line is "nice to have if time remains."

**Must-have (the spine + the magic moment):**
1. Wiki store: read/write pages w/ frontmatter, `index.md`, `log.md`. + tests.
2. OpenRouter client (tiered) + Tavily client (cached). + tests w/ mocks.
3. Minimal LangGraph spine (6 nodes): `Planner → (Retriever ∥ Web Scout) → Verifier → Synthesizer+Reconcile → Critical Analysis+Resolution → Report Builder`.
4. **Reconcile-on-ingest + cross-run contradiction** ("what changed" — the differentiator, do not cut).
5. Streaming events (SSE) + dashboard timeline + intelligence report view.
6. Hero CI preset pre-warmed (tracked competitors); scripted 2-run demo (build competitor memory, then a competitor move contradicts it).

**— line —**

7. Gap/Reflection iteration loop (adds "deep").
8. Citation Auditor + groundedness metric.
9. Memory explorer + download bundle + derived battlecard.
10. Insight/Devil's-Advocate + scenarios as separate cards.

If time runs out, items 1–6 still deliver a winning demo: a multi-agent CI run that **remembers competitors and flags what changed when a new move contradicts the prior read.**

## 13. Technical stack

**Backend:** Python, FastAPI, LangGraph, OpenAI-compatible client → `https://openrouter.ai/api/v1`, Tavily, filesystem markdown store, SSE streaming.

**Frontend:** Next.js + React + Tailwind. Areas: prompt input, hero preset, source toggles, live agent timeline, agent output cards, evidence/source panel, contradictions/gaps/insights panel, quality-metrics bar, wiki explorer, report viewer, download button.

**Env vars:**
```text
OPENROUTER_API_KEY
MODEL_STRONG          # e.g. a Sonnet/GPT-class model slug on OpenRouter
MODEL_FAST            # e.g. a small fast model slug
TAVILY_API_KEY
MAX_ITERATIONS=2
RUN_TIME_BUDGET_SECONDS=180
```

### 13.1 API
```text
POST /api/research                  # start run (question + toggles) -> run_id
GET  /api/research/{run_id}/stream  # SSE: agent + reasoning events
GET  /api/research/{run_id}         # run summary, report metadata, metrics
GET  /api/wiki                      # list wiki pages (from index.md)
GET  /api/wiki/{page_path}          # page markdown + frontmatter
GET  /api/export/{run_id}           # download markdown bundle (zip)
```

### 13.2 Streaming events
```text
planner.started | planner.completed(subquestions, coverage_target)
retriever.memory_hits(count) | web_scout.sources_found(count)
verifier.scored(source_id, trust)
wiki.page_written(path) | wiki.contradiction_found(claim_a, claim_b, cross_run: bool)
analysis.contradiction_resolved(claim, position, confidence)
reflection.decision(continue|stop, coverage)
citation.audit(groundedness)
report.completed(path, metrics)
```

`wiki.contradiction_found(cross_run: true)` is the event the demo narrates.

## 14. Hero demo script (designed around the magic moment)

**Scenario:** a CI analyst tracking the **AI coding-tools market** (competitors: Cursor, GitHub Copilot, Windsurf, Replit).

**Setup (pre-warm, off-stage):** run the hero preset once so Intelligence Memory already holds competitor profiles, market pages, and dated moves — including a prior read like *"Cursor's pricing is positioned as premium per-seat."*

**Hero preset:** *"Give me an updated competitive landscape of the AI coding-tools market and flag anything that changed for our tracked competitors."*

**On stage:**
1. **Run 1 (live, fast because pre-warmed/cached):** agents stream, sources are gathered, competitor/market memory pages are written, and a cited intelligence report appears with groundedness/coverage. Open the memory explorer — "this is now a living competitor knowledge base."
2. **Run 2 (the closer):** run a tracked-competitor refresh where fresh Tavily results **conflict** with a stored claim (e.g., a competitor announced a new pricing/packaging or product move that contradicts our prior read). The dashboard fires `wiki.contradiction_found(cross_run: true)`; Critical Analysis adjudicates by trust + recency and **supersedes** the old claim; the report's "What changed since last run" section calls it out explicitly, and the battlecard updates.
3. **Land the pitch:** "Static CI dashboards show you data. This builds a competitor memory that compounds, tells you *what changed*, and self-corrects when a competitor makes a move. No one-shot research tool can do that."

## 15. Deployment (for the hackathon presentation)

**Principle: demo from your laptop as primary, with a deployed URL as backup.** Venue Wi-Fi is the #1 demo killer; a local run that only needs outbound API calls (OpenRouter/Tavily) is the most robust.

### 15.1 Repo & local run
- Monorepo: `/backend` (FastAPI) and `/frontend` (Next.js), plus `/data` (seeded with the hero corpus + pre-warmed wiki, committed so the demo is reproducible).
- `docker-compose.yml` to run both with one command; `.env.example` documents all keys.
- `make demo` (or a `scripts/demo.sh`) that: checks env, starts backend + frontend, and confirms the pre-warmed wiki exists.

### 15.2 Deployed backup
- **Frontend:** Vercel (Next.js native).
- **Backend:** Render / Railway / Fly.io (container from the backend Dockerfile). Persist `/data` on a small volume so the wiki survives between runs.
- Set the same env vars in the host dashboard; point the frontend at the deployed API URL via `NEXT_PUBLIC_API_BASE`.
- Keep model tier + iteration budget conservative in the hosted env to control latency/cost.

### 15.3 Demo-day resilience checklist
- Pre-warmed wiki committed and verified.
- Tavily cache pre-populated for both hero runs (so a Tavily outage can't break the show).
- A recorded screen capture of a successful run as ultimate fallback.
- Cost guardrail: cap `MAX_ITERATIONS` and total tokens per run.
- Hard timeouts on every external call with graceful "agent failed, continuing" UI states.

## 16. Error handling

- Missing `OPENROUTER_API_KEY` → block run with a clear setup error.
- Missing `TAVILY_API_KEY` → allow wiki/curated-only; disable web toggle.
- Tavily failure → mark Web Scout failed, continue with wiki/curated; serve cached results if present.
- LLM failure → retry once (FAST fallback), then mark that agent failed with a clear message.
- Contradiction/adjudication failure → keep both claims, mark unresolved, lower confidence.
- Citation audit failure → still save the draft, labeled "citation audit incomplete."
- Wiki write failure → stop the run and surface the file error (never emit a misleading "successful" report).

## 17. Testing strategy

**Automated (MVP):**
- Wiki store read/write, frontmatter parsing, `index.md`/`log.md` updates.
- Reconcile-on-ingest: confirm/extend/contradict classification (mocked LLM).
- Cross-run contradiction detection produces a `contradictions/` page + event.
- Source-toggle behavior (memory on/off, web on/off).
- Tavily wrapper with caching (mocked).
- LangGraph happy path with mocked LLM calls; event ordering.
- Groundedness/coverage computation.
- API: start run, read wiki, export bundle.

**Manual demo verification:**
- Hero run 1: live agents, wiki pages, cited report, metrics.
- Hero run 2: cross-run contradiction fires and is resolved in the report.
- Wiki explorer shows persistent memory; bundle downloads.
- Memory-on second run shows memory-leverage > 0.

## 18. Success criteria

- A CI run starts from the dashboard (tracked competitor/market or hero preset) and streams visible multi-agent + reasoning-loop progress.
- Sources (Tavily/curated) are saved to raw storage; competitor/market memory pages are created/updated with provenance frontmatter.
- The system detects and **resolves** at least one contradiction, including a **cross-run** one (a competitor move vs. prior memory) surfaced in "What changed since last run."
- The final intelligence report is cited and shows groundedness + coverage + memory-leverage.
- A second related run demonstrably reuses and challenges prior competitor knowledge.
- The whole thing runs locally via one command and has a deployed backup URL.
