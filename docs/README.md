# Athena Documentation Index

Welcome to the documentation for **Project Athena** — a local-first cognitive infrastructure, decision engine, and governance harness for AI agents.

## Documentation Map

### Architecture & System Design
- [ARCHITECTURE.md](ARCHITECTURE.md) — Comprehensive technical blueprint, core architecture, memory subsystems, and cognitive stack model.
- [SEMANTIC_SEARCH.md](SEMANTIC_SEARCH.md) — Hybrid vector search architecture, Reciprocal Rank Fusion (RRF), cross-encoder re-ranking, and caching layer.
- [VECTORRAG.md](VECTORRAG.md) — pgvector embedding sync, chunking internals, and RPC design.
- [RERANKER.md](RERANKER.md) — Cross-encoder reranker architecture and scoring details.
- [EXOCORTEX.md](EXOCORTEX.md) — Exocortex knowledge-base indexing, multi-channel retrieval CLI, and configuration guide.
- [MEMORY_BANK.md](MEMORY_BANK.md) — Persistent context structure and session continuity.
- [KNOWLEDGE_GRAPH.md](KNOWLEDGE_GRAPH.md) — Entity-relationship concept index for cross-session pattern detection.
- [GRAPHRAG.md](GRAPHRAG.md) — Historical GraphRAG evaluation and S435 retirement rationale.
- [LOCAL_MODE.md](LOCAL_MODE.md) — Offline and air-gapped local execution mode.
- [USER_DRIVEN_RSI.md](USER_DRIVEN_RSI.md) — Recursive Self-Improvement (RSI) protocol driven by user signals, feedback loops, and calibration mechanisms.
- [CAPABILITIES.md](CAPABILITIES.md) — Shipped system capabilities, operational status, and verification matrix.
- [FEATURES.md](FEATURES.md) — Complete feature overview with examples.
- [SPEC_SHEET.md](SPEC_SHEET.md) — Technical specifications, operational modes, and benchmarks.
- [REQUIREMENTS.md](REQUIREMENTS.md) — Runtime prerequisites and environment dependencies.
- [ENGINEERING_DEPTH.md](ENGINEERING_DEPTH.md) — Technical deep dives, architectural tradeoffs, and honest mechanism boundaries.
- [BENCHMARKS.md](BENCHMARKS.md) — Strict Anti-Goodhart retrieval evaluation, KV cache TTFT benchmarks, and reproducible harnesses.
- [CLI.md](CLI.md) — Athena CLI command reference (`init`, `doctor`, `check`, decision and RAG entrypoints).
- [MCP_SERVER.md](MCP_SERVER.md) — Model Context Protocol tool server setup (`athena` + `duckdb-local`) and tool contracts.
- [COMPATIBLE_IDES.md](COMPATIBLE_IDES.md) — Supported IDEs (Claude Code, Antigravity, Cursor, Gemini CLI, VS Code, Kilo Code, Roo Code).
- [WORKFLOWS.md](WORKFLOWS.md) — Boot/close lifecycle (`/start`, `/end`, `/ultrastart`, `/ultraend`) and slash-command reference.
- [SECURITY.md](SECURITY.md) — Data residency, permissioning layer, capability tokens, and Secret Mode architecture.
- [TECH_DEBT.md](TECH_DEBT.md) — Active technical debt ledger and known gate gaps.
- [ROADMAP.md](ROADMAP.md) — Planned capabilities and engineering milestones.
- [wiki/README.md](wiki/README.md) — Vendored GitHub Wiki mirror (`Architecture-Overview`, `Philosophy`, `Use-Cases`, `Workflow-Reference`).

### Onboarding & Guides
- [GETTING_STARTED.md](GETTING_STARTED.md) — Step-by-step installation, environment setup, and CLI verification.
- [YOUR_FIRST_SESSION.md](YOUR_FIRST_SESSION.md) — Hands-on walkthrough of a complete agent session lifecycle (`/start` to `/end`).
- [YOUR_FIRST_AGENT.md](YOUR_FIRST_AGENT.md) — Building a custom agent in 5 minutes.
- [DEMO.md](DEMO.md) — Guided demonstration script and walkthrough.
- [IMPORTING.md](IMPORTING.md) — Importing existing Markdown and notes into Athena memory.
- [UPDATING.md](UPDATING.md) — Safe upgrade guide for preserving personal context while pulling upstream Athena releases.
- [BEST_PRACTICES.md](BEST_PRACTICES.md) — Recommended operating habits and workflow patterns.
- [TIPS.md](TIPS.md) — Practical tips for daily Athena usage.
- [PROJECT_IDEAS.md](PROJECT_IDEAS.md) — Real-world starter projects that compound agent memory.
- [MULTI_MODEL_STRATEGY.md](MULTI_MODEL_STRATEGY.md) — Orchestrating Gemini, Claude, and GPT across tasks.
- [FAQ.md](FAQ.md) — Frequently asked questions regarding local-first deployment, vector synchronization, and IDE integration.

### Governance, Philosophy & Principles
- [WHY_ATHENA.md](WHY_ATHENA.md) — Why local-first stateful memory matters vs. stateless chat platforms.
- [MANIFESTO.md](MANIFESTO.md) — Core philosophy: "Own the state. Rent the intelligence." Augmentation over delegation.
- [WHAT_IS_AN_AI_AGENT.md](WHAT_IS_AN_AI_AGENT.md) — Primer on AI agents, memory, and tool-use architecture.
- [ABOUT_ME.md](ABOUT_ME.md) — Background, origin story, and systemic rationale behind Athena's cognitive infrastructure.
- [DISCIPLINE.md](DISCIPLINE.md) — Operational discipline invariants and anti-bloat constraints.
- [META_PATTERNS.md](META_PATTERNS.md) — Cross-domain behavioral and structural meta-patterns.
- [CASE_STUDIES.md](CASE_STUDIES.md) — Anonymized cross-domain empirical case studies.
- [USE_CASES.md](USE_CASES.md) — Real-world applications across engineering, research, trading, and life decisions.
- [TOP_10_PROTOCOLS.md](TOP_10_PROTOCOLS.md) — MCDA-ranked highest-leverage decision protocols.
- [TRILATERAL_FEEDBACK.md](TRILATERAL_FEEDBACK.md) — Multi-model adversarial review protocol.
- [SCHEDULED_TASKS.md](SCHEDULED_TASKS.md) — Autonomous scheduled self-RSI and backpressure design.
- [ZERO_ITERATION_AGENT_HARNESS.md](ZERO_ITERATION_AGENT_HARNESS.md) — Zero-iteration verification and harness architecture.
- [TAG_INDEX.md](TAG_INDEX.md) — Global hashtag cross-reference index.
- [GLOSSARY.md](GLOSSARY.md) — Core terminology, laws, and reasoning modes.
- [REFERENCES.md](REFERENCES.md) — Verified academic and industry bibliography.
- [CHANGELOG.md](CHANGELOG.md) — Detailed version history, chronological releases, and technical migration notes.

### Protocols
- [protocols/](protocols/) — Public examples of structured decision protocols, adversarial reviews, and workflow contracts.

---

> For questions or community contributions, see [CONTRIBUTING.md](../.github/CONTRIBUTING.md) and [SECURITY.md](../.github/SECURITY.md).
