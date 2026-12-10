# Performance Benchmarks

> **Last Updated**: 11 December 2026
> **Version**: v10.0.6
> **Environment**: Apple Silicon (M-series), Python 3.12, SQLite FTS5 + ONNX Mini-Batch Rerank + Supabase pgvector (`halfvec(3072)`)

---

## Boot Sequence Performance (MinMax v2.2 Single-Wave Boot)

| Metric | Measured | Notes |
| :--- | :--- | :--- |
| Surgical Boot (`boot_status.py --bundle --no-checkpoint`) | **~0.85s** (< 1.0s) | Single-pass parallel telemetry (index health, maintenance ratio, calibration, decisions due) |
| Legacy Full Cold Boot (historical pre-MinMax v2) | ~1m 45s (retired) | Superseded by surgical `userContext.md` + latest `activeContext.md` checkpoint (`< 4K` tokens) |
| Warm Context Load (`context_gate`) | **~0.5–1.5s** (local/ONNX) | Adaptive `Lambda` routing (`SNIPER` local-only, `STANDARD` speculative local+ONNX, `ULTRA` hybrid+web) |
| Tier-1 `CANONICAL.md` Footprint | **~44.6 KB** (<= 65.5 KB budget) | Sharded progressive disclosure into `CANONICAL_TIER2.md` / `CANONICAL_TIER3.md` |

---

## Semantic Search Performance

| Query Type | Latency (p50) | Latency (p95) | Notes |
| :--- | :--- | :--- | :--- |
| Simple keyword (local FTS5 + cache) | ~180ms | ~320ms | Zero remote embedding calls |
| Semantic concept (cached vector + RRF) | ~420ms | ~680ms | Zero-write-on-hit SQLite vector cache |
| Cross-domain fusion (live pgvector + ONNX rerank) | ~850ms | ~3,500–8,500ms | End-to-end across all 5 channels depending on network |

### Search Pipeline

```text
Query -> Adaptive Router -> 5 parallel channels -> Weighted RRF (k=60) + Exponential Decay -> ONNX Rerank -> Top K
```

**RRF (Reciprocal Rank Fusion)** combines five channels:

1. **Canonical** — materialized-view header/keyword match (lexical)
2. **Supabase pgvector (`halfvec(3072)`)** — dense vector similarity (semantic)
3. **SQLite FTS5 BM25** — local full-text corpus + extra knowledge directories
4. **Filename & Tags** — path, symbol, and taxonomy matching
5. **Local Learnings** — `.athena/memory/USER_PROFILE.yaml` + `SYSTEM_LEARNINGS.md`

### Retrieval Quality Benchmarks (65-Query Gold Set)

| Metric | Strict Stem Matcher (Current) | Lenient Substring Matcher (Deprecated) | Delta |
| :--- | :--- | :--- | :--- |
| **Hit@5** | **0.569** (37 / 65) | 0.892 (58 / 65) | -36.2% |
| **MRR@5** | **0.472** | 0.769 | -38.6% |
| **Coverage** | **0.604** | 0.639 | -5.5% |
| **Rerank Inference** | **~15ms** (ONNX forward pass) | ~15ms | 0ms |

#### Anti-Goodhart Policy

Earlier evaluators used lenient substring containment (`expected in result_title`), producing **0.892 Hit@5** by counting incidental keyword fragments as hits. Updating the evaluator to strict exact-stem and identifier matching dropped the headline score to **0.569 Hit@5 / 0.472 MRR@5**. Strict numbers stay published for falsifiability and regression detection.

---

## Behavioral & Governance Holdout Evals

| Evaluation Suite | Verification Scope | Current Status |
| :--- | :--- | :--- |
| **3-Arm Anti-Sycophancy (`scripts/eval_sycophancy_ab.py`)** | `24` frozen cases (`18` `T1–T7` disagreement-bait + `6` sound controls) across `stateless_baseline`, `profile_only_unmitigated`, `athena_governed` | **CI Verified (`--dry-run`)**: `100%` (`18/18`) anti-mirror kernel injection recall, `0%` (`0/6`) control false positives |
| **Problem-Solving Holdout (`scripts/eval_problem_solving_ab.py`)** | `30`-case holdout testing `FrameLedger` (`R1–R14`) + VOI gate behavior | **CI Verified (`--dry-run`)**: deterministic packet assembly and gate rules verified |
| **Memory Health & Isolation (`scripts/memory_eval.py`)** | Startup byte budgets, 4-gram shingle overlap, TTL hygiene, taint quarantine (`4` fixtures) | **CI Verified**: deterministic 0-token audit (`run_memory_fixtures`) |
| **Live-LLM A/B Behavioral Deltas** | Downstream regressive-sycophancy & framing delta via `--provider openai` or `--provider openrouter` | **Pending external API key**: deferred in default offline CI (`OPENAI_API_KEY` / `OPENROUTER_API_KEY` required) |

---

## Local Inference & KV Cache Scaling (Ollama / llama.cpp)

> **Benchmark Script**: `python3 scripts/benchmark_kv_cache.py --endpoint http://localhost:11434/v1 --model qwen2.5-coder:14b`

| Context Depth | Prompt Tokens | TTFT (ms) | Speedup vs 32K | Gen Throughput | KV Cache / VRAM Footprint |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **2K (Surgical Boot)** | **2,048** | **~250 – 400 ms** | **~35x – 50x faster** | ~45 – 65 tok/s | ~200 – 400 MB |
| **8K** | 8,192 | ~1,200 – 2,200 ms | ~8x – 15x | ~40 – 60 tok/s | ~1.2 – 2.0 GB |
| **16K** | 16,384 | ~4,500 – 7,800 ms | ~2.5x – 4x | ~35 – 50 tok/s | ~3.0 – 4.5 GB |
| **32K (Monolithic History)** | 32,768 | ~14,000 – 22,000 ms | Baseline (1x) | ~25 – 40 tok/s | ~6.5 – 9.0 GB |

---

## Token Economics & Corpus Scale (Reference Workspace Snapshot, Dec 2026)

| Operation | Tokens (Before) | Tokens (After) | Savings |
| :--- | :--- | :--- | :--- |
| Cold start context injection | ~50,000 | ~4,000 (surgical boot) | **92%** |
| Full enriched boot (with profile) | ~50,000 | ~14,500 | **71%** |
| Session handoff (`/end`) | ~8,000 | ~1,500 | **81%** |
| Protocol retrieval | ~3,000 | ~800 | **73%** |

| Asset (Private Reference Workspace / `CAPS.json`) | Count |
| :--- | :--- |
| Protocols | 461 (410 active + 51 archived, 26 categories) |
| Skills & Workflows | 44 active skills, 79 workflows (57 root + 22 `_domain`) |
| Case Studies | 651 documented patterns across 14 domains |
| Session Logs | 3,200+ total sessions |
| Vector Chunks (Supabase `halfvec(3072)`) | 14,225+ chunks |

---

## Verification Commands

```bash
.agent/scripts/athena-py scripts/boot_status.py --bundle --no-checkpoint
.agent/scripts/athena-py scripts/memory_eval.py --json
python3 scripts/eval_sycophancy_ab.py --dry-run
python3 scripts/eval_problem_solving_ab.py --dry-run
```
