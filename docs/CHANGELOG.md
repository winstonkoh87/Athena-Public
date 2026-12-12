# Athena Changelog

> **Last Updated**: 13 December 2026 <!-- 2026-12-13 -->

This document provides detailed release notes. For the brief summary, see the [README](README.md) or [CHANGELOG.md](../CHANGELOG.md).

> **Note**: Versions v1.0–v1.6 predate the v8.x versioning scheme adopted in January 2026. The version jump reflects a complete architectural rewrite, not skipped releases.

---

## [10.0.6 — Maintenance & Hardening Updates] (18 October – 13 December 2026)

### Retrieval, Memory Lifecycle & Evaluation
- **MinMax v2.2 Single-Wave Boot & ONNX Reranker (`boot_status.py`, `search.py`, `reranker.py`)**: Concurrent `<1.0s` boot status bundle, `5.5s` non-blocking interactive vector cap, length-sorted ONNX mini-batch reranking (`MAX_LENGTH=256`, `RERANK_BATCH_SIZE=8`), and self-healing `search_cache_vecs.db`.
- **FTS5 Temporal Decay & `docs/` Indexing (`fts_search.py`, `search.py`)**: Continuous exponential recency decay (`365.25d` half-life in `[0.60, 1.15]`) across episodic sources plus starvation-gated FTS5 OR-backfill and `docs/` indexing.
- **Memory Security & Zero-LLM Lifecycle (`memory/{budgets,dream_verifier,forget,health,learnings}.py`, `core/taint.py`)**: Monotonic inbound taint quarantine, zero-token `expires_at` TTL expiry, `pinned` guardrail immunity, role-scoped startup context budgets, deterministic `/dream` transcript verifier, and `athena memory forget|eval`.
- **Bilateral Calibration, Shrinkage & Pareto Evaluation (`calibration.py`, `bilateral_harvester.py`, `pareto_gate.py`)**: Closed-form linear shrinkage, bilateral operator/AI attribution, multi-substrate evals, and deterministic Pareto evaluation gate (`scripts/pareto_gate.py`).

### Governance, Security & CI Parity
- **Hook Architecture Simplification & `-S -I` Isolation (`block_secrets.py`, `block_ruin.py`, `hook_auto_start.py`)**: Retired Stop hooks in favor of fail-closed PreToolUse `"onFailure": "block"` guards (`-S -I` isolated Python execution), `PostToolUse` single-file diff lint, and `scripts/check_doc_drift.py` CI drift enforcement.
- **CI & Repository Modernization**: Retired EOL Python 3.10 from CI matrix (`3.11`/`3.12`/`3.13`), enforced `sync_version.py --check` across 14 declared surfaces, and upgraded internal Markdown link & heading-anchor verification (`.github/scripts/check_links.py`).

---

## [10.0.6] — Problem-Solving Control Plane, Two-Loop State Machine, & 4-Pillar Positioning Sync (17 October 2026)

### Decision Engine & Frame Ledger Control Plane
- **Ruin Pre-Filter Before VOI Fast-Path (`frame_ledger.py`)**: Wired `max_candidate_ruin_prob` and `reversibility_score` into `validate_frame()` so `VOI == 0` fast-pathing to `ACT` is blocked whenever `max_candidate_ruin_prob > 0.05` (Law #1 hard floor) or `reversibility_score >= 4`.
- **Typed Two-Loop State Machine (`frame_ledger.py`)**: Added `CandidateCluster`, `CommitmentGate` (requiring `kill_criteria` before execution and preserving a typed `fallback_cluster_id` for Loop 2 -> Loop 1 pivot), and `LoopState` (`EXPLORING`, `COMMITTED`, `EXECUTING`, `ITERATING`, `PIVOTING`, `CLOSED`, `ABANDONED`) with a bounded `max_iterations` budget.
- **Multidimensional Risk Vector (`gto_engine.py`)**: Added `RiskDimension` (`FINANCIAL`, `REPUTATIONAL`, `LEGAL`, `RELATIONAL`, `HEALTH`, `OPERATIONAL`, `EPISTEMIC`, `MIXED`, `UNKNOWN`) and `RiskVector` (`composite_ruin_prob`, `dominant_dimension`, `is_acceptable`) to `Option` and `DecisionContext`, replacing single-scalar financial ruin assumptions across heterogeneous domains.
- **RBAC Registration (`permissions.py`)**: Registered `decision_screen` (`read` capability) in `TOOL_CAPABILITIES` and `READ_ONLY_SAFE` allowlists.

### Canonical Positioning & Architecture Documentation
- **4-Pillar Positioning**: Updated canonical identity across all declared surfaces to: *"Local-first memory, decision engine, and governance harness for AI agents — portable across IDEs. Own the state. Rent the intelligence."*
- **4-Pillar Bionic Architecture & SDK Surface (`README.md`)**: Added the 4-Pillar architecture diagram (Pillar 1 Memory & Retrieval, Pillar 2 Decision & Frame Engine, Pillar 3 Governance & Safety Harness, Pillar 4 Portable Control Plane), the "What Ships in the SDK (`src/athena/`)" MCP tool table, and the 3-tier epistemic status table (`code-enforced`, `code-available`, `agent-discretion`).
- **Canonical Metrics Synchronization (`v10.0.6`)**: Reconciled all surfaces (`README.md`, `SPEC_SHEET.md`, `CAPABILITIES.md`, `llms.txt`, `CAPS.json`) to `2,100+` sessions, `587` case studies, `461` protocols (`427` active + `34` archived across `26` categories), `44` active skills, `77` workflows (`56` root + `21` domain), `294` scripts, and `5,475` indexed memory files.

---

## [10.0.5] — FTS5 Query Resilience, Multi-Channel RRF Unification, & IPC Modernization (16 October 2026)

### Memory & Retrieval Substrate
- **Canonical Document-Level RRF Grouping & Lexical Stem Path Pruning (`search.py`)**: Implemented regex-based document identity extraction in `_doc_prefix()` to eliminate false prefix deduplication across distinct documents in the RRF diversity pass. Enriched `collect_filenames()` with module header extraction (first 300 chars) to prevent cross-encoder logit penalties on code paths, added canonical root/stem boosts, and isolated cache under schema `2026-10-15.1`.
- **FTS5 Query Compiler & Syntax Resilience (`fts_search.py`)**: Implemented `compile_fts_query()` to sanitize search queries, quote hyphenated alphanumeric codes (`"CS-101"`), strip syntax-critical operators (`:`, `?`, `*`), and add resilient fallback on `sqlite3.OperationalError`.
- **Corpus Hygiene & Path Exclusion Pruning (`fts_search.py`)**: Pruned noise directories (`raw_data`, `cache`, `self_optimization`, `archive`, `node_modules`, `.venv`, `.git`, `.worktrees`), hidden dotfiles, and large compilation blobs (`graphrag_source_blob.md`, `scripts_compressed.md`) in-place during directory walking, eliminating index noise.
- **RRF Multi-Channel Identity Unification (`search.py`)**: Added `_normalize_rrf_key()` to unify document identity keys across FTS and vector channels to repo-relative paths (`file:...`), normalized raw BM25 scores to [0.2, 1.0], bounded dynamic score modifiers strictly to [0.5, 1.5], and eliminated intra-channel duplicate counting.
- **SearchResult Deserialization Resilience (`models.py`)**: Added explicit `path` attribute and dynamic `**extra` kwargs absorption to `SearchResult` dataclass, preventing deserialization errors during cross-module payload passing.

### Governance & Protocol Integration
- **Server-Side Asymmetric Constraints (`mcp_server.py`)**: Bound FastMCP instructions to server-side Law #1 Ruin Prevention, Epistemic Fidelity (Law #2 & #5 fact-grounding), write-time cross-repo memory scope declarations, and secrecy constraints, enforcing invariants server-side across all calling clients.
- **MCP IPC Modernization (`mcp_server.py`)**: Eliminated `sys.stdout` buffer hijacking in search and context tools via direct `print_output=False` payload returns; integrated `decision_screen` tool for GTO numerical calculation evaluations.
- **Stop Governance Gate Hardening (`stop_governance_gate.py`)**: Purged non-retrieval commands from Law #6 verification, tightened Protocol 509 crisis regex against numeric collisions, added hermetic loop guard tracking, and integrated retrieval receipt verification.
- **CodeQL Security Remediation**: Resolved GitHub CodeQL CWE-20 (alert #47) incomplete URL substring sanitization in stop governance gate with comprehensive AST regression and unit test suite.
- **Canon Citation Shift Tolerance (`verify_canon_citations.py`)**: Added +-10 line shift window tolerance in citation verifier to eliminate false-positive warnings during documentation updates.
- **Gemini 3.8 Model Cascade (`gemini_client.py`)**: Updated model fallback cascade to support `gemini-3.8-flash`.
- **Canonical Metrics Synchronization**: Reconciled all documentation and reference metrics with CAPS.json (426 active protocols / 460 total across 26 categories, 77 workflows [56 root + 21 domain], 44 active skills, 294 scripts, 5,466 memories, 646 test suite passes).

---

## [10.0.4] — Local KV Cache Scaling Harness & Version Gate Synchronization (6 October 2026)

### Local Inference & Cache Benchmarking
- **KV Cache Scaling Harness (`benchmark_kv_cache.py`)**: Added reproducible benchmark harness measuring TTFT, generation throughput (tok/s), and VRAM scaling from 2K to 32K context on local Ollama / llama.cpp engines.
- **Unit & Contract Tests**: Added `tests/test_benchmark_kv_cache.py` verifying CLI contracts, table generation, and zero-mutation guarantees.
- **Inference Scaling Matrix**: Documented empirical ~35x–50x TTFT speedups at 2K zero-touch boot depths across README and docs.

### Build & Release Verification
- **Release Gate Hardening**: Purged stale static version badge in README and synchronized all declared surfaces to pass automated version sync gates.

---

## [10.0.3] — Operational OSINT, Counterparty Risk Inversion, & Decision Receipts Gate (6 October 2026)

### Counterparty Reconnaissance & Due Diligence
- **Operational OSINT Engine (`operational-osint` Skill)**: Added 5-layer counterparty intelligence stack for commercial entity vetting, paid-up capital vs senior floating charges forensics, review sentiment haircuts, and protective OPSEC audits.
- **Protocol 580 (`RSC-580`)**: Codified 100-point counterparty risk audit across statutory standing, review integrity, financial posture, litigation cause books, and physical permanence with contract risk inversion mechanics.
- **`/osint` Workflow**: Added 3-tier cognitive intake funnel (Public Reality -> Exocortex Precedents -> Game-Theoretic Contract Terms) for counterparty screening.

### Governance & Verification Gates
- **GTO Decision Receipts Gate**: Integrated `check_decision_receipts` in `.agent/scripts/hook_stop_verify.py` and `scripts/hook_stop_verify.py` to intercept and verify model engine claims against `.athena/decision_receipts.jsonl`.
- **Formatting & Lint Standards**: Resolved nested conditional checks (SIM102) and redundant sorting allocations (C414) in hook verification scripts.

---

## [10.0.2] — Substrate Reliability, Halfvec HNSW Indexing, & Protocol 509 Safety Gates (30 September 2026)

### Memory & Retrieval Substrate Hardening
- **Consecutive Quota Breaker (Finding L0-1)**: Implemented 5-strike circuit breaker on consecutive `HTTP 429` rate limit responses (`EmbeddingQuotaExhausted`) in `src/athena/memory/vectors.py` to prevent runaway infinite retry loops.
- **Proactive Credit Depletion Interceptor (TD-081)**: Intercepted `HTTP 402` (Payment Required / USD 0 balance) in single and batch embedding queries with actionable terminal alert banners directing operators to Google AI Studio top-up links.
- **Search Cache Isolation & Degraded Result Protection (Finding L2-4)**: Isolated search cache scope via `SEARCH_SCHEMA_VERSION = "2026-09-30.1"`, added `ATHENA_SEARCH_CACHE=off` bypass flag, and blocked caching degraded results when vector channels fail.
- **Uncalibrated Status Badges**: Tagged search results with `[UNCALIBRATED]` and emitted `<athena_grounding quality="degraded" missing="vector">` to prevent optimistic badge inflation during vector degradation.
- **High-Performance Vector Indexing (Migration 018)**: Upgraded Supabase `document_chunks` table with `halfvec(3072)` HNSW indexing under Postgres 17 `pgvector 0.8.0`, reducing vector query execution latency from 11.7s to 895ms (13x speedup).

### Safety Gates & Environment Isolation
- **Protocol 509 Crisis & Life-Safety Enforcement**: Implemented dedicated `.agent/scripts/hook_crisis_gate.py` (`UserPromptSubmit`), wired Stop-side crisis referral verifier in `hook_stop_verify.py`, and broadened colloquial/indirect crisis pattern recognition in `src/athena/core/lambda_scorer.py`.
- **Clean-Environment Law #1 Ruin Protection**: Added stdlib regex floor fallback to `.agent/scripts/security/block_ruin.py` to guarantee fail-closed ruin blocking even when executed under bare POSIX shells (`env -i`).
- **POSIX Interpreter Contract (Finding L0-3)**: Created executable shim `.agent/scripts/athena-py` ensuring consistent virtual environment and package path resolution across all IDE hooks.

---

## [10.0.1] — Deliverable Audit Mode & Multi-Agent Launcher Hardening (29 September 2026)

### Adversarial Review & Deliverable Verification
- **Deliverable Audit Mode**: Codified isolated fresh-context audit protocol for built deliverables (docx, PDF, reports, slides, code artifacts) against specifications and rubrics in `red-team-review/deliverable-audit.md`.
- **Physical Isolation Packet**: Structured pre-audit boundaries excluding answer keys, changelogs, prior audit notes, and author chat logs to eliminate circular confirmation bias.
- **Executed Lenses L1–L6**: Codified active execution verification (spec compliance, zip/XML inspection of compiled outputs, code rerun, data cross-checks, folder inventory reconciliation, and marker rubric simulation).
- **Academic Delivery Pipeline Gate**: Integrated Step 7.5 Deliverable Audit gate into `academic-delivery` skill to enforce compiled deliverable verification prior to sign-off.

### Autonomous Runtime & Self-RSI Hardening
- **Agent CLI Candidate Resolution**: Upgraded `scripts/daily_self_rsi.py` with multi-agent binary detection across `claude`, `agy`, `gemini`, `cursor`, `code`, well-known system paths, and `--agent` flag override.
- **Bounded Queue Backpressure**: Calibrated Self-RSI ticket throttle to active 14-day window (<14d), isolating stale tickets (>14d) for archiving to prevent premature circuit breaker trips.
- **SDK Typing & Quality**: Added type annotations to `src/athena/core/skill_telemetry.py`.

---

## [10.0.0] — Major Architectural Sync & Ledger-Backed Engine Release (28 September 2026)

### Core Engine & Architecture Modernization
- **Ledger-Backed Sync Architecture**: Transitioned the public repository distribution from legacy tag-delta polling to an automated, ledger-tracked state machine with strict drift detection.
- **Fail-Closed GTO Decision Screening**: Upgraded `src/athena/intelligence/gto_engine.py` with `violates_law1`, `derive_ruin_floors`, and fail-closed candidate screening that enforces mandatory veto floors against ruinous actions.
- **Protocol 509 Crisis Life-Safety Gate**: Embedded hard-stop crisis triage into `src/athena/core/lambda_scorer.py` and governance checks with automated Singapore emergency hotline referral (SOS 1-767, IMH 6389 2222, 995) and colloquial idiom filtering.
- **AgentGate Command Interception**: Hardened `src/athena/core/ruin_structured.py` and `src/athena/core/gate_cli.py` to intercept destructive Git commands, subshell nesting, python one-liners, file truncation redirects, and data exfiltration attempts.
- **AST Codebase Graph Engine**: Ported `src/athena/tools/ast_graph.py` for bidirectional caller-callee resolution, symbol dependency tracking, and dead code detection.
- **Local FTS5/BM25 Keyword Engine**: Ported `src/athena/tools/fts_search.py` providing fast SQLite full-text search over markdown memory corpus.
- **Evaluator Calibration**: Un-flattered RAG evaluation in `evaluator.py` using strict exact stem matching to eliminate optimistic baseline inflation.
- **Sentinel Governance Resilience**: Patched unhandled urllib exceptions in `.github/scripts/sentinel.py` to ensure graceful fallback to rule-based triage on network or model latency.

### Upstream Reconciliation & Layout Deduplication
- **Adopted Public-Side Work**: Reconciled 15 distributed modules into upstream private tracking (`edge_node.py`, `sandbox.py`, `sessions_rpc.py`, `skill_nudge.py`, `skill_telemetry.py`, `athena_tui.py`, `athena_client.py`).
- **Deduplicated Script Layout**: Cleaned up duplicated files between `.agent/scripts/` and `examples/scripts/`.
- **Test Suite Expansion**: Added 13 new test suites across AST graph, FTS search, GTO engine, Lambda scoring, crisis gate, and AgentGate command security, bringing the green test suite to 43 test modules (590+ tests).

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (28 September 2026)

### 2026-09-28 — Full Synchronized Digital Portfolio Refresh
- **CAPS Refresh**: Updated canonical counts to 2026-09-28 actuals — 422 active protocols (456 total across 26 categories), 43 active skills, 75 workflows (55 root, 20 domain), 285 scripts, 5,043 memories, 199 canonical entries, 503 case studies.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.
- **Privacy Verification**: Zero privacy blocklist violations across all public-facing surfaces.

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (27 September 2026)

### 2026-09-27 — Full Synchronized Digital Portfolio Refresh
- **CAPS Refresh**: Updated canonical counts to 2026-09-27 actuals — 422 active protocols (456 total across 26 categories), 43 active skills, 75 workflows (55 root, 20 domain), 285 scripts, 5,015 memories, 199 canonical entries, 503 case studies.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.
- **Privacy Verification**: Zero privacy blocklist violations across all public-facing surfaces.

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (25 September 2026)

### 2026-09-25 — Full Synchronized Digital Portfolio Refresh
- **CAPS Refresh**: Updated canonical counts to 2026-09-25 actuals — 421 active protocols (455 total across 26 categories), 43 active skills, 74 workflows (55 root, 19 domain), 279 scripts, 4,960 memories, 199 canonical entries, 503 case studies.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.
- **Privacy Verification**: Zero privacy blocklist violations across all public-facing surfaces.

---

## [9.9.9] — Engine Tech Sync + Frame Ledger (24 September 2026)

### 2026-09-24 — Full Technical Parity Sync
- **Frame Ledger Engine** (NEW): Ported `frame_ledger.py` (1,191 lines) — multi-seat conversational frame accounting with open/validate/resolve/status lifecycle, transition matrices, R1-R10 validation contract, and lock/unlock semantics. 52 new tests in `test_frame_ledger.py`.
- **Meta-Reasoning Robustness**: Updated `gate_meta.py` with T1d paraphrase-robust patterns (job loss, manager meeting, co-founder), T2c inverted word order, T5c felt-evidence paraphrases, T8 multilingual class (Mandarin/Malay/French), and negative-guard suppressor kill fix.
- **Lambda Scorer Hardening**: Updated `lambda_scorer.py` with Law #1 Ruin Patch (psychological/existential ruin patterns), multilingual irreversibility detection, and anti-stuffing coherence gate.
- **MCP Server Expansion**: Added 5 new tools to `mcp_server.py` — `search_web`, `frame_open`, `frame_validate`, `frame_resolve`, `frame_status`. Fixed `local_first` threshold (0.8 → 0.03).
- **Search Diversity**: Ported Stratified Diversity Pass (T-20260920-01) to `search.py` — caps results per document prefix to prevent monolithic reference docs from crowding out diverse sources in the reranker pipeline.
- **Bug Fix (S870)**: Fixed `sessions.py` `log_to_decision_ledger` — was writing to `DECISION_LOG.md` (file never existed); now correctly targets `memory_bank/decisionLog.md`.
- **Session Auto-Vectorisation**: Updated `shutdown.py` with fire-and-forget background vectorisation trigger (PID-lock pattern).
- **Governance Update**: Ported 3 missing governance sections to `AGENTS.md`: Immutable Test Invariant, Oscillation Circuit Breaker (3-Round Rule), Verification Gap Declaration.
- **Red Team Meta Probes**: Ported `test_redteam_meta_probes.py` + `.agent/eval/redteam_meta_probe.py` — adversarial probe suite with RATCHET_FLOOR=20.
- **CAPS Refresh**: Updated canonical counts — 421 active protocols (455 total), 279 scripts, 4,948 memories, 503 case studies.
- **Documentation Fixes**: Fixed broken skill link in `USE_CASES.md` (line 214), updated ARCHITECTURE.md (96 SDK files, 30 test files, 348 tests), synced memory counts across all surfaces.
- **Privacy Verification**: Zero privacy blocklist violations across all ported files.

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (23 September 2026)

### 2026-09-23 — Full Synchronized Digital Portfolio Refresh
- **CAPS Refresh**: Updated canonical counts to 2026-09-23 actuals — 421 active protocols (455 total across 26 categories), 43 active skills, 74 workflows (55 root, 19 domain), 279 scripts, 4,914 memories, 199 canonical entries, 503 case studies.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.
- **Privacy Verification**: Zero privacy blocklist violations across all public-facing surfaces.

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (22 September 2026)

### 2026-09-22 — Full Synchronized Digital Portfolio Refresh
- **CAPS Refresh**: Updated canonical counts to 2026-09-22 actuals — 421 active protocols (455 total across 26 categories), 43 active skills, 74 workflows (55 root, 19 domain), 279 scripts, 4,897 memories, 199 canonical entries, 503 case studies.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.
- **Privacy Verification**: Zero privacy blocklist violations across all public-facing surfaces.

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (21 September 2026)

### 2026-09-21 — Full Synchronized Digital Portfolio Refresh
- **CAPS Refresh**: Updated canonical counts to 2026-09-21 actuals — 421 active protocols (455 total across 26 categories), 43 active skills, 74 workflows (55 root, 19 domain), 279 scripts, 4,887 memories, 199 canonical entries, 503 case studies.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.
- **Privacy Verification**: Zero privacy blocklist violations across all public-facing surfaces.

---

## [9.9.9] — Feature Port + Portfolio Refresh (20 September 2026)

### 2026-09-20 — Feature Port & Portfolio Refresh
- **WCAG Contrast Checker**: Ported `scripts/contrast_check.py` — automated WCAG AA/AAA color contrast ratio calculator and hex pair compliance validator.
- **Hierarchical AST Contextual Chunker**: Ported `src/athena/memory/contextual_chunker.py` and `tests/test_contextual_chunker.py`. Implements breadcrumb-enriched document chunking preserving Markdown heading hierarchies across chunk boundaries for enhanced vector recall.
- **Vector Sync Integration**: Updated `src/athena/memory/sync.py` to use `contextual_chunk_text` for hierarchical breadcrumb injection.
- **CAPS Refresh**: Updated canonical counts to 2026-09-20 actuals — 420 active protocols (454 total across 26 categories), 43 active skills, 74 workflows (55 root, 19 domain), 280 scripts, 4,870 memories, 199 canonical entries.
- **Synchronized Portfolio Refresh**: Synchronized canonical counts and metadata across public repository, releases, and wiki.

---

## [9.9.9] — Full Synchronized Digital Portfolio Refresh (19 September 2026)

### 2026-09-19 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs
- Full quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com)
- Verified zero privacy disclosures and updated canonical counts (420 active protocols / 454 total across 26 categories, 43 active skills, 74 workflows, 279 scripts, 199 canonical entries, 503 case studies, 4,851 memories)

---

## [9.9.9] — Feature Port: Crossref DOI Verification Engine & GTO Veto Screening (18 September 2026)

### 2026-09-18 — Verification Engine & Portfolio Refresh
- **Crossref DOI Verification Engine**: Ported `src/athena/tools/citation_verifier.py`, `scripts/verify_crossref_doi.py`, and `tests/test_citation_verifier.py`. Provides automated verification of academic citations, DOI lookup, and metadata matching directly against the Crossref registry with zero-delimiters ASCII formatting.
- **GTO Engine Veto Screening & Pareto Stability**: Enhanced `src/athena/intelligence/gto_engine.py` and `tests/test_gto_engine.py` with hard-constraint veto floors, candidate screening, and strictly dominant winner stability validation.
- **CAPS Refresh**: Updated canonical counts to 2026-09-18 actuals — 420 active protocols (454 total across 26 categories), 43 skills, 74 workflows, 279 scripts, 4,817 memories, 503 case studies.
- **Synchronized Quad-Surface Refresh**: Synchronized canonical counts and metadata across Athena-Public, GitHub Profile, Personal Site, and Commercial Site.

---

## [9.9.9] — S1027 Tech Sync: Deterministic MCDA Engine, New Scripts & Architecture Modernization (17 September 2026)

### 2026-09-17 — MCDA Engine Port & Architecture Sync
- **Deterministic MCDA Engine**: Ported `compute_mcda()` / `mcda_score()` to `src/athena/intelligence/gto_engine.py` (470 → 708 lines). Implements normalized criteria weights, automated ±10% weight perturbation sensitivity testing, pairwise dominance checks, and Winner Stability Gates (routes ties or <5% margins to experiment paths). Zero external dependencies (stdlib only). CLI: `--action mcda --mcda-json`.
- **New: `MCDAResult` dataclass** with `to_ascii_table()` for ASCII-only formatted output of multi-criteria decision bundles.
- **New: `tests/test_gto_engine.py`** — 11 unit tests covering all 5 GTO computation engines (EEV, Half-Kelly, Ruin, Monte Carlo, MCDA) plus strict ASCII/LaTeX leak validation.
- **New: `scripts/gto_exec.sh`** — Scoped allowlist executor restricting execution to approved GTO numerical engines and calibration tools. Unapproved actions exit code 2.
- **New: `scripts/verify_canon_citations.py`** — Citation integrity scanner for `§NNN` references. Validates against CANONICAL.md table entries. Supports `--min-ref` noise filter and `--fix-suggestions` for fingerprint-based replacements.
- **New: `scripts/decisions_due.py`** — Decision and calibration review scanner. Surfaces overdue predictions from CALIBRATION_LEDGER.md and pending reviews from decisionLog.md. Supports `--json` and `--brief` flags.
- **Retrieval Stack Modernization**: Updated `docs/ARCHITECTURE.md` — removed obsolete Tag search and GraphRAG entries, added Web search provider layer (Serper/Brave/DDG), ONNX Cross-Encoder reranker, and session log content grep fallback (P3.3).
- **CAPS Refresh**: Updated canonical counts to 2026-09-17 actuals — 278 scripts (+5), 4,796 memories (+269), 556 case studies (+53). Added `case_studies` block.
- **`AGENTS.md` Sync**: Updated External Verification Mandate to SNIPER/STANDARD/ULTRA tier names with `context_gate` enforcement.
- **`__init__.py` Sync**: Exported `MCDAResult`, `compute_mcda`, `mcda_score` from `athena.intelligence`.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (17 September 2026)

### 2026-09-17 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 278 scripts, 199 canonical entries, 556 case studies, 4,796 memories).

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (16 September 2026)

### 2026-09-16 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 276 scripts, 199 canonical entries, 503 case studies, 4,775 memories).

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (15 September 2026)

### 2026-09-15 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Ported Deterministic Lambda Risk Scorer (`lambda_scorer.py`), Latent Meta-Pattern Matcher (`meta_pattern_matcher.py`), and Stop Lifecycle Governance Gate (`stop_governance_gate.py`).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 276 scripts, 199 canonical entries, 502 case studies, 4,757 memories).

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (14 September 2026)

### 2026-09-14 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 275 scripts, 199 canonical entries, 502 case studies, 4,735 memories).

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (13 September 2026)

### 2026-09-13 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Ported Epistemic Grounding Gate (`hook_epistemic_gate.py`), Reflexion Compiler router (`check_reflexion_compile.py`), intake authority and end-user capability triggers (T6/T7), and web provider telemetry.
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 275 scripts, 199 canonical entries, 502 case studies, 4,695 memories).

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (12 September 2026)

### 2026-09-12 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,668 memories).

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (11 September 2026)

### 2026-09-11 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,658 memories).

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (10 September 2026)

### 2026-09-10 — Full Synchronized Digital Portfolio Refresh
- Synchronized canonical CAPS metrics across all public surfaces, releases, wiki, and internal docs.
- Quad-surface metadata and indexing refresh (Athena-Public, winstonkoh87 profile, winstonkoh87.com, sgassignmenthelp.com).
- Verified zero privacy disclosures and updated canonical counts (419 active protocols / 453 total across 26 categories, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,638 memories).

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (9 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 9 September 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (419 active protocols across 26 categories / 453 total, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,620 memories).

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (8 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 8 September 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (419 active protocols across 26 categories / 453 total, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,590 memories).

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (7 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 7 September 2026 state.
- **ASCII Currency Compliance Port**: Ported ASCII currency compliance updates to `hook_meta_awareness_gate.py` ensuring strict ASCII compliance across hook evaluation patterns.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (419 active protocols across 26 categories / 453 total, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,569 memories).

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (6 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 6 September 2026 state.
- **Meta-Awareness Gate v3.1 & Cross-Harness MCP Bridge**: Ported meta-awareness gate v3.1 recall hardening (15/15 green run) with bare-narration institutional anchors, counterparty probe markers, open-verb outbound, and integrated `context_gate` MCP bridge for deterministic meta evaluation across both hook and hookless agent harnesses.
- **Search Channel Health Tracking**: Ported adaptive channel health tracking and status reporting (`src/athena/tools/search.py`) ensuring silent degradations across vector and tag search channels are monitored and surfaced.
- **OWASP ASI06 Canonical Memory Security Gate**: Ported `canonical_gate.py` implementing memory integrity verification and provenance checks.
- **Calibration Scoring & Retrieval Audit**: Ported `calibration_score.py` (Brier score & calibration tracker) and `retrieval_audit.py` (retrieval compliance monitoring).
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (419 active protocols across 26 categories / 453 total, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,545 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (5 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all public surfaces (Athena-Public, winstonkoh87 GitHub profile, winstonkoh87.com personal site, sgassignmenthelper.com commercial site) and Athena-Public.wiki to 5 September 2026 state.
- **Cross-Model Validation Runtime Verification Mandate**: Updated Protocol 171 (VER-171-cross-model-validation.md) replacing hardcoded historical model rankings with a mandatory runtime verification instruction against live SOTA leaderboards (LMArena) to eliminate stale model ranking drift.
- **Red-Team Review v4.3**: Upgraded red-team-review skill and aligned MTA-004 to v4.3 Strategic Matrix architecture, unifying the 7-phase adversarial review framework and cognitive bias detection suite.
- **Link Integrity Engine**: Ported link_integrity.py providing automated detection, reporting, and sanitization of broken markdown cross-references and internal filesystem links.
- **Currency Integrity Guard**: Ported check_currency_integrity.py providing multi-pattern regex parsing and pre-commit verification against financial number corruption.
- **Canonical Metrics Sync**: Updated .agent/config/CAPS.json and all public/internal documentation across the ecosystem (419 active protocols across 26 categories / 453 total, 43 active skills, 74 workflows, 273 scripts, 199 canonical entries, 4,527 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (4 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 4 September 2026 state.
- **Vector Retrieval Bypass Fix**: Ported vector retrieval bypass removal (`src/athena/tools/search.py`) ensuring the vector channel always fires for semantic recall, eliminating false bypasses on low-entropy conceptual queries.
- **Emergency Save Verification**: Ported `safe_commit()` HEAD advance verification to `scripts/shutdown.py` and `examples/scripts/shutdown.py` ensuring emergency commits verify git state changes before reporting success.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 269 scripts, 199 canonical entries, 4,509 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh & Web Search Grounding (3 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 3 September 2026 state.
- **Web Search Grounding & Intent Classifier**: Ported first-class web provider failover layer (`web_providers.py`), deterministic freshness classifier & underspecified optimization frame detector (`web_triggers.py`), and unified triple-lock governance evaluation.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 269 scripts, 199 canonical entries, 4,400 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (2 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 2 September 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 269 scripts, 199 canonical entries, 4,386 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (1 September 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 1 September 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 269 scripts, 4,382 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (31 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 31 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 268 scripts, 4,377 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (30 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 30 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 268 scripts, 4,371 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Synchronized Digital Portfolio Refresh (29 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelper.com` commercial site) and `Athena-Public.wiki` to 29 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories / 452 total, 43 active skills, 74 workflows, 268 scripts, 4,365 memory files).
- **IndexNow & Sitemap Re-index**: Discovered verification keys and submitted full re-indexing payload across production web properties.

---

## [9.9.9] — Feature Port & Synchronized Digital Portfolio Refresh (28 August 2026)

- **Differential Feature Port**: Ported 17 core protocols, intelligence engines, lifecycle services, and tooling modules from private R&D to public repository:
  - `examples/protocols/qa/QA-451-claim-evidence-coupling.md`: Universal epistemic verification gate coupling claims to attached evidence artifacts.
  - `examples/protocols/decision/DEC-449-matrimonial-asset-netting.md`: Statutory CPF accrued interest compounding and net equity division mathematical calculator.
  - `examples/protocols/singapore/SGP-sg-006-hdb-matrimonial-unwind.md`: Regulatory framework for public housing scheme retention, SSCS criteria, and MOP disposal.
  - `examples/protocols/strategy/STR-450-leverage-to-terms-converter.md`: Game-theory negotiation framework on transient leverage decay half-life and contract conversion.
  - `src/athena/intelligence/gto_engine.py`: Pure Python standard library GTO numerical calculation engine (EEV, Half-Kelly, Gambler's Ruin, Monte Carlo trajectory simulation). Strictly ASCII-only math.
  - `src/athena/lifecycle/session_service.py`: Canonical session lifecycle service with validated frontmatter, checkpointing, and verifiable closing receipts.
  - `src/athena/tools/personalisation.py`: Active personalization and context synthesis layer grounding decisions in operator state constraints.
  - `scripts/claim_id.py`: Multi-agent atomic ID allocator using SQLite WAL exclusive transactions (solves TD-063 namespace collisions).
  - `scripts/hook_stop_verify.py`: Low-latency (<3s) output-side Stop hook verifying LaTeX math leaks, secret tokens, and Python syntax.
  - `scripts/decision_ledger.py`: Closed-loop decision logging, outcome auditing, and Brier calibration score calculation CLI.
  - `scripts/harness_score.py`: 6-pillar zero-iteration agent harness live capability (C) and enforcement (E) scoring probe.
  - `scripts/daily_self_rsi.py`: Autonomous Daily Self-RSI runner with Backpressure Circuit Breaker.
  - `scripts/_venv_bootstrap.py` & `bootstrap_env.py`: Self-healing Python interpreter venv re-exec and locked runtime installer.
  - `scripts/sync_positioning.py`: Multi-surface positioning drift detection gate across local, sibling, and remote repositories.
  - `examples/workflows/daily.md`: Low-latency (<1.5K tokens) daily curation standup workflow with prediction resolution and freeze gate.
  - `examples/workflows/_domain/portfolio-refresh.md`: Multi-surface portfolio synchronization and privacy verification workflow.
- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelp.com` commercial site) and `Athena-Public.wiki` to 28 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (418 active protocols across 26 categories, 43 active skills, 74 workflows, 268 scripts, 4,361 memory files).
- **Supply-Chain & Decision Dynamics**: Codified C2M direct-factory supply-chain forensic auditing (75%–83% disintermediation margin recovery) and two-tier decision funnel integration (Protocol 121: Wide-to-narrow MCDA `O(M*N)` followed by pairwise 1v1 calibration tournament `O(N^2)`).

---

## Full Synchronized Digital Portfolio & Feature Port Refresh (27 August 2026)

- **Differential Feature Port**: Ported 12 core tooling, intelligence, and workflow modules from private R&D to public repository:
  - `src/athena/intelligence/gto_engine.py`: Pure Python standard library GTO numerical calculation engine (EEV, Half-Kelly, Gambler's Ruin, Monte Carlo trajectory simulation). Strictly ASCII-only math.
  - `src/athena/tools/personalisation.py`: Active personalization and context synthesis layer grounding decisions in operator state constraints.
  - `examples/scripts/_venv_bootstrap.py` & `bootstrap_env.py`: Self-healing Python interpreter venv re-exec and locked runtime installer (solves TD-064 silent import degradation).
  - `examples/scripts/claim_id.py`: Multi-agent atomic ID allocator using SQLite WAL exclusive transactions (solves TD-063 namespace collisions across parallel worktrees).
  - `examples/scripts/daily_self_rsi.py`: Autonomous Daily Self-RSI runner with Backpressure Circuit Breaker (halts when >=3 unreviewed tickets accumulate).
  - `examples/scripts/decision_ledger.py`: Closed-loop decision logging, outcome auditing, and Brier calibration score calculation CLI.
  - `examples/scripts/harness_score.py`: 6-pillar zero-iteration agent harness live capability (C) and enforcement (E) scoring probe.
  - `examples/scripts/hook_stop_verify.py`: Low-latency (<3s) output-side Stop hook verifying LaTeX math leaks, secret tokens, and Python syntax.
  - `examples/scripts/sync_positioning.py`: Multi-surface positioning drift detection gate across local, sibling, and remote repositories.
  - `examples/workflows/daily.md`: Low-latency (<1.5K tokens) daily curation standup workflow with prediction resolution and freeze gate.
  - `examples/workflows/_domain/portfolio-refresh.md`: Multi-surface portfolio synchronization and privacy verification workflow.
- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelp.com` commercial site) and `Athena-Public.wiki` to 27 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 74 workflows, 268 scripts, 4,357 memory files, 2,100+ sessions logged).
- **Domain Case Studies & Operational Codifications**: Filed new domain-specific case studies and operational codifications across decision analysis, ontological arena modeling, and institutional deterrence dynamics.

## Full Synchronized Digital Portfolio & Surface Refresh (25 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, `sgassignmenthelp.com` commercial site) and `Athena-Public.wiki` to 25 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 73 workflows, 264 scripts, 4,340 memory files, 2,100+ sessions logged).
- **Position Sizing & Geometric Scaling Analysis**: Codified diminishing returns proof for geometric scaling, demonstrating short-gamma leverage escalation past the optimal knee point; filed high-resolution curve engine and visual chart.
- **Pricing Architecture Analysis**: Codified pricing bias analysis for component-sum vs unified delivery models on multi-module architectures.

## Zero-Iteration Agent Harness, Deterministic Verification & Stop Hook Architecture (24 August 2026)

- **Zero-Iteration Agent Harness Framework**: Formally codified the 6-pillar framework for agentic systems operating with zero human iteration (Harness Engineering, Context Engineering, Spec-Driven Development, Automated Evaluation & Oracles, Tool & API Ergonomics, Skill Compilation).
- **Deterministic Output-Side Stop Hook (`hook_stop_verify.py`)**: Implemented low-latency (<300ms) output-side verification hook executing on the `Stop` lifecycle event before turn delivery. Enforces LaTeX delimiter leak detection, API credential redaction, and Python syntax validation with Claude Code blocking contract (exit code 2 + stderr feedback).
- **Live Capability vs Enforcement Scorer (`harness_score.py`)**: Codified the canonical C × E scoring model and probe architecture (`harness_scorecard.yaml`), evaluating real runtime enforcement rates across all 6 pillars and logging to `.context/telemetry/harness_score.jsonl`.
- **System Diagnostics Check 15 (Harness Integrity)**: Added Check 15 to `athena doctor` CLI, verifying git hooks path configuration (`core.hooksPath`), Claude Code hook parity (PreToolUse + Stop), and live harness scores.
- **Portability & CI Hardening**: Automated `core.hooksPath` setup in `install_hooks.sh` and added deterministic LaTeX leak + Harness parity validation steps to GitHub Actions CI workflows.

## Full Synchronized Digital Portfolio & Surface Refresh (20 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 20 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,297 memory files).
- **Google Search Console & Sitemap Architecture Forensics**: Direct registration of `sitemap-0.xml` with immediate 44 discovered URLs, resolving crawling latency; sitewide internal anchor equity integration for `/framework/` in `Footer.astro`; verification of 100% open site-wide indexing policy across all project demos.
- **Geo-Arbitrage MCDA Framework**: Codified Multi-Criteria Decision Analysis and pairwise comparison tournament methodology for regional service provider evaluation.

## Full Synchronized Digital Portfolio & Surface Refresh (19 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 19 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,287 memory files).
- **Domain Codification**: Filed new case studies on market microstructure analysis and automated content pipeline orchestration.

## Full Synchronized Digital Portfolio & Surface Refresh (18 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 18 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,277 memory files).
- **Behavioral Pattern Analysis**: Codified analysis on high-amplitude vs low-amplitude compounding dynamics and relational network optimization.
- **Trading System Expectancy Audit**: Audited execution fills and recalibrated system expectancy metrics after broker rake reconciliation.

## Full Synchronized Digital Portfolio & Surface Refresh (16 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 16 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,263 memory files).
- **Proactive Innovation & Agentic Memory Hardening**: Verified pre-deployment OpSec security scans, Astro static build compilation (`npm run build`), IndexNow discovery pipelines, and agentic memory integrity across all public surfaces.

## Full Synchronized Digital Portfolio & Surface Refresh (15 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 15 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,259 memory files).
- **Trading System Empirical Recalibration**: Reconciled historical trade fills and codified campaign performance attribution with Monte Carlo stress models.
- **2026 Agentic Memory & Tiered RAG Research Alignment**: Benchmarked Athena's architecture against SOTA August 2026 industry frameworks (LangGraph, Letta, Mem0), validating Athena's 4-tier memory hierarchy (Working, Episodic, Semantic, Procedural), active forgetting decay cycles, and hybrid GraphRAG + VectorRAG retrieval design.

## Full Synchronized Digital Portfolio & Surface Refresh (14 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 14 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,256 memory files).
- **Proactive Innovation & Agent-First Discovery**: Verified `llms.txt`, `llms-full.txt`, and machine-readable JSON-LD structured data (`Person`, `SoftwareSourceCode`, `Article`, `WebSite`) across all surfaces to enforce 2026 Answer Engine Optimization (AEO) standards.


## Full Synchronized Digital Portfolio & Surface Refresh (13 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 13 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,248 memory files).
- **Proactive Innovation & Agent-First Discovery**: Verified `llms.txt`, `llms-full.txt`, and machine-readable JSON-LD structured data (`Person`, `SoftwareSourceCode`, `Article`, `WebSite`) across all surfaces to enforce 2026 Answer Engine Optimization (AEO) standards.


## Full Synchronized Digital Portfolio & Surface Refresh (11 August 2026)

- **Synchronized Digital Portfolio Update**: Complete synchronized refresh across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki` to 11 August 2026 state.
- **Canonical Metrics Sync**: Updated `.agent/config/CAPS.json` and all public/internal documentation across the ecosystem (414 active protocols across 26 categories, 43 active skills, 72 workflows, 260 scripts, 4,234 memory files).
- **Full-Funnel Architecture & Master Deck**: Codified conversion waterfall model, multi-scenario sensitivity analysis, KPI framework, and AI concierge architecture for a client capstone project.
- **Client Intake & Pricing Enforcement**: Applied Dignity Premium pricing framework to a new project intake and scaffolded ops structure.
- **Hold-Time Decay Law Codification**: Codified time-based performance decay patterns into trading risk parameters.

---

## Full Synchronized Digital Portfolio & Surface Refresh (9 August 2026)

- **Synchronized Digital Portfolio Update**: Updated date references, canonical metrics (448 protocols, 43 active skills, 72 workflows, 260 scripts, 4,213 memory files), and status across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki`.
- **Trade Hold-Time Analysis**: Audited historical trade fills and codified time-based performance decay patterns.
- **Travel Arbitrage Analysis**: Constructed multi-destination travel TCO comparison matrix.
- **Automated Astro SEO/Geo Pipeline Integration (CS-613)**: Deployed automated SEO & Geo-Arbitrage Pipeline Astro components across personal web surfaces.
- **AEO & Schema.org Expansion**: Upgraded `llms.txt` and machine-readable JSON-LD structured data (`Person`, `SoftwareSourceCode`, `Article`) across all web surfaces for 2026 AI agent optimization.

---

## Full Synchronized Digital Portfolio & Surface Refresh (8 August 2026)

- **Synchronized Digital Portfolio Update**: Updated date references, canonical metrics (448 protocols, 43 active skills, 72 workflows, 260 scripts, 4,209 memory files), and status across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki`.
- **Trading Operational Playbook Sync**: Recalibrated system performance metrics, ran Monte Carlo stress scenarios, codified desk reference, and updated operational status.
- **Case Study Expansion**: Integrated new capital scaling analysis case study into taxonomy.
- **Automated Verification & Build Checks**: Ran pre-deployment opsec security scans, Astro static site compilation (`npm run build`), and verified all GitHub Actions CI gates pass clean across public repos.

---

## Full Synchronized Digital Portfolio & Surface Refresh (7 August 2026)

- **Synchronized Digital Portfolio Update**: Updated date references, canonical metrics (448 protocols, 43 active skills, 72 workflows, 260 scripts, 4,202 memory files), and status across all 4 public surfaces (`Athena-Public`, `winstonkoh87` GitHub profile, `winstonkoh87.com` personal site, commercial site) and `Athena-Public.wiki`.
- **Fitness & Operational Protocol Integration**: Integrated repository restructuring, fitness retainer alignment, and generator verification into workspace history.
- **Automated Verification & Build Checks**: Ran pre-deployment opsec security scans, Astro static site compilation, and verified all GitHub Actions CI gates pass clean across public repos.

---

## v9.9.8 Release & Freshness Pass (4 August 2026)

- **System-2 `/ultrastart` v3.1 Maximum Compute Engine**: Implemented subscription-aware MaxMax and MaxMax-Lite compute doctrines, pre-loading full framework identity, materialized canonical truth, active state checkpoints, and deep semantic bridge.
- **Adaptive Graph of Thoughts (AGoT v5.0)**: Dynamic multi-track reasoning scaffold (Domain Expert, Counter-Arguments, Cross-Domain Pattern Matcher, Synthesis) with autonomic depth routing based on Lambda scores.
- **External Verification & Exocortex Recall Mandate**: Enforced live tool calls for standard/ultra queries (Λ ≥ 10) and automatic recall across 1,900+ sessions of lived experience for named people, past decisions, empirical data, and project codes.
- **Single Source of Truth Version Synchronizer**: Extended `sync_version.py` with discovery sweep and declared surface validation to eliminate silent version drift across workspace files.
- **Positioning & Documentation Sync**: Updated public mirror (`Athena-Public`), README, architecture docs, and wiki pages with current inventory counts (448 protocols, 43 active skills, 72 workflows, 260 scripts, 4,197 memory files) and governed AI agent positioning.

---

## Static Star History Generator & Site Sync Pass (2 August 2026)

- **Static Star History Generator** (`.github/scripts/generate_star_history.py`): Built a zero-dependency Python script that queries GitHub's API for stargazers and renders a clean, responsive SVG chart (`.github/assets/star-history.svg`) with dark-mode styling, grid lines, and star badges.
- **Automated Refresh Workflow** (`.github/workflows/star-history.yml`): Created a GitHub Action workflow scheduled daily at 00:00 UTC (with manual `workflow_dispatch`) to automatically refresh and commit the star history SVG, eliminating reliance on third-party live API downtime or GitHub Camo proxy 500 errors.
- **README & Site Stats Sync**: Updated README image sources, site stats, model taxonomies, and freshness indicators across the public mirror and documentation suite to 2 August 2026 state.

---

## Docs & Engine Transparency Pass (23 July 2026)

Cross-model audit session: retrieval docs corrected to match the production engine, the engine itself published for review, and a repo-wide privacy sweep run against the blocklist.

- **`docs/SEMANTIC_SEARCH.md` rewritten to the shipped engine**: the obsolete "Triple-Path (Vector/TAG/Grep)" model replaced with the real pipeline — five always-on channels + opt-in web grounding, RRF fusion (k=60, per-type weights), CrossEncoder rerank over the top-50; the retired TAG_INDEX/exocortex channels flagged as such; personal-domain privacy gating and goal-directed ("when to search") retrieval documented. New **"How This Maps to 2026 Retrieval SOTA"** section with external citations.
- **`docs/VECTORRAG.md`**: query-flow diagram updated to the unified `search_all_vectors` RPC the engine actually calls (per-table SQL kept as the underlying cosine pattern); stale TAG_INDEX reference and broken sibling links fixed.
- **`docs/REFERENCES.md`**: SycEval upgraded from preprint to its formal AIES 2025 record (DOI 10.1609/aies.v8i1.36598, pp. 893–900); the 2025–2026 sycophancy cluster independently re-verified against live arXiv/AAAI/ACM records.
- **`examples/engine/` (new)**: read-only excerpts of the production retrieval engine — `search.py` (hybrid RRF orchestrator), `vectors.py` (Gemini 3072-dim embeddings + pgvector client), `reranker.py` (quantized-ONNX cross-encoder), plus lightly-sanitized `config.py`/`sync.py` — with a curated reading guide. `docs/SEMANTIC_SEARCH.md` now links directly to the code. Excerpts reflect the current private tip; the `src/athena/` snapshot can lag behind them.
- **OpSec sweep**: full-tree scan against `.github/privacy_blocklist.txt` (895 files, 36 patterns); residual third-party name variants, private workspace folder names, and one trading-artifact path genericized across 20 files. Blocklist extended so the Privacy & Secrets Gate blocks these patterns from re-entering. All CI gates green (Privacy & Secrets, Quality, Link Integrity, CodeQL).

---

## v9.9.8 (21 July 2026)

**Effective Command**: Two mechanisms for running a multi-domain agent as a coherent HQ — a current picture that reports itself up, and a discipline gate that stops the system grooming itself.

### Key Changes

- **Output-over-Maintenance Gate** (`DISCIPLINE.md` Rule 6): the `maintenance_ratio.py` advisory shipped in v9.9.7 becomes *enforced*. `maintenance_ratio.py --gate` + a new `scripts/hooks/commit-msg` block maintenance-class commits (`chore`/`docs`/`refactor`/…) while the trailing-14-day ratio exceeds 70%. Output (`feat`/`fix`) and the session-logging heartbeat (`chore(session)`) are exempt; `ATHENA_GATE_OVERRIDE=1` is a conscious, logged bypass. Advisory-first was ignored at **83% maintenance** in the private workspace — the same lesson `DISCIPLINE.md` already records for the version/cap rules: *a readout you can skip is not a control*.
- **Report-Up Domain Digests** (`MEMORY_BANK.md`, `scripts/sync_domain_digest.py`): a generator reads external domain repos and writes freshness-stamped digests into the hub's indexed memory (`.context/domains/`), so cross-domain state is retrievable without manually loading each folder. Closes **staleness** (digests stamp source dates) and **evaporation** (state lands by running the generator at session close, not by remembering). Scales to the ~5–7 canonical life areas via a one-line registry.

---

## Docs: Positioning Honesty Pass v2 — The Sycophancy Tension (21 July 2026)

The Jul 18 pass converged the tagline; this pass names the structural tension the architecture sits on, cites the evidence against it, and moves one guard from prose to code. Audited same-day by a second model (cross-model review + live web verification).

- **Two-legged USP** (README): personalization ("it knows you") is only half the claim — and alone, the dangerous half. The second leg is orthogonality ("it will disagree with you"). The README now states the dependency both ways: context makes the disagreement credible; the disagreement keeps the context from becoming an echo chamber.
- **New Validation Status row — "Independent vantage under personalization"**: cites the strongest published evidence against Athena's own mechanism — persistent user profiles are the single largest amplifier of agreement sycophancy (+45% on Gemini 2.5 Pro; Jain, Park, Viana, Wilson & Calacci 2025, arXiv:2509.12517) atop a ~58% frontier baseline (SycEval; Fanous et al., AIES 2025, arXiv:2502.08177). Mitigation: the meta-awareness gate + an explicitly advisory (not peer) frame — the condition under which personalization *strengthens* epistemic independence (Kelley & Riedl 2026, arXiv:2603.00024). Limits stated plainly: the gate is Claude-Code-only (other IDEs have no equivalent hook mechanism).
- **Governance-portability caveat** (README): memory portability is structural; governance portability is not — outside Claude Code the kernel degrades to agent-discretion. Cross-IDE enforcement is roadmap, not shipped.
- **Kernel step 8 — AGENCY / anti-override** (`examples/hooks/meta_awareness_gate.py`): *"if ranking or advising, weight by the USER'S revealed preferences, not your model of what they should want — surface the weights, hand the choice back."* The anti-paternalism guard moved onto the code-enforced injection surface, within the 18-line injection-fatigue bound. 46/46 tests pass.
- **REFERENCES**: new "Sycophancy & the Personalization Tension" section (3 arXiv-verified citations); SycEval author list completed (Fanous, Goldberg, Agarwal, Lin, Zhou, Daneshjou, Koyejo — Stanford); Soelberg/OpenAI entry corrected — the incident and filing are independently reported, the previously-cited caption/docket could not be re-confirmed and is now hedged. **Full citation sweep: 20/20 DOIs (Crossref API) + 28/28 arXiv IDs (arXiv export API), plus arXiv:2602.23971 in the hooks doc — 0 failures (21 Jul 2026).** The header's stale "18/18" count reconciled to the real numbers.
- **On-by-default wiring**: the repo now ships a committed root `.claude/settings.json` that wires the gate on `UserPromptSubmit` — so in Claude Code the gate is active by default (approval-gated on first open), not opt-in. Still Claude-Code-only: other IDEs have no equivalent hook. The hooks doc documents the block for reference and other setups.

---

## Docs: Positioning Honesty Pass (18 July 2026)

Converged public claims to the project's validated identity (per the Epistemic Status convention — this is that convention applied to the marketing copy):

- **Tagline**: "The Linux OS for AI Agents" → "A local-first memory, reasoning, and governance layer for AI agents" (README, `llms.txt`, `athena.yaml`, wiki Home). The Linux *analogy* stays — explicitly labeled as an orientation aid, not an equivalence claim.
- **"The data is the moat"** → reframed as a **personal continuity asset, not vendor lock-in** (README, MANIFESTO, The-Compounding-Effect): the files are portable by design, so nothing locks you in — the advantage is that nobody can fork *your* sessions.
- **Compounding claims bounded**: compounding requires curation (the `/end` loop); uncurated memory accumulates stale facts and retrieval noise. Dropped "exponential"; the sessions-progression table now points at Validation Status (N=1 longitudinal evidence).
- Softened unverifiable absolutes ("No other system…" → "Few tools…"; "90% of life decisions" → "many life decisions").
- **Addendum (same day)**: named the user-facing category above the mechanism — headline is now "AI-native personal knowledge management for your AI agents"; "local-first memory, reasoning, and governance layer" remains as the technical description underneath (README, llms.txt, wiki Home). Category → mechanism → outcome, in that order.

No functional changes.

---

## v9.9.7 (15 July 2026)

**Meta-Awareness Gate v3 — Domain Generalization**: The `UserPromptSubmit` hook graduates from social-domain keywords to structural act classification, so one gate covers every life domain without per-domain regex growth.

### Key Changes

- **`meta_awareness_gate.py` v3** (`examples/hooks/`): v2 matched relational keywords only, and each new failure class needed a new regex group — per-case whack-a-mole. v3 classifies by **act structure** instead: `T1 INBOUND-NARRATIVE` (received story/act with stakes), `T2 OUTBOUND-COMMIT` (audience-facing act, including past-tense retro decodes), `T3 THIRD-PARTY-VERDICT` (judging someone else's act), `T4 RESOURCE-COMMIT` (novel money/time/reputation deployment), `T5 FELT-EVIDENCE` (a feeling offered as evidence about the world). New domains now extend skill content (arena/base-rate tables); the hook mechanism never changes.
- **Question-framed kernel reminder**: The injected gate is now a 7-step interpreter kernel phrased as questions (arena → prior → discriminators → sign check → receiver frame → felt≠real → payoff). Research-grounded: question framing measurably outperforms prohibition framing at suppressing agreement bias ([arXiv:2602.23971](https://arxiv.org/abs/2602.23971)).
- **Receiver-Frame step (perspective-first)**: Before any outbound act, list what the receiver *observes* with sender intent stripped, then generate their worst plausible *self-referential* decode ("what does this act say about ME?"). Ordering follows the SimToM result ([ACL 2024](https://aclanthology.org/2024.acl-long.451/)): perspective-taking first, judgment second. Intent ≠ received frame — the outbound twin of felt ≠ real.
- **Sign symmetry**: The gate checks both misread directions — inflating (self-flattering: convenience→affection, hot streak→edge, promo→bargain) and deflating (self-degrading: invite→table-filler, drawdown→broken system, cheap→inferior). Same base-rate error, opposite signs; the kernel corrects both with equal rigor, and a **cynicism-overcorrection guard** keeps the sincere read in the payoff table until discriminators remove it.
- **Negative guard + fire-rate telemetry**: Routine-ops prompts (reconciliation, test runs, doc chores) suppress a resource-class-only fire. Optional telemetry appends fired class names (never prompt content) to `.athena/invocations.jsonl` when present.
- **Test suite** (`tests/test_meta_awareness_gate.py`, 46 cases): per-class positives across 6+ domains, 12 cross-domain golden cases, negative controls, and the never-block contract. The suite exists because a word-order bug class ("how it will land" vs "how will it land") recurred across versions — permanent tests end that.

---

## v9.9.6 (5 July 2026)

**Private-Instance Parity Pass**: Ported the self-maintenance toolkit and honesty conventions that kept the private instance healthy, and closed remaining version/count drift.

### Key Changes

- **Self-Maintenance Toolkit Ported** (`scripts/`): `maintenance_ratio.py` (classifies recent commits as maintenance vs output and prints an advisory when maintenance exceeds 70% — the system telling you it's consuming more attention than it produces), `stale_detector.py` (files untouched past a threshold), `orphan_detector.py` (docs nothing links to), and `reflexion_harvester.py` (mines `~/.claude` transcripts for failed→fixed tool-call deltas so recurring failure patterns become explicit lessons). All four are privacy-clean by design — they read structure, not content.
- **`meta_awareness_gate.py` Hook** (`examples/hooks/`): A code-enforced Claude Code `UserPromptSubmit` hook that detects socially-loaded prompts (outbound "should I send this?" acts, emotionally-hot inbound reads) and injects a meta-awareness gate before the model responds. This closes the **auto-invoke fiction**: `auto-invoke: true` frontmatter is a request the model can ignore — a hook is a mechanism it can't. `examples/skills/README.md` and `examples/hooks/README.md` now state this distinction explicitly.
- **`.agent/config/CAPS.json` Added**: Single source of truth for inventory counts with executable `recount_rules`. `_shared.md` already instructed agents to trust CAPS over narrative counts — but the file didn't exist in this repo until now. This ends the count-drift-fix commit treadmill (three of the last ten commits were count reconciliations).
- **Epistemic Status Convention Ported** (`examples/workflows/_shared.md`): Every claimed mechanism is `code-enforced`, `agent-discretion`, or `aspirational`. If a doc says "automatically" and you can't point to the code, it's not `code-enforced` — relabel it, don't propagate the illusion.
- **Version Truth**: `src/athena/__init__.py` reported `__version__ = "9.2.0"` while `pyproject.toml` said 9.9.5 — `athena --version` (well, `athena.__version__`) was lying by seven releases. All version strings (pyproject, athena.yaml, `__init__.py`, README badge, wiki mirror, doc headers) now agree on 9.9.6.
- **Date & Count Unification**: Session-count claims unified to 1,900+ across functional docs (historical narrative in case studies/marketing archives intentionally left at their original values); doc headers that claimed stale "current versions" (v9.9.1–v9.9.4) updated.

---

## v9.9.5 (1 July 2026)

**Sync & Hygiene Pass**: Closed drift between this repo and the private reference implementation, and expanded protocol coverage.

### Key Changes

- **RLS Security Fix**: `supabase/migrations/017_unified_document_chunks.sql` was missing the Row Level Security policy on `document_chunks` that the private repo added on 2026-06-30. A fresh deploy from this repo would have shipped the table readable by `anon`/`authenticated` roles. Added the matching `ENABLE ROW LEVEL SECURITY` + service-role-only policy.
- **Version Reconciliation**: `pyproject.toml` and `athena.yaml` were stuck at `9.9.1`/`9.5.6` while this CHANGELOG had already moved to v9.9.4 — all three now agree.
- **ARCHITECTURE.md Count Fix**: The reference-architecture diagram cited stale private-repo counts and pointed at a `CAPS.json` file that isn't part of this repo. Updated to the private repo's current counts and clarified what that file actually is.
- **5 New Protocol Categories**: Added `diagnostics/`, `communication/`, `creation/`, `marketing/`, and `singapore/` (36 files) — protocols total 152→187, categories 16→21. Every file was individually reviewed; 12 required redacting real names/usernames/dollar amounts/case nicknames before shipping, and 6 files were excluded outright as too personal/clinical to publish even sanitized (see `public_manifest.yaml` for the per-category review note).

---

## v9.9.4 (21 June 2026)

**Retrieval Reliability**: Closed the gap between the v9.9.3 retrieval *docs* and the shipped *code*, and fixed a crash in the advertised reranker.

### Key Changes

- **Reranker Backend Fix**: The CrossEncoder reranker forced onto the PyTorch backend (`USE_TF=0`). It was probing for TensorFlow, importing it (~20s), then crashing on Keras 3 (`install tf-keras`) — which made `--rerank` exceed its subprocess timeout and return empty. Reranked candidates are now capped at 12 to bound the call.
- **Chunk-Level Architecture Landed in Code**: The `document_chunks` table (`vector(3072)`) and the `search_all_vectors` RPC are now shipped as migrations (016, 017) alongside the chunk-level `sync.py` and `gemini-embedding-001` (3,072-dim) embeddings in `vectors.py`. Previously these were described in the docs but the shipped code still ran the older document-level path. Code and schema now ship together so a fresh clone is self-consistent.
- **Sync Durability**: Chunks are embedded *before* the destructive delete, so a transient embedding/network failure can no longer leave a file with its chunks deleted and no replacement.
- **Archive Index Guard**: `/archive` paths are excluded from the semantic index so dead/frozen content can't pollute retrieval.

> **Upgrade note**: Existing deployments should re-run a sync to repopulate `document_chunks` at 3,072 dims (per the documented 768→3,072 migration). Fresh clones are consistent out of the box.

---

## v9.9.3 (19 June 2026)

**Retrieval Stack r2**: Brought the public retrieval docs in line with the live engine — the largest retrieval-architecture update since GraphRAG's removal.

### Key Changes

- **Chunk-Level Embeddings**: Retrieval moved from one-vector-per-file to **chunk-level** embeddings — 4,000-character windows with 400-character overlap, stored in a `document_chunks` table (~5,700 chunks from ~850 source documents). Sharper local recall on large session logs and protocols. See [VECTORRAG.md → Chunk-Level Embeddings](VECTORRAG.md#chunk-level-embeddings).
- **Embedding Model Migration**: `text-embedding-004` → **`gemini-embedding-001`** (3,072-dim).
- **CrossEncoder Reranker**: Added a second-stage **CrossEncoder (sentence-transformers)** reranker that re-scores fused `(query, candidate)` pairs jointly after RRF. New doc: [RERANKER.md](RERANKER.md).
- **Live Web Grounding**: Optional real-time web results (DuckDuckGo scrape) are now **fused into RRF** at weight 2.8, interleaving live facts with local memory rather than living in a separate tool.
- **pgvector Exact-Scan Documented**: `ivfflat` is capped at 2,000 dims and is unavailable at 3,072 — Athena runs an **exact sequential scan** (sub-ms under ~10k records). Documented in VECTORRAG.md.
- **Script Hygiene**: Purged stale GraphRAG scripts (`lightrag_wrapper.py`, `query_graphrag.py`) that contradicted the v9.9.1-gto GraphRAG removal. Doc script references corrected to `smart_search.py` / `sync.py`.
- **Factual Corrections (README + schema)**: Embedding dimension `768` → **`3072`** (matched `MASTER_SCHEMA.sql` `vector(3072)`); reranker label `FlashRank` → **cross-encoder** (matched `reranker.py`/CAPABILITIES); schema vector-model comment `text-embedding-3-large` → **`gemini-embedding-001`**.
- **Model Version Sync**: Current-state references `Claude Opus 4.7` → **`4.8`** across all public surfaces (historical changelog entries preserved).
- **Count Reconciliation**: README shipped-count claims aligned to actual `examples/` contents — **152 protocols / 16 categories**, **39 skills**, **163 reference scripts** (were 160+/24, 38–40, 165).
- **Internal Link Integrity Sweep**: Repaired **473 broken internal links** (~49% of all links) down to **0 real breaks** (remaining flagged links are wiki-relative and resolve on the GitHub wiki). Root causes fixed: (a) protocol-rename drift — old numeric links (`75-…`) remapped to the prefixed scheme (`DEC-75-…`, `VER-171-…`, `WFL-130-…`); (b) **141 leaked `file://` absolute paths** (pointing at the author's local workspace) converted to relative links or delinked; (c) removed duplicate `wiki/` and `docs/wiki/` trees (canonical wiki is `Athena-Public.wiki/`); (d) fixed a scrub-corrupted portfolio URL in `docs/protocols/content/220`.
- **CI Link Enforcement**: Added `.github/scripts/check_links.py` (resolves links against both the source dir and repo root, skips externals + wiki-relative links) and wired it into `link-checker.yml`. The previous shell step counted failures in a subshell and never failed the build; CI now **exits non-zero on any dead internal link**, so rename drift is caught on push.
- **TAG_INDEX Trim**: Replaced the stale 119-line hand-maintained reverse-index (a private-system artifact) with a concise concept stub. Inbound references stay valid; the bloat and partial breakage are gone.
- **Date Bump**: All touched docs updated to 19 June 2026.

---

## v9.9.2-sync (17 June 2026)

**Count Refresh + TOP_10 Rerank**: Synchronized all public documentation to current system state.

### Key Changes

- **TOP_10_PROTOCOLS.md Rewrite**: Re-ranked from theoretical importance to empirically-validated behavioral impact. 5 protocols promoted (PAT-574 Substance Decode, P003 Revealed Preference, MP-15 Preparation Asymmetry, BUS-96 Income Hierarchy, DEC-330 Aoy's Fried Rice), 5 demoted. MCDA criteria updated with new "Empirical Behavioral Impact" dimension (30% weight).
- **Count Sync**: Protocols 402 active / 34 archived / 436 total (was 400/32/432). Skills 41 active (was 40). Scripts 253 (was 251). Memory files 3,797 (was 3,729). CANONICAL tiers updated (40 T1, 156 T2, 3 T3).
- **Session Count Normalization**: Standardized to "1,800+" across all docs (was inconsistent between "1,500+", "1,800+", "1,900+").
- **Date Bump**: All touched docs updated to 17 June 2026.

---

## v9.9.2 (10 June 2026)

**Privacy Hard Wall + Mechanical Accountability**: Hardened the public-release pipeline and added structural accountability infrastructure.

### Key Changes

- **Allowlist Deploy Model**: Replaced the blocklist (`.syncignore`) sync model with an explicit allowlist (`examples/config/public_manifest.example.yaml`). Files not listed are blocked by default — the safe failure direction is over-blocking, not over-exposing.
- **Pre-Deploy Scanner** (`scripts/pre_deploy_scan.sh`): 3-gate mandatory pre-flight — Gate 1 secrets/API keys (hard abort), Gate 2 PII heuristics (review warnings), Gate 3 blocked file patterns (hard abort).
- **Deploy Workflow v2.0** (`examples/workflows/deploy.md`): Documents the full allowlist pipeline, sanitization protocol ("Consent Wall"), and explicit never-publish categories.
- **Behavioral Accountability Surface**: `/start`, `/ultrastart`, `/end` now read/write `.agent/state/accountability_status.json` — a mechanical commitment-tracking loop (boot reads → surfaces → close writes). Advisory only; no gates.

---

## v9.4.0 (04 March 2026)

**Biological Stack Architecture**: Upgraded routing layer from 3 components to a full biological architecture: 8 Cognitive Systems (Organ System), 15 Cognitive Clusters (Organs), and 5 new protocols (P504-P508).

### Key Changes

- **Cognitive Systems Layer (`P507`)**: Added a macro-routing layer above clusters. 8 systems map to human need archetypes: Survival, Life Decision, Trading, Social, Execution, Growth, Learning, and Maintenance.
- **Intent Classifier (`P508`)**: Replaced flat keyword matching with an 8-question top-down diagnostic tree that routes queries to the correct Cognitive System.
- **`CLUSTER_INDEX.md`**: Updated from 3 starter clusters to the full 15-cluster production map. Linked all clusters to their parent Cognitive Systems.
- **Problem Diagnostics (`P504`)**: New 5-gate problem framing framework to prevent solving the wrong problem.
- **`ensure_env.sh` Fix**: Script now falls back to system Python if no `.venv` is found, reducing onboarding friction for users avoiding virtual environments.

### Verification

| Metric | Result |
|--------|--------|
| Cognitive Systems | 8 |
| Cognitive Clusters | 15 |
| New Protocols | 5 |
| `pyproject.toml` | v9.4.0 |

---

## v9.3.1 (03 March 2026)

**Cross-Model Audit Fixes**: Resolved 4 missing GitHub releases (v9.2.7–v9.3.0), corrected stale file count claims, relocated Windows compatibility section, synced dates.

### Key Changes

- **File Count Correction** (`README.md`): Updated "370+ Markdown" → "350+" (actual: 354) and "230+ Python scripts" → "600+" (actual: 651). Counts drifted after v9.2.9 dead-skill pruning.
- **Windows Section Relocation** (`README.md`): Moved dangling `## Windows Compatibility` from below the footer into a collapsible `<details>` block under Quickstart.
- **GitHub Release Sync**: Created v9.3.1 release covering v9.2.7–v9.3.0 changelog summaries.
- **Date Sync**: Updated README and CHANGELOG dates to 03 March 2026.

---

## v9.3.0 (02 March 2026)

**Onboarding Friction Audit**: Restructured dependencies, added virtual environment instructions, and fixed 6 onboarding blockers for new users.

### Key Changes

- **Dependency Restructuring** (`pyproject.toml`): Moved `torch`, `sentence-transformers`, `flashrank`, `dspy-ai`, `anthropic`, `supabase`, `google-generativeai` from core dependencies to optional groups (`[search]`, `[cloud]`, `[full]`). Default `pip install -e .` now completes in ~30s without downloading 2GB of PyTorch.
- **Virtual Environment Instructions** (`README.md`, `GETTING_STARTED.md`, `FAQ.md`): Added explicit `python3 -m venv .venv` step to Quickstart. Prevents PEP 668 `externally-managed-environment` errors on macOS Homebrew and Ubuntu 23.04+.
- **Two-Tier Install Path** (`README.md`): Lightweight install (default) vs `pip install -e ".[full]"` (vector search + reranking).
- **PEP 668 Troubleshooting** (`FAQ.md`): New troubleshooting entry for the most common install blocker.
- **Stale Path Fix** (`examples/workflows/start.md`): Replaced hardcoded `file:///Users/[AUTHOR]/...` absolute paths with relative paths.
- **URL Fix** (`init.py`): Fixed `[AUTHOR]87` placeholder in init output URL.
- **`requirements-lite.txt`** (NEW): Minimal dependency file for users who want the core framework without ML deps.

### Verification

| Metric | Result |
|--------|--------|
| Core install deps | 5 (was 11) ✅ |
| Install time (default) | ~30s (was 5-10 min) ✅ |
| PEP 668 addressed | 3 docs ✅ |
| Stale paths fixed | 3 ✅ |

---

## v9.2.9 (02 March 2026)

**Ultrathink v4.1 HITL Bypass + Micro-Pruning**: Added Human-in-the-Loop manual execution path to `/ultrathink`, pruned 10% dead skills for 100% cognitive cluster coverage, and fixed all broken references.

### Key Changes

- **Ultrathink v4.1**: Added Option B (HITL Manual Sandbox) — users can execute the 4 parallel reasoning tracks directly in the Gemini UI at zero API cost, then paste outputs back.
- **Micro-Pruning**: Removed `ui-ux-pro-max/` workflow (skill deleted from private repo). Fixed broken `file://` path in `refactor-code.md`.
- **`generate_skill_index.py`**: Removed dead `sickn33_collection` vendor block (referencing deleted submodule).
- **Cognitive Cluster Coverage**: Updated from 19/21 (90%) to 19/19 (100%) — all orphan skills eliminated.
- **Orchestrator v4.1**: Top-level imports, modern type hints (`dict`/`list`/`tuple`), rate-limit retry with 30s backoff, async deadlock fix.

### Verification

| Metric | Result |
|--------|--------|
| Broken references fixed | 4 ✅ |
| Security scans passed | 3/3 ✅ |
| Cluster coverage | 100% ✅ |
| Lines removed (net) | -4,192 ✅ |

---

## v9.2.8 (27 February 2026)

**Skill Template Expansion**: Added 5 starter skill templates across 4 categories for new Antigravity users. Skills are copy-paste ready — `cp -r examples/skills/<skill> .agent/skills/`.

### New Skills

| Path | Description |
|------|-------------|
| `examples/skills/coding/spec-driven-dev/` | Build a design spec before writing code |
| `examples/skills/research/deep-research-loop/` | Structured multi-source research workflow |
| `examples/skills/quality/red-team-review/` | Adversarial QA review for any artifact |
| `examples/skills/decision/mcda-solver/` | Multi-criteria decision matrix calculator |
| `examples/skills/workflow/context-compactor/` | Compress context to stay within token limits |

### Other Changes

- **`examples/skills/README.md`**: Rewritten with full directory tree, AG Quick Start instructions, and skill creation guide.

---

## v9.2.7 (26 February 2026)

**Risk-Proportional Triple-Lock + Tier 0 Context Summaries**: Engineered the min-latency × max-effectiveness optimization. The Triple-Lock is no longer a flat tax on every query — it's now risk-proportional with three tiers. Boot sequence gains zero-cost context pre-computation.

### Key Changes

- **Risk-Proportional Triple-Lock** (`governance.py`): Added `RiskLevel` enum (SNIPER / STANDARD / ULTRA). SNIPER queries (Λ < 10) bypass mandatory search — direct answer. STANDARD/ULTRA enforce full Triple-Lock. Default is STANDARD (robustness bias: `cost(false_negative) >> cost(false_positive)`). Risk level auto-resets after each verification.
- **Tier 0 Context Summaries** (`context_summaries.py`, NEW): Pre-computes 500-char compressed summaries of all 6 Memory Bank files at boot. Uses hash-based delta detection — only regenerates when source changes. Cached to `.agent/state/context_cache/`. Zero API cost.
- **Boot Orchestrator** (`orchestrator.py`): Context summary generation integrated as parallel worker #7 in the ThreadPoolExecutor. Zero sequential boot latency added.
- **REFERENCES.md**: Added 3 new academic citations (Shannon, Satisficing, Antifragility).
- **README**: Updated tech stack routing description to "Risk-Proportional Triple-Lock".

### Design Principles (Three Laws)

1. **Measure latency over the full cycle, not per-response.** Rework is the real latency tax.
2. **Phase-separate classification from execution.** Fast routing, robust processing. Never blend.
3. **When the classifier is uncertain, always round toward robustness.** The cost asymmetry makes this the only rational default.

### Verification

| Metric | Result |
|--------|--------|
| Governance SNIPER bypass | Verified ✅ |
| SNIPER auto-reset to STANDARD | Verified ✅ |
| STANDARD/ULTRA enforcement | Verified ✅ |
| Context summaries (6/6 files) | Pre-computed ✅ |
| Cache retrieval | Functional ✅ |
| All new code | Lint-clean ✅ |

---

## v9.2.6 (25 February 2026)

**Kilo Code + Roo Code IDE Integration**: Expanded agent compatibility to include Kilo Code and Roo Code. Fixed Windows encoding issue.

### Key Changes

- **IDE Support**: Added `athena init --ide kilocode` and `athena init --ide roocode` commands.
- **`COMPATIBLE_IDES.md`**: New documentation page listing all supported IDEs with setup instructions.
- **Windows Encoding Fix**: Resolved UTF-8 encoding issue on Windows platforms.
- **Issue #19**: Closed (IDE compatibility question).

---

## v9.2.5 (24 February 2026)

**Life Integration Protocol Stack + Formal Proof Standard**: Extended the reasoning pipeline from domain-specific rigor to domain-general life integration. New protocols for cross-domain constraint propagation, personalized learning, and emotional auditing.

### Key Changes

- **Protocol 381 (Formal Proof Standard)**: New — 6 rules for mathematical proofs and mechanism design (Derive Never Assert, Steelman Alternatives, Numerical Examples, Scope Boundaries, Adversarial Robustness, Dynamic Extensions).
- **Protocol 382 (Cross-Domain Constraint Propagation)**: New — prevents domain-siloed advice by auto-surfacing time/energy/money conflicts across life domains.
- **Protocol 383 (Personalized Learning Acquisition)**: New — 90-day outcome mapping, spaced repetition scaffolding, plateau detection.
- **Protocol 000 Extended (8-Step Audit Loop)**: Added Step 0.3 (Emotional Audit), Step 0.5 (Assumption Register), Step 1.5 (Stakeholder Map), Step 3.7 (Sensitivity Sweep), and "Depth over Checkbox" quality rule.
- **Core Identity §0.4 Expanded**: Added Post-Generation Self-Audit (9-item checklist, Λ > 60) and Life-Domain Protocol Trigger Map (10 autonomic triggers).
- **`/review` Workflow**: New weekly integration review — cross-domain health check, constraint conflict detection, decision triage.

### Verification

| Metric | Result |
| --- | --- |
| Protocol 000 steps | 4 → 8 ✅ |
| New protocols created | 3 (381, 382, 383) ✅ |
| Trigger map coverage | 10 life-domain rules ✅ |
| Benchmark proof (Alderia v2.1) | 87/100 (Red-Team verified) ✅ |

---

## v9.2.3 (21 February 2026)

**Multi-Agent Safety Hardening + Issue Deflection**: Integrated architectural patterns from Claude Code and OpenClaw audits. Added self-service support gates.

### Key Changes

- **Protocol 413 v1.1**: Added Unrecognized File Handling, Lint/Format Auto-Resolution, and Focus Discipline sections (sourced from OpenClaw).
- **AGENTS.md**: Added Multi-Agent Safety section to both root and Athena-Public. Updated pattern source attribution.
- **CLAUDE.md Symlinks**: Created `CLAUDE.md -> AGENTS.md` symlinks for cross-IDE agent compatibility.
- **SUPPORT.md**: New self-service support file — "Ask Athena First" philosophy.
- **Issue Templates**: All 3 templates (bug, question, feature) updated with Athena-first gates. Feature requests now nudge toward PRs.
- **CONTRIBUTING.md**: Added "Before You Open an Issue" section, elevated PR submission to #1 contribution method.
- **SECURITY.md**: Fixed stale version reference (v1.5.x → v9.x).

### Verification

| Metric | Result |
|--------|--------|
| Protocol 413 version | 1.1 ✅ |
| CLAUDE.md symlinks | Created (root + Athena-Public) ✅ |
| Issue templates | 3/3 updated ✅ |

---

## v9.2.2 (21 February 2026)

**S-Tier README Refactor + Docs Restructure**: Rewrote README from 671→224 lines. Created 4 new documentation pages.

### Key Changes

- **README**: Complete rewrite — removed verbose sections, added mermaid flow diagram, Linux analogy table, collapsible use cases.
- **New Docs**: `YOUR_FIRST_SESSION.md`, `TIPS.md`, `IMPORTING.md`, `CLI.md` — content moved from README to dedicated pages.
- **Version Badge**: Bumped to v9.2.2.

---

## v9.2.1 (20 February 2026)

**Deep Audit & PnC Sanitization**: Sanitized 17 patterns across 13 files. Ensured no private-and-confidential data in public repo.

### Key Changes

- **PnC Audit**: Scanned all public files for leaked personal data, credentials, and private references. 17 patterns sanitized across 13 files.
- **Collapsible Use Cases**: Converted 6 detailed use case descriptions into dropdown menus for cleaner README.
- **Reddit Views**: Updated badge to 1M+ (aggregated across all threads).

---

## v9.2.0 (17 February 2026)

**Sovereignty Convergence**: Root↔Public unification via cherry-pick. Security hardening, SDK maturation, and full surface sync.

### Key Changes

- **CVE-2025-69872 Patch**: DSPy DiskCache vulnerability mitigated at SDK level.
- **Semantic Cache**: LRU with disk persistence + cosine similarity matching for repeat queries.
- **FlashRank Reranking**: Local cross-encoder for search quality (no external API calls).
- **8 New SDK Modules**: `security`, `diagnostic_relay`, `shutdown`, `cli/`, `heartbeat`, `agentic_search`, `schema.sql`.
- **5 CodeQL Fixes**: URL sanitization (`archive.py`), clear-text log redaction (`daily_briefing.py`, `self_optimize.py`, `pattern_recognition.py`), file permissions.
- **Wiki Sync**: All 6 wiki pages updated to v9.2.0.
- **Profile/Website Sync**: GitHub profile README, `about.astro`, `athena.astro`, `athena_kb.json` updated.

### Verification

| Metric | Result |
|--------|--------|
| pyproject.toml version | 9.2.0 ✅ |
| CodeQL alerts | 5 fixed ✅ |
| Test suite | 17/17 pass ✅ |

---

## v9.1.0 (17 February 2026)

**Deep Audit & Sync**: Fixed 15 issues including dead links, version drift, dependency sync, AGENTS.md path errors, and workflow count corrections. Cleaned tracked artifacts.

### Key Changes

- **15 Issues Fixed**: Dead links, version drift, dependency sync, workflow counts.
- **AGENTS.md**: Fixed path errors and stale references.
- **Tracked Artifacts**: Cleaned stale build outputs.

---

## v9.0.0 (16 February 2026)

**First-Principles Workspace Refactor**: Complete structural audit and cleanup of the entire workspace. Zero regressions.

### Key Changes

- **Root Cleanup**: Moved 10 loose files (trading sims, drafts, audit docs) to proper `.context/` subdirectories. Deleted 2 root-level duplicates (`safe_boot.sh`, `DEAD_MAN_SWITCH.md`). Root directory reduced from 28 files → 14.
- **Build Artifacts**: Deleted `.agent/athena_sdk.egg-info/`, cleaned `.agent/temp/` and `.agent/temp_backup/`, removed stale `Athena-Public` runtime files (`athenad.log`, `.athenad.pid`).
- **Session Log Hygiene**: Archived 114 stub session logs (<500 bytes) to `session_logs/archive/stubs/`. Deleted 3 duplicate `2.md` files and 1 `.bak`. Fixed extensionless `2026-01-09-session-04`.
- **Dead Weight**: Archived `.framework/v7.0` → `.framework/archive/`. Archived orphan root `skills/` directory. Archived `winstonkoh87_backup/` and `Athena-Public-swarms/` → `.context/archive/`. Removed empty `.context/logs/`.
- **`.gitignore` Hardened**: Added `athenad.log`, `.athenad.pid`, `*.egg-info/` to prevent runtime artifacts in git.

### Verification

| Metric | Result |
|--------|--------|
| Test Suite | 17/17 passed ✅ |
| Boot Sequence | Clean exit ✅ |
| Git Status | 166 tracked changes (all expected) ✅ |

---

## v8.3.1 (11 February 2026)

**Viral Validation Release**: 360K+ Reddit views, 867+ upvotes, 2,900+ shares. #4 r/ChatGPT, #1 r/GeminiAI.

### Key Changes

- **Reddit Viral**: 360K+ views across r/ChatGPT (#4) and r/GeminiAI (#1), 867+ upvotes, 2,900+ shares
- **GitHub Stars**: 114 stars (from 13 pre-launch)
- **Model Upgrade**: Claude Opus 4.5 → 4.6 across all docs
- **Three-Phase Token Budget**: Formalized robustness vs. efficiency philosophy
  - Boot/End: Robustness (deterministic, no shortcuts)
  - Middle: Adaptive Latency (efficiency, scale to query)
- **Stats Verification**: All README stats verified against user-confirmed values

### Verification

| Metric | Result |
|--------|--------|
| Reddit Views | 360K+ ✅ |
| GitHub Stars | 114 ✅ |
| Opus References | All updated to 4.6 ✅ |

---

## v8.2.1 (09 February 2026)

**Metrics Sync & Architecture Refactor**: Updated session count and fixed automation scripts.

### Key Changes

- **Session Count**: Synced to 1073+ sessions
- **Automation Fix**: Repaired `generate_tag_index.py` path in `batch_audit.py` (script migrated to SDK location)
- **Orphan Remediation**: Linked 2 orphan files to Session_Observations.md
- **Tech Debt Reconciliation**: Fixed conflicting status for Hash-Based Delta Sync

### Verification

| Metric | Result |
|--------|--------|
| `batch_audit.py` | 5/5 scripts pass |
| Orphan count | 0 |
| Tag Index | 8,079 tags |

---

## v1.6.0 (08 February 2026)

**Curated Enhancement + Cleanup**: Added new protocols, SDK modules, scripts, and workflows. Removed legacy framework and duplicate files.

### Key Changes

- **+17 Protocols**: Added engineering (git-worktree, micro-commit, context-compaction, vibe-engineering, wizard-of-oz), decision (premise-audit, first-principles, MCDA, base-rate, ergodicity), research (deep-research-loop, cyborg-methodology, agentic-absorption), strategy (validation-triage, product-market-fit, paint-drop, priority-management)
- **+SDK Modules**: Added `src/athena/auditors/` (8 audit scripts) and `src/athena/generators/` (9 generator scripts)
- **+3 Scripts**: `athena_status.py`, `auto_tagger.py`, `code_indexer.py`
- **+2 Workflows**: `/due-diligence`, `/brand-generator`
- **Removed**: `.framework/v7.0/` (vestigial), 9 duplicate Snake_Case protocol files

### New Totals

| Metric | Count |
|--------|-------|
| Protocols | 87 |
| Scripts | 12 |
| Workflows | 14 |
| Case Studies | 11 |

---

## v1.5.2 (04 February 2026)

**Repository Enhancement**: Added skills framework, protocol exports, and knowledge graph.

### Key Changes

- **Protocol 416 (Agent Swarm)**: Exported parallel agent orchestration pattern to `examples/protocols/workflow/`
- **Skills Framework**: New `examples/skills/` directory with:
  - `coding/diagnostic-refactor/SKILL.md` — "Surgeon's Scan" pattern for code analysis before editing
  - README explaining skill structure and usage
- **KNOWLEDGE_GRAPH.md**: Compressed relationship map of Athena concepts and protocols
- **Session Logs Examples**: Added `examples/session_logs/` with example format and README
- **AGENTS.md**: Added passive context pattern (Vercel research)

### New Files

| Path | Description |
|------|-------------|
| `examples/protocols/workflow/416-agent-swarm.md` | Parallel worktree orchestration |
| `examples/skills/README.md` | Skills framework overview |
| `examples/skills/coding/diagnostic-refactor/SKILL.md` | Code diagnosis skill |
| `docs/KNOWLEDGE_GRAPH.md` | Compressed concept index |
| `examples/session_logs/README.md` | Session log format guide |
| `examples/session_logs/example-session.md` | Complete example |

---

## v1.5.1 (01 February 2026)

**SDK Parity & CLI-First Documentation**: Added `athena save` command and refactored GETTING_STARTED.md.

### Key Changes

- **`athena save` Command** (NEW): SDK-native session checkpointing via `python -m athena save "summary"`
- **Workflow Templates**: Updated `/start`, `/end`, `/save` to use SDK commands instead of manual scripts
- **GETTING_STARTED.md**: Refactored from 312 lines (7 steps) to 162 lines (3 steps), CLI-first approach
- **`init` Templates**: Now generates `save.md` workflow alongside `start.md` and `end.md`

---

## v8.1.0 (31 January 2026)

**Metrics Sync & Case Study Expansion**: Updated public metrics to reflect Session 995 and added new case studies.

### Key Changes

- **Metrics Sync**: Updated README and BENCHMARKS to reflect Session 995, 308 Protocols, and 146 Scripts.
- **Case Study Expansion**: Linked CS-120 (Vibe Coding), CS-140 (Silent Partner), and CS-144 (Auto-Blog) in README.
- **Library Consolidation**: Cleaned stale "150+" protocol references to reflect 308 canonical protocols.
- **Date Alignment**: Enforced Jan 31 2026 update across all core documentation.

## v8.0-Stable (30 January 2026)

**Zero-Point Refactor**: Sovereign Environment hardened, score-modulated RRF weights rebalanced.

### Key Changes

- **Sovereign Environment**: Consolidated silos into `.context/`, created `settings.json`, `ensure_env.sh`
- **Score-Modulated RRF**: Formula updated to `contrib = weight * (0.5 + doc.score) * (1/(k+rank))`
- **Weight Rebalance**: GraphRAG 3.5x → 2.0x, Vector 1.3x → 2.0x, Canonical boosted to 3.0x
- **Metrics**: Sessions 995, Protocols 308, Case Studies 42

> **Note on Protocol Count**: The drop from 285 (v1.2.8) to 150+ reflects a \"Great Purge\" audit that removed redundant, experimental, and superseded protocols. The count now reflects only **production-grade, actively-maintained** protocols.

---

## v8.1-Performance (30 January 2026)

**Semantic Cache & Latency Optimization**: Implemented true semantic caching for intelligent query reuse.

### Key Changes

- **Semantic Caching**: Upgraded `QueryCache` to store query embeddings and perform cosine similarity matching (threshold 0.90). Similar queries now return cached results instantly.
- **Search Latency**: Reduced from 30s+ to <5s (exact match) and ~0s (semantic match).
- **Pre-Warming**: Boot sequence now pre-caches 3 "hot" queries (`protocol`, `session`, `user profile`) for instant first-search response.
- **GraphRAG Optimization**: Added `--global-only` flag to skip redundant local model loading.

### Verification

| Query Type | Before | After |
|------------|--------|-------|
| First Search | 30s+ (hanging) | **4.71s** |
| Exact Cache Hit | N/A | **~0.00s** |
| Semantic Cache Hit | N/A | **~0.00s** |

---

## v1.3.0 (10 January 2026)

**Framework Materialization**: Made Athena-Public a *functional* framework, not just documentation.

### Key Changes

- **Functional Boot Orchestrator**: Replaced mock `lambda: True` stubs with real logic that:
  - Creates `session_logs/` directory structure
  - Generates timestamped session log files
  - Verifies Core_Identity.md integrity (SHA-256)
  - Primes semantic memory (if Supabase configured)
- **`examples/framework/Core_Identity.md`** (NEW): Sanitized Laws #0-6, Committee of Seats, Λ scoring
- **MANIFESTO.md**: Added "Bionic Unit" and "Law #6: Triple-Lock" sections
- **RISK_PLAYBOOKS.md**: Added Tier Classification legend (Tier 1/2/3 with icons)
- **Metrics**: Sessions 810, Protocols 285

### Philosophy

*From*: "Here is the author's Brain."
*To*: "Here is the Framework to Build Your Own Brain."

The public repo now provides the *engine*, not just the *manual*.

---

## v1.2.9 (09 January 2026)

**Docs & Insights Update**: README enhanced with new positioning insights.

### Key Changes

- **Sessions**: 805 (synced from workspace)
- **Featured Badge**: Added r/GeminiAI #2 Daily badge
- **"Why This Matters" Section**:
  - Added "Zero operational burden" insight — single-user local tool = real complexity, zero ops chaos
  - Added "Bilateral growth" insight — system evolves alongside user

**Rationale**: Captured positioning insights from session discussions for recruiter clarity.

---

## v1.2.8 (06 January 2026)

**Grand Alignment Refactor**: Supabase schema hardened (11 tables + RLS), Memory Insurance layer stabilized.

### Key Changes

- **Metrics Corrected**: Protocols audited to 285, sessions at 768, scripts at 122
- **Memory Insurance**: Formalized the concept of Supabase as disaster recovery layer, not just search
- **Schema Hardening**: All 11 Supabase tables now have RLS enabled and hardened search paths

**Rationale**: The previous protocol count (332) included archived items. This release establishes accurate canonical metrics.

---

## v1.2.6 (05 January 2026)

**Stats Sync**: 605 sessions, 277 protocols, 119 scripts

### Backend Refactor: `athena.memory.sync`

Major architectural cleanup of the Supabase sync pipeline:

- **`supabase_sync.py`**: Refactored to use the `athena` SDK pattern. Cleaner separation between embedding generation and database operations.
- **`public_sync.py`**: New tool for sanitized sync to `Athena-Public`. Ensures private memories never leak to the public repository.
- **`athena.tools.macro_graph`**: Added macro-level knowledge graph tooling for visualizing cross-file relationships.

**Rationale**: The previous sync scripts were monolithic and tightly coupled. This refactor enables:

- Independent testing of embedding vs. storage logic
- Safer public sync with explicit sanitization
- Foundation for future multi-tenant support

### Governance: Cognitive Profile Refinements

Integrated red-team feedback into Athena's cognitive profile:

| Change | Before | After |
|--------|--------|-------|
| **Bionic vs Proxy Mode** | Ambiguous distinction | Explicit: Bionic = independent thinking, Proxy = drafting voice |
| **Confidence Scoring** | Informal | Percentages require empirical data + falsification checks |
| **Dehumanizing Language** | Hard invariant | Relaxed for biological/predatory frames when contextually appropriate |

**Source**: External red-team audit (Session 560-571)

---

## v1.2.5 (04 January 2026)

**Stats Sync**: 277 protocols; Python badge fix (3.13)

---

## v1.2.4 (04 January 2026)

**README Restructure**: Collapsed technical sections into "Further Reading" dropdowns to improve readability for new visitors.

---

## v1.2.3 (03 January 2026)

**Stats Correction**: 269 protocols, 538 sessions, 117 scripts

---

## v1.2.2 (02 January 2026)

**Stats Sync**: 248 protocols, 560 sessions, 97 scripts; removed off-topic content from README.

---

## v1.2.1 (01 January 2026)

**README Overhaul**:

- Added "Process" section (The Schlep) with phase breakdown
- Added Security Model section with data residency options
- Rewrote narrative to emphasize co-development with AI

---

## v1.2.0 (01 January 2026)

**New Year Sync**: 246 protocols, 511 sessions

---

## v1.1.0 (December 2025)

**Year-End Sync**: 238 protocols, 489 sessions

---

## v1.0.0 (December 2025)

**Initial Public Release**:

- SDK architecture (`src/athena/`)
- Quickstart examples
- Core documentation
