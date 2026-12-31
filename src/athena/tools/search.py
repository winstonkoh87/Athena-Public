"""
athena.tools.search
===================

Hybrid RAG Orchestrator (RRF + Rerank).
Integrates Canonical, Tags, Vectors, and Filesystem.
"""

import argparse
import contextlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ALL_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from athena.core.cache import get_search_cache
from athena.core.config import (
    CANONICAL_PATH,
    PROJECT_ROOT,
    TAG_INDEX_AM_PATH,
    TAG_INDEX_NZ_PATH,
    TAG_INDEX_PATH,
)
from athena.core.models import SearchResult

# Lazy imports to speed up CLI startup
# from athena.memory.vectors import ... (Moved inside functions)
# from athena.tools.reranker import ... (Moved inside functions)

# ANSI Colors
BLUE = "\033[94m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

# Optional tokenizer loaded once at import time (never per-query inside telemetry write)
try:
    import tiktoken as _tiktoken_mod
    _TIKTOKEN_ENC = _tiktoken_mod.get_encoding("cl100k_base")
except Exception:
    _TIKTOKEN_ENC = None


def _estimate_tokens(text: str) -> int:
    if _TIKTOKEN_ENC is not None:
        try:
            return len(_TIKTOKEN_ENC.encode(text))
        except Exception:
            pass
    return max(1, len(text) // 4)


# God Mode: Aggressive latency optimization
GOD_MODE = True
INTERACTIVE_EXTRA_TIMEOUT_S = 5.5
INTERACTIVE_EMBED_TIMEOUT_S = 4.0


def _embed_query_interactive(query: str) -> list[float]:
    """Fetch query embedding with interactive latency bounds, compatible with minimal test stubs."""
    from athena.memory.vectors import get_embedding

    try:
        return get_embedding(
            query,
            task_type="RETRIEVAL_QUERY",
            max_retries=1,
            timeout=INTERACTIVE_EMBED_TIMEOUT_S,
            floor_delay=0.0,
        )
    except TypeError as exc:
        if "unexpected keyword argument" not in str(exc):
            raise
        return get_embedding(query)

# Schema version for cache isolation — bump on any ranking/fusion change
SEARCH_SCHEMA_VERSION = "2026-12-08.1"

# Config
# NOTE: Vector subtypes (case_study, session, protocol, etc.) each get their own
# weight so RRF applies them correctly.
# GTO Weight Calibration (2026-06-03 Opus Audit):
#   - capability raised 1.8→2.8: skills are authoritative, were drowning under sessions
#   - filename raised 2.0→2.5: exact filename hits should rank high for tool queries
#   - session lowered 3.0→2.5: supplementary context, not primary for tool/skill queries
#   - framework_docs kept 3.0: authoritative system documentation
WEIGHTS = {
    # S527 ranking recalibration: system_doc / framework / framework_docs are
    # ALREADY boot-loaded into context every session (Core_Identity, Output_Standards,
    # CANONICAL, activeContext, etc.). Retrieving them is wasted ranking budget and
    # crowds out the protocols/skills that are NOT already in context. Hard-lowered so
    # retrieval surfaces the non-boot corpus. Protocol/capability lifted to win.
    "case_study": 2.8,
    "session": 2.5,
    "protocol": 3.2,
    "system_doc": 1.2,
    "framework": 1.2,
    "framework_docs": 1.2,

    "user_profile": 2.5,
    "tags": 2.2,
    "canonical": 1.2,
    "filename": 2.5,
    "vector": 1.8,
    "capability": 3.2,
    "playbook": 1.8,
    "workflow": 2.0,
    "entity": 1.8,
    "reference": 1.8,
    "fts_bm25": 1.5,
    "web_search": 2.8,
    "system_learnings": 1.8,
}

# SOTA Intent-Specific RRF Weights
PERSONALISED_DECISION_WEIGHTS = {
    "user_profile": 4.0,   # Primary: user constraints, rate floor, psychology
    "canonical": 2.8,      # Financial metrics, active constraints, tier-1 rules
    "session": 3.0,        # Recent lived experience and precedent
    "case_study": 2.8,     # Applied case studies
    "protocol": 2.0,       # Supporting heuristics
    "system_doc": 0.8,     # Demoted
    "framework": 0.8,
    "framework_docs": 0.8,
    "capability": 1.5,
    "workflow": 1.5,
    "filename": 1.8,
    "fts_bm25": 1.5,
    "web_search": 2.5,
    "playbook": 1.8,
    "entity": 1.8,
    "reference": 1.8,
    "tags": 2.2,
    "vector": 2.0,
    "system_learnings": 1.4,
}

SYSTEM_KNOWLEDGE_WEIGHTS = {
    "protocol": 3.5,       # Primary: authoritative system protocols
    "capability": 3.2,     # Primary: skill tools
    "workflow": 2.5,
    "case_study": 2.5,
    "filename": 2.5,
    "user_profile": 1.5,
    "canonical": 1.2,
    "system_doc": 1.2,
    "framework": 1.2,
    "framework_docs": 1.2,
    "session": 2.0,
    "fts_bm25": 1.5,
    "web_search": 2.0,
    "playbook": 1.8,
    "entity": 1.8,
    "reference": 1.8,
    "tags": 2.2,
    "vector": 1.8,
    "system_learnings": 2.2,
}


def classify_query_intent(query: str) -> str:
    """
    Classify query intent into PERSONALISED_DECISION, SYSTEM_KNOWLEDGE, or GENERAL.

    PERSONALISED_DECISION: Queries requiring user-specific context, rate floors,
                          capital risk limits, pricing, client evaluation, or life decisions.
    SYSTEM_KNOWLEDGE:     Queries asking about protocols, tools, architecture, code,
                          or explicit system patterns (ARC-, PAT-, DEC-, P5xx, etc.).
    GENERAL:              Balanced general hybrid search.
    """
    q_lower = query.lower().strip()

    # 1. Strong System Knowledge Indicators
    system_patterns = [
        r"\b(?:protocol|arc|pat|dec|cs|eva|td|rsn|sys|beh|cal|sgp|str|qa|eco|fin|ldr|acq|psy)(?:-[a-z0-9]+)?-\d+\b",
        r"\bp(?:5\d{2}|[0-4]\d{2})\b",  # P509, P512, P133, etc.
        r"\b(?:hook|linter|architecture|orchestrator|reranker|pgvector|fts5|subagent|workflow|manifest)\b",
        r"\b(?:what is protocol|how does protocol|explain protocol|list protocols|system architecture)\b",
        r"\b(?:test_|unittest|pytest|ci/cd|gitkraken|supabase_sync)\b",
        # Code-level queries: function names, .py files, skill names
        r"\b(?:search\.py|agentic_search\.py|personalisation\.py|config\.py|models\.py)\b",
        r"\b(?:weighted_rrf|collect_vectors|run_search|get_embedding|classify_query_intent)\b",
        r"\b(?:bionic-decision-engine|sovereign-economics-engine|social-physics-filter|structural-trading-gate)\b",
        r"\b(?:explain|describe|show|list)\s+(?:the\s+)?(?:\w+-)+(?:skill|engine|protocol|module)\b",
        r"\b(?:acra|bizfile|companies act|s145(?:\(\d+\))?|statutory basis|statutory invariant)\b",
        r"\b(?:reranker for \d+ candidates|cross-encoder|candidates pool)\b",
    ]
    if any(re.search(p, q_lower) for p in system_patterns):
        return "SYSTEM_KNOWLEDGE"

    # 2. Strong Personal Decision & Strategy Indicators
    decision_phrases = [
        r"\b(?:should i|would i|can i|how should i|how much should i|how do i)\b",
        r"\b(?:what should i charge|rate floor|pricing curve|hourly rate|consulting rate)\b",
        r"\b(?:take or pass|accept or decline|is it worth|evaluate (?:this )?deal|evaluate (?:this )?client)\b",
        r"\b(?:key-man risk|runway|burn rate|cash buffer|active float|war chest|pipeline drought)\b",
        r"\b(?:cptsd|trigger log|inner work|ifs|boundary|pryce|consiglieri|deconstruct (?:this )?trigger)\b",
        r"\b(?:feel(?:ing)? anxious|anxiety|schema deconstruction)\b",
        r"\b(?:gym session|solo session|pt dependency|tanita|barbell)\b",
        r"\b(?:winston|my rate|my business|my trades?|my runway|my client)\b",
        # Additional personal crisis / life decision patterns
        r"\b(?:what do i do|what should i do|how do i handle|how do i deal|how do i calculate)\b",
        r"\b(?:cheat(?:ed|ing)?|divorce|breakup|break up|separation|custody|affair|spouse)\b",
        r"\b(?:maximum fuse|fuse limit|layering grid|xauusd|btcusd|half-kelly|kelly criterion|drawdown limit|risk gate|quantization floor)\b",
    ]
    if any(re.search(p, q_lower) for p in decision_phrases):
        return "PERSONALISED_DECISION"

    # 3. Keyword-level heuristic for personal decision
    personal_keywords = {
        "charge", "rate", "rates", "pricing", "quote", "client", "assignment",
        "deal", "runway", "burn", "trade", "trading", "crypto", "forex", "gold",
        "gym", "diet", "habit", "boundary", "anxiety", "anxious", "cptsd", "trigger",
        "partner", "negotiate", "pipeline", "drought", "schema",
        "bto", "hdb", "cpf", "mortgage", "wife", "husband", "spouse", "affair",
        "settlement", "alimony", "flat", "mop", "leverage", "proceeds", "sscs",
        "xauusd", "btcusd", "fuse", "layering", "grid", "a92", "a30",
    }
    decision_verbs = {
        "should", "would", "decide", "decision", "advise", "recommend", "worth",
        "take", "accept", "proceed", "prioritise", "prioritize", "evaluate",
        "feel", "feeling", "deconstruct", "want", "negotiate", "handle",
        "calculate", "use", "rent", "keep", "sell", "split", "fuse",
    }
    tokens = set(re.findall(r"\b\w+\b", q_lower))
    if (tokens & personal_keywords) and (tokens & decision_verbs):
        return "PERSONALISED_DECISION"
    if "winston" in tokens and (tokens & decision_verbs or tokens & personal_keywords):
        return "PERSONALISED_DECISION"

    return "GENERAL"


def get_intent_weights(intent: str = "GENERAL") -> dict[str, float]:
    """Retrieve the optimal RRF weight profile based on query intent."""
    if intent == "PERSONALISED_DECISION":
        return PERSONALISED_DECISION_WEIGHTS
    elif intent == "SYSTEM_KNOWLEDGE":
        return SYSTEM_KNOWLEDGE_WEIGHTS
    return WEIGHTS


RRF_K = 60
CONFIDENCE_HIGH = 0.03
CONFIDENCE_MED = 0.02
CONFIDENCE_LOW = 0.01

# Filter config: Items that should be de-prioritized or hidden
SKIP_PATHS = [
    "node_modules/",
    ".git/",
    "athena-public/docs/libraries/",
    "README.md",
]

# GraphRAG paths — REMOVED (GTO fix 2026-06-06: stale since Feb 2025, dead channel)


class _ChannelHealthDict(dict):
    """Dictionary mapping channel names to health records, with singular/plural aliasing."""

    _ALIASES = {
        "vector": "vectors",
        "vectors": "vector",
        "filename": "filenames",
        "filenames": "filename",
        "tag": "tags",
        "tags": "tag",
    }

    def __getitem__(self, key):
        try:
            return super().__getitem__(key)
        except KeyError:
            alias = self._ALIASES.get(key)
            if alias and super().__contains__(alias):
                return super().__getitem__(alias)
            raise

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def __contains__(self, key):
        if super().__contains__(key):
            return True
        alias = self._ALIASES.get(key)
        return bool(alias and super().__contains__(alias))

    def pop(self, key, *args):
        if super().__contains__(key):
            return super().pop(key)
        alias = self._ALIASES.get(key)
        if alias and super().__contains__(alias):
            return super().pop(alias)
        if args:
            return args[0]
        raise KeyError(key)

    def copy(self):
        return _ChannelHealthDict(super().copy())


# Module-level channel health tracking (Fix for silent degradation TD-064)
HEALTHY_STATUSES = frozenset({"ok"})
FAILURE_STATUSES = frozenset({"failed", "degraded", "depleted", "timeout", "empty", "circuit_broken"})
_health_lock = threading.RLock()
_request_health_tls = threading.local()
_channel_health: dict[str, dict] = _ChannelHealthDict()


def _utc_now_iso() -> str:
    """Return UTC ISO-8601 timestamp using module-level datetime."""
    return datetime.now(timezone.utc).isoformat()


def _snapshot_request_health(req_health: dict[str, dict] | None = None) -> dict[str, dict]:
    """Return a shallow copy of active request channel health (or global fallback)."""
    with _health_lock:
        target = req_health if req_health is not None else getattr(_request_health_tls, "active", None)
        if target is not None:
            return dict(target)
        return dict(_channel_health)


def reset_channel_health() -> None:
    """Clear channel health records for a new query execution."""
    with _health_lock:
        _channel_health.clear()
        req = getattr(_request_health_tls, "active", None)
        if req is not None:
            req.clear()


def _record_channel_health(
    channel: str,
    status: str,
    error: str | None = None,
) -> None:
    """Record channel health state for degradation tracking."""
    now = _utc_now_iso()
    record = {
        "channel": channel,
        "name": channel,
        "status": status,
        "error": error,
        "error_message": error,
        "timestamp": now,
        "ts": now,
    }
    with _health_lock:
        _channel_health[channel] = record
        req = getattr(_request_health_tls, "active", None)
        if req is not None:
            req[channel] = record


def get_channel_health() -> dict[str, dict]:
    """Return the current health status of all channels."""
    return _snapshot_request_health()


# --- Collection Functions ---


def collect_canonical(query: str) -> list[SearchResult]:
    """Collect matches from CANONICAL.md — requires 2+ keyword hits per line."""
    results = []
    if not CANONICAL_PATH.exists():
        return []

    stopwords = {
        "the",
        "and",
        "for",
        "is",
        "in",
        "to",
        "of",
        "a",
        "an",
        "on",
        "at",
        "by",
        "or",
        "not",
    }
    keywords = [w for w in query.split() if len(w) >= 2 and w.lower() not in stopwords]
    if not keywords:
        return []

    try:
        text = CANONICAL_PATH.read_text(encoding="utf-8")
        for line_num, line in enumerate(text.splitlines(), 1):
            line_lower = line.lower()
            # Require 2+ keyword matches to reduce noise
            hits = sum(1 for k in keywords if k.lower() in line_lower)
            if hits < min(2, len(keywords)):
                continue

            # Score based on keyword density
            density = hits / len(keywords)

            if "|" in line and "http" not in line:
                results.append(
                    SearchResult(
                        id=f"Canonical:L{line_num}",
                        content=line.strip(),
                        source="canonical",
                        score=density,  # Was 1.0 flat — now reflects match quality
                    )
                )
            elif "##" in line:
                results.append(
                    SearchResult(
                        id=f"Canonical:Header:L{line_num}",
                        content=line.strip(),
                        source="canonical",
                        score=density * 0.9,
                    )
                )
    except Exception:
        pass
    # Sort by score and limit to 3 (was 5 — reducing Canonical dominance)
    results.sort(key=lambda r: r.score, reverse=True)
    return results[:3]


def collect_user_learnings(
    query: str, include_personal: bool = True, limit: int = 3
) -> list[SearchResult]:
    """Collect local [U] learnings from USER_PROFILE.yaml when personal mode is enabled."""
    if not include_personal or limit <= 0:
        return []
    try:
        from athena.memory.learnings import search_learnings

        return search_learnings(
            query,
            include_personal=True,
            limit_user=limit,
            limit_system=0,
        )["user_profile"]
    except Exception:
        return []


def collect_system_learnings(query: str, limit: int = 3) -> list[SearchResult]:
    """Collect local [S] learnings from SYSTEM_LEARNINGS.md."""
    if limit <= 0:
        return []
    try:
        from athena.memory.learnings import search_learnings

        return search_learnings(
            query,
            include_personal=False,
            limit_user=0,
            limit_system=limit,
        )["system_learnings"]
    except Exception:
        return []


def collect_tags(query: str) -> list[SearchResult]:
    """Collect exact tag matches from sharded indexes."""
    results = []
    index_paths = [TAG_INDEX_AM_PATH, TAG_INDEX_NZ_PATH]

    # Fallback to legacy if shards don't exist
    if not any(p.exists() for p in index_paths) and TAG_INDEX_PATH.exists():
        index_paths = [TAG_INDEX_PATH]

    errors = []
    for path in index_paths:
        if not path.exists():
            continue

        try:
            # Use grep for speed — argument list prevents shell injection.
            # `--` stops flag parsing so a query beginning with `-` (e.g. "-v")
            # is treated as a pattern, not a grep option.
            process = subprocess.run(
                ["grep", "-i", "-m", "10", "--", query, str(path)],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if process.stdout:
                lines = process.stdout.strip().split("\n")
                for i, line in enumerate(lines):
                    results.append(
                        SearchResult(
                            id=f"Tag:{line.split('|')[0].strip() if '|' in line else query}",
                            content=line.strip(),
                            source="tags",
                            score=1.0 - (i * 0.05),
                        )
                    )
        except Exception as e:
            errors.append(str(e))

    if errors:
        status = "degraded" if results else "failed"
        _record_channel_health("tags", status, "; ".join(errors))
    else:
        _record_channel_health("tags", "ok")

    return results


def collect_vectors(
    query: str,
    limit: int = 20,
    embedding: "list[float] | None" = None,
    exclude_domains: "list[str] | None" = None,
) -> "list[SearchResult]":
    """Collect semantic matches via Supabase using a unified database search."""
    if exclude_domains is None:
        exclude_domains = []  # Default: un-gated (includes personal domain for private workspace)

    results = []
    try:
        from athena.memory.vectors import get_client

        query_embedding = embedding if embedding else _embed_query_interactive(query)

        # Call the unified database search function
        client = get_client()

        # Determine match threshold and limits
        threshold = 0.3
        match_count = limit * 2  # Fetch slightly more to account for filtering

        rpc_result = None
        max_attempts = 2
        for attempt in range(max_attempts):
            try:
                rpc_result = client.rpc(
                    "search_all_vectors",
                    {
                        "query_embedding": query_embedding,
                        "match_threshold": threshold,
                        "match_count": match_count,
                    }
                ).execute()
                break
            except Exception as rpc_err:
                if attempt < max_attempts - 1:
                    time.sleep(0.25)
                else:
                    raise rpc_err

        # The RPC returns source_table = document_chunks.table_name, which uses the
        # PLURAL Supabase table names ("sessions", "case_studies", ...). WEIGHTS keys
        # are singular type labels. Without this normalization every vector result
        # fell through to the default weight 1.0 and the per-type RRF calibration
        # (protocol 3.2, boot-doc demotion 1.2, ...) was silently inert.
        TABLE_TO_TYPE = {
            "sessions": "session",
            "protocols": "protocol",
            "case_studies": "case_study",
            "capabilities": "capability",
            "workflows": "workflow",
            "system_docs": "system_doc",
            "frameworks": "framework",
            "playbooks": "playbook",
            "references": "reference",
            "user_profile": "user_profile",
            "memory_bank": "system_doc",
            "insights": "case_study",
            "entities": "entity",
        }

        for item in (rpc_result.data if rpc_result else None) or []:
            raw_label = item.get("source_table", "unknown")
            type_label = TABLE_TO_TYPE.get(raw_label, raw_label)
            path = item.get("file_path", "")
            if "?" in path:
                path = path.split("?")[0]

            # Domain filtering: skip items from excluded domains
            item_domain = item.get("metadata", {}).get("domain", "technical") if item.get("metadata") else "technical"
            if item_domain in exclude_domains:
                continue

            chunk_idx = item.get("metadata", {}).get("chunk_index") if item.get("metadata") else None
            chunk_suffix = f" (Chunk {chunk_idx})" if chunk_idx is not None else ""

            # Dynamic Title/ID construction
            item_id = (
                item.get("title")
                or (item.get("metadata", {}).get("name") if item.get("metadata") else None)
                or (item.get("metadata", {}).get("code") if item.get("metadata") else None)
                or (item.get("metadata", {}).get("entity_name") if item.get("metadata") else None)
                or (item.get("metadata", {}).get("filename") if item.get("metadata") else None)
                or f"{type_label}"
            )
            # Chunk metadata often lacks code/name/date (enrichment lives on the
            # parent tables) — fall back to the file path so results never render
            # as "Protocol None: None" / "Session None:".
            path_stem = Path(path).stem if path else ""
            if type_label == "protocol":
                meta_d = item.get("metadata") or {}
                code = meta_d.get("code") or ""
                name = meta_d.get("name") or item.get("title") or path_stem
                item_id = f"Protocol {code}: {name}" if code else f"Protocol: {name}"
            elif type_label == "session":
                meta_d = item.get("metadata") or {}
                date_match = re.search(r"\d{4}-\d{2}-\d{2}", path_stem)
                date = meta_d.get("date") or (date_match.group(0) if date_match else "")
                item_id = f"Session {date}: {item.get('title') or path_stem}"
            elif type_label == "case_study":
                item_id = f"Case Study: {item.get('title') or path_stem}"

            item_id = f"{item_id}{chunk_suffix}"

            # Content extraction
            content = (
                item.get("content")
                or (item.get("metadata", {}).get("summary") if item.get("metadata") else None)
                or (item.get("metadata", {}).get("description") if item.get("metadata") else None)
                or ""
            )

            results.append(
                SearchResult(
                    id=item_id,
                    content=content,
                    source=type_label,
                    score=item.get("similarity", 0.0),
                    metadata={
                        "path": path,
                        "type": type_label,
                        "id": item.get("id"),
                        "code": item.get("metadata", {}).get("code") if item.get("metadata") else None,
                        "tags": (item.get("metadata", {}).get("tags") if item.get("metadata") else None) or [],
                        "chunk_index": chunk_idx,
                        "vector_similarity": float(item.get("similarity", 0.0)),
                    },
                )
            )

        _record_channel_health("vector", "ok")
    except Exception as e:
        err_str = str(e)
        if "QuotaExhausted" in type(e).__name__ or "429" in err_str:
            print("   🚨 Unified vector search halted: Gemini API quota exhausted (HTTP 429)", file=sys.stderr)
            _record_channel_health("vector", "depleted", "Gemini API quota exhausted (HTTP 429)")
        elif "402" in err_str or "Payment" in err_str:
            print("   🚨 Unified vector search halted: Google API credits depleted (HTTP 402)", file=sys.stderr)
            _record_channel_health("vector", "depleted", "Google API credits depleted (HTTP 402)")
        else:
            print(f"   ⚠️ Unified vector search failed: {e}", file=sys.stderr)
            _record_channel_health("vector", "failed", err_str)

    return results


# collect_graphrag REMOVED (GTO fix 2026-06-06)
# Rationale: GraphRAG stale since Feb 2025 (16 months). Dead channel carrying
# weight in the search pipeline. User explicitly requested removal.


def collect_filenames(query: str) -> list[SearchResult]:
    """Collect filename matches in Project Root — splits query into keyword tokens."""
    results: list[SearchResult] = []
    stopwords = {"the", "and", "for", "is", "in", "to", "of", "a", "an"}
    keywords = [w for w in query.split() if len(w) >= 2 and w.lower() not in stopwords]
    if not keywords:
        _record_channel_health("filename", "ok")
        return []

    seen_paths = set()
    try:
        # Optimization: Single find command with OR logic for all keywords
        # find . -path X -prune -o -type f \( -iname *k1* -o -iname *k2* \) -print
        cmd = [
            "find",
            ".",
            "-path",
            "./node_modules",
            "-prune",
            "-o",
            "-path",
            "./.git",
            "-prune",
            "-o",
            "-path",
            "./.venv*",
            "-prune",
            "-o",
            "-path",
            "./.pytest_cache*",
            "-prune",
            "-o",
            "-path",
            "*/__pycache__*",
            "-prune",
            "-o",
            "-path",
            "*/.ruff_cache*",
            "-prune",
            "-o",
            "-path",
            "./Athena-Public*",
            "-prune",
            "-o",
            "-path",
            "./.claude*",
            "-prune",
            "-o",
            "-path",
            "./.worktrees*",
            "-prune",
            "-o",
            "-path",
            "*/archive*",
            "-prune",
            "-o",
            "-path",
            "./.archive*",
            "-prune",
            "-o",
            "-path",
            "./.context/memories/session_logs*",
            "-prune",
            "-o",
            "-path",
            "./.context/cache*",
            "-prune",
            "-o",
            "-path",
            "./.context/knowledge*",  # Skip large binary/db dumps if present
            "-prune",
            "-o",
            "-type",
            "f",
            "(",
        ]

        # Add keywords with OR logic
        for i, keyword in enumerate(keywords):
            if i > 0:
                cmd.append("-o")
            cmd.extend(["-iname", f"*{keyword}*"])

        cmd.extend([")", "-print"])

        process = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=5,
        )

        if process.stdout:
            lines = [
                line_text
                for line_text in process.stdout.strip().split("\n")
                if line_text.strip()
            ][:300]
            candidates = []
            for line in lines:
                # Never surface archived/frozen content (S527 pollution guard).
                if "/archive" in line.replace("\\", "/"):
                    continue
                # Exclude byte-compiled, binary and lock files from lexical filename results
                if any(line.endswith(ext) for ext in (".pyc", ".pyo", ".pyd", ".DS_Store", ".lock")):
                    continue
                if any(ign in line for ign in ("__pycache__", ".ruff_cache", ".mypy_cache")):
                    continue
                if line.strip() and line not in seen_paths:
                    seen_paths.add(line)
                    full_path = PROJECT_ROOT / line
                    fname_lower = full_path.name.lower()
                    stem_lower = full_path.stem.lower()
                    keyword_hits = sum(1 for k in keywords if k.lower() in fname_lower)
                    if keyword_hits == 0:
                        continue
                    # Boost canonical source code files over ambient docs
                    norm_path = line.replace("\\", "/")
                    if norm_path.startswith("./"):
                        norm_path = norm_path[2:]
                    root_boost = (
                        0.25
                        if (
                            norm_path.startswith("src/athena/")
                            or norm_path.startswith(".agent/scripts/")
                            or norm_path.startswith("examples/scripts/")
                            or norm_path.startswith("scripts/")
                        )
                        else 0.0
                    )
                    stem_match = any(
                        k.lower() == stem_lower
                        or k.lower() == fname_lower
                        or (k.lower() + "s") == stem_lower
                        or k.lower() == (stem_lower + "s")
                        for k in keywords
                    )
                    exact_boost = 0.35 if stem_match else 0.0
                    score = min(1.0, (keyword_hits / len(keywords)) + root_boost + exact_boost)
                    header = ""
                    try:
                        with open(full_path, encoding="utf-8", errors="ignore") as f:
                            header = f.read(300).strip()
                    except Exception:
                        pass
                    file_content = f"File: {full_path.name}\nPath: {line}\n{header}" if header else f"File: {full_path.name}\nPath: {line}"
                    candidates.append(
                        (
                            score,
                            SearchResult(
                                id=f"File: {full_path.name}",
                                content=file_content,
                                source="filename",
                                score=score,
                                metadata={"path": str(full_path)},
                            ),
                        )
                    )
            candidates.sort(key=lambda x: x[0], reverse=True)
            results.extend(item[1] for item in candidates[:20])
        _record_channel_health("filename", "ok")
    except Exception as e:
        _record_channel_health("filename", "failed", str(e))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:10]


def collect_framework_docs(query: str) -> list[SearchResult]:
    """Search .framework/ directory content for matches — surfaces identity/system docs."""
    results = []
    framework_dir = PROJECT_ROOT / ".framework"
    if not framework_dir.exists():
        return []

    stopwords = {"the", "and", "for", "is", "in", "to", "of", "a", "an", "or", "not"}
    keywords = [w for w in query.split() if len(w) >= 2 and w.lower() not in stopwords]
    if not keywords:
        return []

    try:
        # Use grep -rl to find files containing any keyword, then score by density
        for md_file in framework_dir.rglob("*.md"):
            # Never surface archived/frozen content (S527 pollution guard).
            if "/archive" in str(md_file).replace("\\", "/"):
                continue
            try:
                text = md_file.read_text(encoding="utf-8")[:5000]  # First 5k chars
                text_lower = text.lower()
                hits = sum(1 for k in keywords if k.lower() in text_lower)
                if hits >= min(2, len(keywords)):
                    # Find the best matching line for the snippet
                    best_line = ""
                    best_score = 0
                    for line in text.splitlines():
                        line_lower = line.lower()
                        line_hits = sum(1 for k in keywords if k.lower() in line_lower)
                        if line_hits > best_score:
                            best_score = line_hits
                            best_line = line.strip()

                    density = hits / len(keywords)
                    rel_path = md_file.relative_to(PROJECT_ROOT)
                    results.append(
                        SearchResult(
                            id=f"Framework: {md_file.name}",
                            content=best_line[:200] if best_line else text[:200],
                            source="framework_docs",
                            score=min(density, 1.0),
                            metadata={"path": str(rel_path)},
                        )
                    )
            except Exception:
                pass

        # Also search memory_bank files
        memory_bank_dir = PROJECT_ROOT / ".context" / "memory_bank"
        if memory_bank_dir.exists():
            for md_file in memory_bank_dir.rglob("*.md"):
                try:
                    text = md_file.read_text(encoding="utf-8")[:3000]
                    text_lower = text.lower()
                    hits = sum(1 for k in keywords if k.lower() in text_lower)
                    if hits >= min(2, len(keywords)):
                        best_line = ""
                        best_score = 0
                        for line in text.splitlines():
                            line_lower = line.lower()
                            line_hits = sum(
                                1 for k in keywords if k.lower() in line_lower
                            )
                            if line_hits > best_score:
                                best_score = line_hits
                                best_line = line.strip()

                        density = hits / len(keywords)
                        results.append(
                            SearchResult(
                                id=f"MemoryBank: {md_file.name}",
                                content=best_line[:200] if best_line else text[:200],
                                source="framework_docs",
                                score=min(density, 1.0),
                                metadata={
                                    "path": str(md_file.relative_to(PROJECT_ROOT))
                                },
                            )
                        )
                except Exception:
                    pass

        # Also search root files directly in .context (non-recursively)
        context_dir = PROJECT_ROOT / ".context"
        if context_dir.exists():
            for md_file in context_dir.glob("*.md"):
                try:
                    text = md_file.read_text(encoding="utf-8")[:3000]
                    text_lower = text.lower()
                    hits = sum(1 for k in keywords if k.lower() in text_lower)
                    if hits >= min(2, len(keywords)):
                        best_line = ""
                        best_score = 0
                        for line in text.splitlines():
                            line_lower = line.lower()
                            line_hits = sum(
                                1 for k in keywords if k.lower() in line_lower
                            )
                            if line_hits > best_score:
                                best_score = line_hits
                                best_line = line.strip()

                        density = hits / len(keywords)
                        results.append(
                            SearchResult(
                                id=f"ContextDoc: {md_file.name}",
                                content=best_line[:200] if best_line else text[:200],
                                source="framework_docs",
                                score=min(density, 1.0),
                                metadata={
                                    "path": str(md_file.relative_to(PROJECT_ROOT))
                                },
                            )
                        )
                except Exception:
                    pass

    except Exception:
        pass

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:5]


def collect_fts_bm25(query: str, limit: int = 20) -> list[SearchResult]:
    """FTS5/BM25 keyword search over local Exocortex memory."""
    try:
        from athena.tools.fts_search import ExocortexFTS

        fts = ExocortexFTS()

        # Build index on first use if the DB doesn't exist yet
        if not fts.db_path.exists():
            fts.build()

        hits = fts.search(query, limit=limit)

        results: list[SearchResult] = []
        if hits:
            # BM25 in SQLite FTS5 is negative (lower = better match, e.g. -25.0 is better than -3.0).
            # Normalize BM25 scores across returned hits into [0.2, 1.0] to respect the
            # contract in weighted_rrf (score_mod in [0.5, 1.5]).
            bm25_vals = [h.get("bm25_score", 0.0) for h in hits]
            min_bm = min(bm25_vals)
            max_bm = max(bm25_vals)
            spread = max_bm - min_bm

            for hit in hits:
                raw_bm = hit.get("bm25_score", 0.0)
                if spread > 1e-6:
                    norm_score = 0.2 + 0.8 * ((max_bm - raw_bm) / spread)
                else:
                    norm_score = 1.0
                file_p = hit.get("file_path", "")
                results.append(
                    SearchResult(
                        id=f"FTS:{file_p}",
                        content=hit.get("snippet", ""),
                        source="fts_bm25",
                        score=round(norm_score, 4),
                        rrf_score=0.0,
                        metadata={
                            "path": file_p,
                            "title": hit.get("title", ""),
                            "raw_bm25": raw_bm,
                        },
                    )
                )
        return results
    except Exception as e:
        print(f"   ⚠️ FTS/BM25 search failed: {e}", file=sys.stderr)
        return []


def collect_web_search(query: str, limit: int = 5) -> list[SearchResult]:
    """Ground query using live Google/DuckDuckGo Web Search (RRF-fused channel)."""
    import html
    import re
    import urllib.parse
    results: list[SearchResult] = []
    try:
        import requests
        url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=6)
        if r.status_code != 200:
            _record_channel_health("web_search", "failed", f"DuckDuckGo HTTP {r.status_code}")
            return []

        # Split by the result div tag to handle nested tags robustly
        blocks = r.text.split('<div class="result results_links results_links_deep web-result')
        for block in blocks[1:limit+1]:
            # Extract title
            title_match = re.search(r'<a[^>]*class="result__a"[^>]*>(.*?)</a>', block, re.DOTALL)
            # Extract snippet
            snippet_match = re.search(r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
            # Extract URL
            url_match = re.search(r'class="result__url" href="(.*?)"', block, re.DOTALL)

            if title_match and snippet_match and url_match:
                title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
                snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip()
                # Clean up HTML entities
                title = html.unescape(title)
                snippet = html.unescape(snippet)

                # Extract target URL from DuckDuckGo redirect
                raw_url = url_match.group(1)
                parsed_url = urllib.parse.urlparse(raw_url)
                queries = urllib.parse.parse_qs(parsed_url.query)
                target_url = queries.get("uddg", [raw_url])[0]

                from datetime import datetime, timezone
                results.append(
                    SearchResult(
                        id=f"Web: {title}",
                        content=snippet,
                        source="web_search",
                        score=1.0 - (len(results) * 0.1),
                        metadata={"path": target_url, "fetched_at": datetime.now(timezone.utc).isoformat()},
                    )
                )
        _record_channel_health("web_search", "ok")
    except Exception as exc:
        _record_channel_health("web_search", "failed", f"{type(exc).__name__}: {exc}")
    return results


def collect_web_search_v2(query: str, limit: int = 5) -> list[SearchResult]:
    """Web search via provider layer (P1.2). Falls back to legacy DDG scraper."""
    try:
        from athena.tools.web_providers import web_search as provider_web_search
        results_raw, meta = provider_web_search(query, limit=limit)
        results: list[SearchResult] = []
        for wr in results_raw:
            results.append(
                SearchResult(
                    id=f"Web: {wr.title}",
                    content=wr.snippet,
                    source="web_search",
                    score=1.0 - (len(results) * 0.1),
                    metadata={
                        "path": wr.url,
                        "fetched_at": wr.fetched_at,
                        "provider": wr.provider,
                    },
                )
            )
        grounding = meta.get("grounding_status") if isinstance(meta, dict) else getattr(meta, "grounding_status", "ok")
        if grounding in ("tool_error", "degraded") or (not results and isinstance(meta, dict) and meta.get("errors")):
            err_msg = str(meta.get("errors") if isinstance(meta, dict) else grounding)
            _record_channel_health("web_search", "failed", err_msg[:200])
        else:
            _record_channel_health("web_search", "ok")
        return results
    except Exception:
        # Fallback to legacy scraper (records web_search failure if it also fails)
        return collect_web_search(query, limit)


def apply_evidence_contract(
    results: list[SearchResult],
    *,
    profiling: bool = False,
) -> tuple[list[SearchResult], int]:
    """Enforce TD-084 EvidenceContract provenance filtering on live retrieval results.

    Always suppresses SUPERSEDED/DISPUTED records when explicitly tagged via
    ``claim_status`` / ``status``. In interpersonal/profiling queries, also
    delegates to ``filter_claims_for_profiling`` to suppress ``design_proposal``
    artifacts so agent-authored branding concepts cannot inflate corroboration.
    """
    if not results:
        return results, 0

    from athena.intelligence.evidence_contract import (
        ClaimKind,
        ClaimStatus,
        EvidenceClaim,
        filter_claims_for_profiling,
    )

    kept: list[SearchResult] = []
    suppressed = 0
    for doc in results:
        meta = doc.metadata or {}
        kind_raw = str(meta.get("claim_kind") or "").strip().lower()
        status_raw = str(meta.get("claim_status") or meta.get("status") or "").strip().lower()

        if not kind_raw and status_raw not in ("superseded", "disputed"):
            kept.append(doc)
            continue

        try:
            kind = ClaimKind(kind_raw) if kind_raw else ClaimKind.OBSERVATION
        except ValueError:
            kind = ClaimKind.INFERENCE

        try:
            status = ClaimStatus(status_raw) if status_raw else ClaimStatus.ACTIVE
        except ValueError:
            status = ClaimStatus.ACTIVE

        claim = EvidenceClaim(
            claim_id=doc.id,
            claim_kind=kind,
            statement=doc.content[:120],
            source_refs=[str(meta.get("path", ""))] if meta.get("path") else [],
            status=status,
        )

        if profiling:
            if not filter_claims_for_profiling([claim]):
                suppressed += 1
                continue
        elif status in {ClaimStatus.SUPERSEDED, ClaimStatus.DISPUTED}:
            suppressed += 1
            continue

        kept.append(doc)

    return kept, suppressed


# --- Fusion Logic ---


def _normalize_rrf_key(doc: SearchResult) -> str:
    """Extract a canonical identity key for a SearchResult so cross-channel
    results (e.g. FTS + Vector hitting the same file) fuse properly in RRF."""
    if doc.source in {"canonical", "tags", "system_learnings"} or doc.id.startswith(
        ("UserLearning:", "SystemLearning:")
    ):
        return doc.id

    path_val = (doc.metadata.get("path") if doc.metadata else None) or doc.path
    if path_val:
        p_str = str(path_val).strip()
        if p_str.startswith("http://") or p_str.startswith("https://"):
            return f"url:{p_str.rstrip('/')}"
        try:
            from pathlib import Path
            p = Path(p_str)
            if p.is_absolute():
                try:
                    rel = p.relative_to(PROJECT_ROOT)
                    return f"file:{str(rel)}"
                except ValueError:
                    return f"file:{str(p)}"
            clean_rel = p_str.lstrip("./")
            return f"file:{clean_rel}"
        except Exception:
            return f"file:{p_str}"

    return doc.id


_ISO_DATE_RE = re.compile(
    r"(?:^|[/_\-\s:])(20\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(?:[/_\-.\s:]|$)"
)
_YEAR_ONLY_RE = re.compile(r"(?:^|[/_\-\s:])(20\d\d)(?:[/_\-.\s:]|$)")


def compute_temporal_decay(
    target_str: str,
    *,
    now: datetime | None = None,
    half_life_days: float = 365.25,
    ceiling: float = 1.15,
    floor: float = 0.60,
) -> float:
    """Compute continuous exponential recency modifier in [floor, ceiling].

    Eliminates the Jan-1 calendar-year cliff of discrete year buckets while
    preserving the [0.60, 1.15] RRF multiplier range:
      temporal_mod = floor + (ceiling - floor) * 0.5 ** (age_days / half_life_days)
    Falls back to year-level age (diff_years * 365.25) when only a 4-digit
    year is present in target_str, and 1.0 when no date/year token exists.
    """
    ref_dt = now or datetime.now(timezone.utc)
    ref_date = ref_dt.date()
    age_days: float | None = None

    m_iso = _ISO_DATE_RE.search(target_str)
    if m_iso:
        try:
            doc_date = datetime(
                int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
            ).date()
            age_days = max(0.0, float((ref_date - doc_date).days))
        except ValueError:
            age_days = None

    if age_days is None:
        m_yr = _YEAR_ONLY_RE.search(target_str)
        if m_yr:
            diff_years = max(0, ref_date.year - int(m_yr.group(1)))
            age_days = diff_years * 365.25

    if age_days is None:
        return 1.0

    return floor + (ceiling - floor) * (0.5 ** (age_days / half_life_days))


def weighted_rrf(
    ranked_lists: dict[str, list[SearchResult]], k: int = 60, intent: str = "GENERAL"
) -> list[SearchResult]:
    fused_scores: defaultdict[str, float] = defaultdict(float)
    doc_map = {}
    doc_signals: defaultdict[str, dict[str, Any]] = defaultdict(dict)
    doc_vector_sim: dict[str, float] = {}
    seen_sources_per_key: defaultdict[str, set[str]] = defaultdict(set)
    weights = get_intent_weights(intent)

    for source, docs in ranked_lists.items():
        weight = weights.get(source, 1.0)
        for rank, doc in enumerate(docs, start=1):
            key = _normalize_rrf_key(doc)

            # Avoid double-counting within the same source channel
            if source in seen_sources_per_key[key]:
                continue
            seen_sources_per_key[key].add(source)

            # Dynamic score modifier: strictly bounded to [0.5, 1.5]
            score_mod = 0.5 + min(max(doc.score, 0.0), 1.0)

            # GTO Temporal Decay Modifier (Continuous Exponential Recency Weighting):
            # Apply to time-series sources (session, case_study) AND time-series FTS hits
            # (session_logs/, case_studies/, session-). Reference sources remain timeless (1.0x).
            temporal_mod = 1.0
            doc_path = doc.metadata.get("path", "") if doc.metadata else ""
            is_time_series_fts = source == "fts_bm25" and (
                "session_logs/" in doc_path
                or "case_studies/" in doc_path
                or "session-" in doc_path
            )
            if source in {"session", "case_study"} or is_time_series_fts:
                target_str = f"{doc_path} {doc.id}"
                temporal_mod = compute_temporal_decay(target_str)

            # Web result freshness decay (based on fetched_at)
            if source == "web_search" and hasattr(doc, 'metadata') and doc.metadata:
                fetched_at_str = doc.metadata.get("fetched_at", "")
                if fetched_at_str:
                    try:
                        fetched_at = datetime.fromisoformat(fetched_at_str)
                        age_hours = (datetime.now(timezone.utc) - fetched_at).total_seconds() / 3600
                        if age_hours < 1:
                            temporal_mod = 1.0
                        elif age_hours < 24:
                            temporal_mod = 0.9
                        else:
                            temporal_mod = 0.75
                    except Exception:
                        temporal_mod = 0.85  # Unknown age, slight penalty

            contrib = weight * score_mod * temporal_mod * (1.0 / (k + rank))
            fused_scores[key] += contrib

            raw_vec_sim = (
                doc.metadata.get("vector_similarity")
                if isinstance(getattr(doc, "metadata", None), dict)
                else None
            )
            if isinstance(raw_vec_sim, (int, float)) and not isinstance(raw_vec_sim, bool):
                sim_val = float(raw_vec_sim)
                if key not in doc_vector_sim or sim_val > doc_vector_sim[key]:
                    doc_vector_sim[key] = sim_val

            if key not in doc_map:
                doc_map[key] = doc
            else:
                # Merge: prefer the richer content (vector chunks often have richer markdown context than 64-token FTS snippets)
                existing = doc_map[key]
                if len(doc.content or "") > len(existing.content or ""):
                    doc_map[key] = doc

            doc_signals[key][source] = {"rank": rank, "contrib": round(contrib, 5)}

    final_list = []
    for key, score in fused_scores.items():
        doc = doc_map[key]
        doc.rrf_score = score
        doc.signals = doc_signals[key]
        if key in doc_vector_sim:
            doc.metadata["vector_similarity"] = doc_vector_sim[key]
            doc.signals["vector_similarity"] = round(doc_vector_sim[key], 5)
        if len(doc_signals[key]) > 1:
            doc.metadata["multi_channel"] = True
            doc.signals["channels"] = list(doc_signals[key].keys())
        final_list.append(doc)

    scored = sorted(final_list, key=lambda x: x.rrf_score, reverse=True)

    # --- Stratified Diversity Pass (T-20260920-01) ---
    # Problem: monolithic reference documents (CANONICAL.md, framework modules)
    # contribute many chunks that dominate the top-N slots, crowding out skill
    # files, scripts, and session logs before the reranker ever sees them.
    # Fix: cap how many results share the same *document prefix* so the candidate
    # pool sent to the reranker is source-diverse.
    #
    # A "document prefix" is the part of doc.id before the first colon or paren:
    #   "Canonical:L75"        → "Canonical"
    #   "Framework: Core_Identity.md" → "Framework"
    #   "ContextDoc: glossary.md"     → "ContextDoc"
    #   "SKILL.md (Chunk 0)"          → "SKILL.md"
    #   "Session 2026-09-20: ..."     → "Session 2026-09-20"
    # This groups chunks from the same logical document together.
    MAX_PER_DOC_PREFIX = 3  # allow up to 3 chunks from any single prefix

    def _doc_prefix(doc_id: str, metadata: dict | None = None) -> str:
        """Extract the logical document identity from a result ID or metadata."""
        if metadata and metadata.get("path"):
            raw_path = str(metadata["path"]).strip()
            if raw_path and not raw_path.startswith("http"):
                return Path(raw_path).name.lower()

        clean_id = doc_id.strip()
        clean_id = re.sub(r"\s*\([Cc]hunk\s*[^)]*\)$", "", clean_id).strip()

        # Handle Protocol prefix variants
        proto_match = re.match(r"^Protocol(?:\s+[\w\-]+)?:?\s*(.*)$", clean_id, re.IGNORECASE)
        if proto_match and proto_match.group(1):
            return proto_match.group(1).strip().lower()

        # Handle known channel labels
        for p in ("Case Study:", "Framework:", "MemoryBank:", "ContextDoc:", "File:", "Web:", "FTS:", "session:"):
            if clean_id.lower().startswith(p.lower()):
                rest = clean_id[len(p):].strip()
                if rest:
                    return Path(rest).name.lower() if ("/" in rest or "\\" in rest) else rest.lower()

        if clean_id.lower().startswith("canonical:"):
            return "canonical"

        session_match = re.match(r"^Session\s+\d{4}-\d{2}-\d{2}:?\s*(.*)$", clean_id, re.IGNORECASE)
        if session_match and session_match.group(1):
            rest = session_match.group(1).strip()
            return Path(rest).name.lower() if ("/" in rest or "\\" in rest) else rest.lower()

        if ":" in clean_id:
            parts = clean_id.split(":", 1)
            after = parts[1].strip()
            if after:
                return Path(after).name.lower() if ("/" in after or "\\" in after) else after.lower()
            return parts[0].strip().lower()

        return clean_id.lower()

    prefix_counts: dict[str, int] = {}
    diversified: list[SearchResult] = []
    overflow: list[SearchResult] = []

    for doc in scored:
        prefix = _doc_prefix(doc.id, getattr(doc, "metadata", None))
        count = prefix_counts.get(prefix, 0)
        if count < MAX_PER_DOC_PREFIX:
            diversified.append(doc)
            prefix_counts[prefix] = count + 1
        else:
            overflow.append(doc)

    # Append overflow at the end so nothing is lost — just deprioritized.
    return diversified + overflow


SUMMARY_DOC_BASENAMES = frozenset(
    {
        "protocol_summaries.md",
        "knowledge_graph.md",
        "case_study_index.md",
        "meta_patterns.md",
        "memory.md",
        "activecontext.md",
        "skill_index.md",
    }
)


def _is_summary_doc(doc: SearchResult) -> bool:
    meta = getattr(doc, "metadata", None) or {}
    if meta.get("is_summary"):
        return True
    raw_path = str(meta.get("path") or "").strip()
    if raw_path and Path(raw_path).name.lower() in SUMMARY_DOC_BASENAMES:
        return True
    doc_id_lower = str(getattr(doc, "id", "") or "").lower()
    return any(name in doc_id_lower for name in SUMMARY_DOC_BASENAMES)


def apply_memory_context_guards(
    rows: list[SearchResult],
    *,
    limit: int,
    evidence_floor: float = 0.0,
    summary_quota: float | None = None,
) -> tuple[list[SearchResult], bool]:
    """Post-fusion guards adapted from RAGFlow v1.1.0 memory_context_guards.go.

    - ``evidence_floor``: checks best raw dense similarity; if below floor,
      returns ``([], True)`` (clean abstention). Auto-disables when no row
      carries dense similarity so local-only/degraded mode never falsely abstains.
    - ``summary_quota``: page-scoped share [0, 1) of ``limit`` (NOT the full
      fused pool) that summary/index docs may occupy. Excess summaries are
      deferred after primary docs and backfilled only when primary docs cannot
      fill the page.
    """
    if not rows:
        return rows, False

    if evidence_floor > 0.0:
        sims: list[float] = []
        for row in rows:
            sig_sim = (getattr(row, "signals", None) or {}).get("vector_similarity")
            meta_sim = (getattr(row, "metadata", None) or {}).get("vector_similarity")
            val = sig_sim if isinstance(sig_sim, (int, float)) and not isinstance(sig_sim, bool) else meta_sim
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                sims.append(float(val))
        if sims and max(sims) < evidence_floor:
            return [], True

    if summary_quota is not None and 0.0 <= summary_quota < 1.0:
        page_len = min(max(limit, 1), len(rows))
        allowed = int(page_len * summary_quota)
        kept_summaries = 0
        page: list[SearchResult] = []
        deferred: list[SearchResult] = []
        tail: list[SearchResult] = []

        for idx, row in enumerate(rows):
            if len(page) >= page_len:
                tail = rows[idx:]
                break
            if _is_summary_doc(row):
                if kept_summaries < allowed:
                    page.append(row)
                    kept_summaries += 1
                else:
                    deferred.append(row)
            else:
                page.append(row)

        if len(page) < page_len and deferred:
            needed = page_len - len(page)
            page.extend(deferred[:needed])
            deferred = deferred[needed:]

        return page + deferred + tail, False

    return rows, False


def redact_query_for_web(query: str, intent: str) -> tuple[str, bool]:
    """Redact personal information from a query before sending to web search.

    When intent is PERSONALISED_DECISION and web fires, strip names,
    possessive phrases, and personal keywords so personal queries never
    leave the machine with identifying information.

    Args:
        query: The original query.
        intent: The classified intent.

    Returns:
        Tuple of (redacted_query, was_redacted: bool).
        If redaction would strip too many informative tokens (>75%),
        returns the original query with was_redacted=False.
    """
    import re

    if intent != "PERSONALISED_DECISION":
        return query, False

    redacted = query

    # Personal keywords to strip (from search.py's existing personal_keywords family)
    PERSONAL_STRIP = {
        'wife', 'husband', 'girlfriend', 'boyfriend', 'partner', 'spouse',
        'affair', 'divorce', 'marriage', 'wedding',
        'mortgage', 'bto', 'hdb', 'condo', 'rental',
        'salary', 'income', 'pay', 'bonus', 'savings',
    }

    # Strip possessive phrases: "my wife", "my husband", "our mortgage"
    redacted = re.sub(r'\b(my|our|her|his)\s+(\w+)',
                      lambda m: m.group(2) if m.group(2).lower() not in PERSONAL_STRIP else '',
                      redacted, flags=re.IGNORECASE)

    # Strip personal keywords
    for kw in PERSONAL_STRIP:
        redacted = re.sub(rf'\b{re.escape(kw)}\b', '', redacted, flags=re.IGNORECASE)

    # Strip currency amounts with S$ prefix
    redacted = re.sub(r'S?\$[\d,]+(?:\.\d{2})?', '', redacted)

    # Strip standalone numbers that look like amounts (4+ digits)
    redacted = re.sub(r'\b\d{4,}\b', '', redacted)

    # Clean up multiple spaces
    redacted = re.sub(r'\s+', ' ', redacted).strip()

    # Check if redaction stripped too much (abort guard)
    try:
        from athena.tools.web_triggers import should_abort_web_redaction
        if should_abort_web_redaction(query, redacted):
            return query, False  # Too much stripped, use original (accept privacy risk)
    except ImportError:
        pass

    return redacted, True


# --- Main Entry Point ---


def run_search(
    query: str,
    limit: int = 10,
    strict: bool = False,
    rerank: bool = True,  # default-on for programmatic/agent callers; crash-safe no-op if sentence_transformers unavailable
    debug: bool = False,
    json_output: bool = False,
    include_personal: bool = True,  # default-true for sovereign workspace
    privacy_mode: bool = False,
    intent: str | None = None,
    web: bool | None = None,  # None = auto via needs_web(); True/False = explicit override
    print_output: bool = True,  # When False, suppresses printing to stdout and returns payload directly
    vector_mode: str = "always",  # "always" | "auto" (speculative local-first w/ quality floor) | "local"
    evidence_floor: float = 0.0,  # Optional dense similarity floor for abstention (0 disables)
    summary_quota: float | None = None,  # Optional page-scoped summary doc quota [0, 1)
):
    import time
    t0 = time.time()

    detected_intent = intent or classify_query_intent(query)

    # P1.5: Compute Lambda score (objective risk tier) — drives retrieval depth
    lambda_info: dict | None = None
    try:
        from athena.core.lambda_scorer import compute_lambda
        lambda_info = compute_lambda(
            query,
            intent=detected_intent,
            web_required=bool(web),
        )
    except Exception:
        lambda_info = None  # Graceful degradation — proceed without Lambda

    # P1.3: Auto-fire web search based on freshness classification
    if web is None:
        try:
            from athena.tools.web_triggers import needs_web
            web, _web_reason = needs_web(query, detected_intent)
        except ImportError:
            web = False  # web_triggers not available, default to local-only

    # Lambda-informed web suppression: SNIPER queries (trivial greetings)
    # never need web search — saves latency and API calls
    if lambda_info and lambda_info.get("tier") == "SNIPER" and web:
        web = False

    effective_web = web
    effective_personal = False if privacy_mode else include_personal
    vector_failed = False  # FIX-03: Track vector channel health for degraded_recall flag
    channel_failures: list[str] = []
    rerank_used: bool = False

    # Isolate channel health per query execution to prevent concurrent pollution (F-01 fix)
    request_started_at = _utc_now_iso()
    request_health: dict[str, dict] = {}
    _prev_request_health = getattr(_request_health_tls, "active", None)
    _request_health_tls.active = request_health

    search_cache_enabled = (
        os.environ.get("ATHENA_SEARCH_CACHE", "").strip().lower()
        not in ("off", "false", "0", "no")
    )

    canonical_mtime = int(CANONICAL_PATH.stat().st_mtime) if CANONICAL_PATH.exists() else 0
    try:
        import athena.core.config as _cfg

        sys_learn_p = Path(_cfg.SYSTEM_LEARNINGS_FILE)
        user_prof_p = Path(_cfg.USER_PROFILE_FILE)
        sys_learn_mtime = int(sys_learn_p.stat().st_mtime) if sys_learn_p.exists() else 0
        user_prof_mtime = (
            int(user_prof_p.stat().st_mtime)
            if (effective_personal and user_prof_p.exists())
            else 0
        )
    except Exception:
        sys_learn_mtime = 0
        user_prof_mtime = 0

    # Define execution scope for strict cache isolation (F-07 fix: include corpus_fp)
    search_scope = {
        "schema": SEARCH_SCHEMA_VERSION,
        "limit": limit,
        "strict": strict,
        "rerank": rerank,
        "personal": effective_personal,
        "intent": detected_intent,
        "web": effective_web,
        "corpus_fp": f"{canonical_mtime}:{sys_learn_mtime}:{user_prof_mtime}",
    }
    if vector_mode != "always":
        search_scope["vector_mode"] = vector_mode

    # 0. Check cache first (exact match: zero network overhead)
    cache = get_search_cache()
    cached_results = cache.get(query, scope=search_scope) if search_cache_enabled else None

    if cached_results is not None:
        if not json_output:
            print(f'\n⚡ CACHE HIT: "{query}"')
            print("=" * 60)
        fused_results = cached_results
    else:
        # 0.5. Check Semantic Cache ONLY from offline SQLite cache (no blocking remote HTTP call)
        query_embedding = None
        semantic_hit = None
        has_semantic_candidates = (
            search_cache_enabled and cache.has_semantic_entries(scope=search_scope)
        )
        if has_semantic_candidates:
            try:
                from athena.memory.vectors import get_cached_embedding

                query_embedding = get_cached_embedding(query, task_type="RETRIEVAL_QUERY")
                if query_embedding:
                    semantic_hit = cache.get_semantic(query_embedding, scope=search_scope)
            except Exception:
                pass

        early_local_resolved = False

        if semantic_hit:
            if not json_output:
                print(f'🔥 SEMANTIC CACHE HIT: "{query}"')
                print("=" * 60)
            fused_results = semantic_hit
        else:
            if not json_output:
                print(
                    f'\n🔍 SMART SEARCH (Parallel Hybrid RRF{" + Rerank" if rerank else ""}): "{query}"'
                )
                print("=" * 60)

            # 1. Collect (Single-wave parallel execution across local, vector, and web)
            exclude_domains = [] if effective_personal else ["personal"]
            abandoned = threading.Event()

            def safe_exec(name, func):
                prev_active = getattr(_request_health_tls, "active", None)
                _request_health_tls.active = request_health
                try:
                    return func()
                except Exception as e:
                    if not abandoned.is_set():
                        print(f"   ⚠️ {name} task failed: {e}", file=sys.stderr)
                        if name == "vector":
                            _record_channel_health("vector", "failed", str(e))
                    return []
                finally:
                    _request_health_tls.active = prev_active

            def _vector_task():
                nonlocal query_embedding, semantic_hit, vector_failed

                if query_embedding is None:
                    try:
                        query_embedding = _embed_query_interactive(query)
                    except Exception as emb_err:
                        if not abandoned.is_set():
                            err_str = str(emb_err)
                            is_depleted = any(
                                t in err_str
                                for t in ("429", "402", "Payment", "Quota", "QuotaExhausted")
                            )
                            _record_channel_health(
                                "vector",
                                "depleted" if is_depleted else "failed",
                                err_str,
                            )
                            vector_failed = True
                            if not json_output:
                                print(
                                    f"\n   {YELLOW}⚠️  FALLBACK [DEGRADED]: Vector search unavailable ({emb_err}){RESET}",
                                    file=sys.stderr,
                                )
                        return []

                if abandoned.is_set():
                    return []

                if has_semantic_candidates and query_embedding:
                    hit = cache.get_semantic(query_embedding, scope=search_scope)
                    if hit:
                        semantic_hit = hit
                        return []

                return collect_vectors(
                    query, embedding=query_embedding, exclude_domains=exclude_domains
                )

            # P1.6: Privacy guard — redact personal info from web queries
            web_query = query
            web_redacted = False
            if effective_web and detected_intent == "PERSONALISED_DECISION":
                web_query, web_redacted = redact_query_for_web(query, detected_intent)

            local_tasks = {
                "canonical": lambda: collect_canonical(query),
                "fts_bm25": lambda: collect_fts_bm25(query),
                "filename": lambda: collect_filenames(query),
                "framework_docs": lambda: collect_framework_docs(query),
                "system_learnings": lambda: collect_system_learnings(query),
            }
            if effective_personal:
                local_tasks["user_profile"] = lambda: collect_user_learnings(
                    query, include_personal=True
                )
            extra_tasks: dict[str, Any] = {}
            if vector_mode != "local":
                extra_tasks["vector"] = _vector_task
            if effective_web:
                extra_tasks["web_search"] = lambda: collect_web_search_v2(web_query, limit=limit)

            lists: dict[str, list] = {}
            max_workers = max(4, len(local_tasks) + len(extra_tasks))
            executor = ThreadPoolExecutor(max_workers=max_workers)
            wait_on_exit = True
            try:
                # Launch slow network tasks (vector/web) first at t=0 so they claim
                # worker 0 immediately rather than queuing behind fast local channels.
                extra_futures = {
                    source: executor.submit(safe_exec, source, func)
                    for source, func in extra_tasks.items()
                }
                local_futures = {
                    executor.submit(safe_exec, source, func): source
                    for source, func in local_tasks.items()
                }

                # Collect fast local tasks first
                done_local, not_done_local = wait(
                    local_futures.keys(), timeout=5, return_when=ALL_COMPLETED
                )
                for future in done_local:
                    source = local_futures[future]
                    try:
                        lists[source] = future.result()
                    except Exception:
                        lists[source] = []
                for future in not_done_local:
                    source = local_futures[future]
                    wait_on_exit = False
                    lists[source] = []
                    if not json_output:
                        print(f"   ⚠️ {source} timed out (Tier 1 limit)", file=sys.stderr)

                # Speculative Local+ONNX quality-floor gate ("auto" mode, CS-464)
                vector_fut = extra_futures.get("vector")
                if (
                    vector_mode == "auto"
                    and not effective_web
                    and vector_fut is not None
                    and not vector_fut.done()
                ):
                    local_fused = weighted_rrf(dict(lists), intent=detected_intent)
                    non_boot_hits = [r for r in local_fused if r.source != "framework_docs"]
                    if len(non_boot_hits) >= min(2, limit) and local_fused:
                        if rerank:
                            from athena.tools.reranker import rerank_results

                            local_reranked = rerank_results(
                                query, local_fused[:25], top_k=limit
                            )
                            # Re-check if remote vector finished cleanly while ONNX ran
                            if not vector_fut.done():
                                top_logit = (
                                    local_reranked[0].signals.get("reranker", {}).get("score", -99.0)
                                    if (local_reranked and local_reranked[0].signals)
                                    else -99.0
                                )
                                word_len = len(query.split())
                                min_logit = 1.0 if word_len >= 3 else 2.5
                                strong_local_rrf = local_fused[0].rrf_score >= CONFIDENCE_MED
                                passes_logit_floor = (
                                    top_logit >= min_logit
                                    or (word_len >= 3 and top_logit >= 0.0 and strong_local_rrf)
                                )
                                if local_reranked and passes_logit_floor:
                                    fused_results = local_reranked
                                    if any(
                                        r.signals and "reranker" in r.signals
                                        for r in fused_results
                                    ):
                                        rerank_used = True
                                    early_local_resolved = True
                        elif local_fused[0].rrf_score >= CONFIDENCE_HIGH:
                            fused_results = local_fused[:limit]
                            early_local_resolved = True

                if early_local_resolved:
                    abandoned.set()
                    wait_on_exit = False
                elif extra_futures:
                    extra_timeout = INTERACTIVE_EXTRA_TIMEOUT_S if GOD_MODE else 18.0
                    deadline = time.monotonic() + extra_timeout
                    for source, fut in extra_futures.items():
                        remaining = max(0.05, deadline - time.monotonic())
                        try:
                            lists[source] = fut.result(timeout=remaining)
                        except Exception as e:
                            abandoned.set()
                            wait_on_exit = False
                            if not json_output:
                                print(f"   ⚠️ {source} timed out or failed: {e}", file=sys.stderr)
                            lists[source] = []
                            status = "timeout" if isinstance(e, TimeoutError) else "failed"
                            if source == "vector":
                                _record_channel_health("vector", status, str(e))
                                vector_failed = True
                            elif source == "web_search":
                                _record_channel_health("web_search", status, str(e))
            finally:
                executor.shutdown(wait=wait_on_exit, cancel_futures=not wait_on_exit)

            if semantic_hit:
                if not json_output:
                    print(f'🔥 SEMANTIC CACHE HIT: "{query}"')
                    print("=" * 60)
                fused_results = semantic_hit
            elif not early_local_resolved:
                if effective_web and len(lists.get("web_search", [])) >= 1:
                    from athena.core.governance import get_governance

                    get_governance().mark_web_search_performed(query)

                # 2. Fuse
                # Split vector results by their type-specific source for correct
                # per-type RRF weighting (e.g., case_study=3.0, session=3.0, protocol=2.8)
                vector_items = lists.pop("vector", [])
                for item in vector_items:
                    type_key = item.source  # e.g., "case_study", "session", "protocol"
                    if type_key not in lists:
                        lists[type_key] = []
                    lists[type_key].append(item)

                fused_results = weighted_rrf(lists, intent=detected_intent)

        # 3. Rerank
        if rerank and fused_results and not early_local_resolved and cached_results is None and not semantic_hit:
            # 50-candidate pool (was 25): the reranker can't rescue what fusion
            # buried below the cutoff; 50→top-k is the 2025-consensus shape.
            candidates = fused_results[:50]
            if not json_output:
                print(f"   ⚡ Reranking top {len(candidates)} candidates...")
            from athena.tools.reranker import rerank_results

            fused_results = rerank_results(query, candidates, top_k=limit)
            if fused_results and any(r.signals and "reranker" in r.signals for r in fused_results):
                rerank_used = True

        # Sync vector failure with request-scoped channel health tracker (C-2 & F-01 fix)
        health_snapshot = _snapshot_request_health(request_health)
        vector_status = health_snapshot.get("vector", {}).get("status")
        if vector_status and vector_status not in HEALTHY_STATUSES:
            vector_failed = True

        # Cache the result (Exact + Semantic) with explicit scope isolation
        # Do not cache degraded results (vector channel failed or any channel degraded/depleted)
        channel_failures = [k for k, v in health_snapshot.items() if v.get("status") not in HEALTHY_STATUSES]
        if (
            cached_results is None
            and not semantic_hit
            and fused_results
            and not vector_failed
            and not channel_failures
            and search_cache_enabled
        ):
            if query_embedding:
                cache.set(
                    query,
                    fused_results,
                    embedding=query_embedding,
                    scope=search_scope,
                )
            else:
                cache.set(query, fused_results, scope=search_scope)

    # 4. Filter (TD-084 EvidenceContract provenance gate + optional strict threshold)
    _profiling_query = bool(
        re.search(
            r"\b(profil\w*|psy-585|interpersonal|motives?|narcissis\w*|machiavell\w*|red flags?|vetting|counterparty)\b",
            query,
            re.IGNORECASE,
        )
    )
    fused_results, _contract_suppressed = apply_evidence_contract(
        fused_results,
        profiling=_profiling_query,
    )
    suppressed_count = _contract_suppressed
    if strict:
        high_conf = [r for r in fused_results if r.rrf_score >= CONFIDENCE_MED]
        low_conf = [r for r in fused_results if r.rrf_score < CONFIDENCE_MED]
        suppressed_count += len(low_conf)
        fused_results = high_conf
        if not json_output and len(low_conf) > 0:
            print(
                f"\n   🛡️ STRICT MODE: {len(low_conf)} low-confidence result(s) suppressed"
            )
    else:
        suppressed_count = 0

    fused_results, abstained = apply_memory_context_guards(
        fused_results,
        limit=limit,
        evidence_floor=evidence_floor,
        summary_quota=summary_quota,
    )

    if not json_output and fused_results:
        if vector_failed:
            print(f'\n<athena_grounding intent="{detected_intent}" quality="degraded" missing="vector">')
        else:
            print(f'\n<athena_grounding intent="{detected_intent}">')
        if detected_intent == "PERSONALISED_DECISION":
            print("   🎯 Intent: PERSONALISED DECISION (Prioritizing user profile, canonical constraints & precedent)")

    # 5. Present
    if not fused_results:
        if json_output:
            empty_payload: dict[str, Any] = {
                "results": [],
                "suppressed": suppressed_count,
                "intent": detected_intent,
                "degraded_recall": vector_failed,
                "quality": "degraded" if vector_failed else "miss",
                "abstained": abstained,
                "message": (
                    "Abstained: dense evidence below floor"
                    if abstained
                    else "No high-confidence results"
                ),
            }
            if print_output:
                print(json.dumps(empty_payload))
            _request_health_tls.active = _prev_request_health
            return empty_payload
        else:
            print(
                "  (Abstained: dense evidence below floor)"
                if abstained
                else ("  (No high-confidence results found)" if strict else "  (No results found)")
            )
            _request_health_tls.active = _prev_request_health
            return

    if not json_output:
        print(f"\n🏆 TOP {limit} RESULTS:")
        for i, doc in enumerate(fused_results[:limit], 1):
            if vector_failed:
                conf_badge = "[UNCALIBRATED]"
            elif doc.rrf_score >= CONFIDENCE_HIGH:
                conf_badge = "[HIGH]"
            elif doc.rrf_score >= CONFIDENCE_MED:
                conf_badge = "[MED]"
            else:
                conf_badge = "[LOW]"

            # Epistemic provenance badges (TD-084)
            if doc.metadata.get("claim_kind") == "design_proposal":
                conf_badge += "[PROPOSAL]"
            elif doc.metadata.get("claim_kind"):
                conf_badge += f"[{doc.metadata['claim_kind'].upper()}]"

            if doc.metadata.get("status") in ("superseded", "disputed"):
                conf_badge += f"[{doc.metadata['status'].upper()}]"

            has_rerank = "reranker" in doc.signals and "score" in doc.signals["reranker"]
            score_display = (
                f"Rerank:{doc.signals['reranker']['score']:.2f}"
                if (rerank and has_rerank)
                else f"RRF:{doc.rrf_score:.4f}"
            )
            print(f"\n  {i}. {conf_badge} [{score_display}] {doc.id}")

            if debug:
                print(f"     Signals: {json.dumps(doc.signals)}")

            if doc.metadata.get("path"):
                print(f"     📁 {doc.metadata['path']}")
            else:
                print(f"     📄 {doc.content[:100]}...")

        print("-" * 60)
        print("</athena_grounding>\n")
    else:
        # JSON output logic
        output = [doc.to_dict() for doc in fused_results[:limit]]
        is_degraded = vector_failed or bool(channel_failures)
        json_payload: dict[str, Any] = {
            "results": output,
            "suppressed": suppressed_count,
            "intent": detected_intent,
            "degraded_recall": is_degraded,  # FIX-03 & F-01: Surface true health to MCP consumers
            "quality": "degraded" if is_degraded else "hit",
            "abstained": False,
            "channels_failed": channel_failures,
            "rerank_used": rerank_used,
            "lambda": {
                "score": lambda_info["score"],
                "tier": lambda_info["tier"],
            } if lambda_info else None,
        }

        # Attach active personalisation frame for decision queries
        if detected_intent == "PERSONALISED_DECISION":
            try:
                from athena.tools.personalisation import (
                    build_personalisation_prompt,
                    build_user_state_snapshot,
                )

                user_state = build_user_state_snapshot()
                personalisation_ctx = build_personalisation_prompt(
                    query, fused_results[:limit], user_state=user_state, intent=detected_intent
                )
                # FIX-03: Append degraded recall warning to personalisation context
                if vector_failed:
                    personalisation_ctx += (
                        "\n\n⚠️ [DEGRADED RECALL] Vector search channel unavailable. "
                        "Semantic memory (case studies, sessions, protocols) may be missing. "
                        "Cross-verify critical decisions against .context/ files directly."
                    )
                json_payload["personalisation_context"] = personalisation_ctx
                json_payload["user_state"] = user_state
            except Exception:
                pass  # Graceful degradation if personalisation module unavailable

        if print_output:
            print(json.dumps(json_payload))

    # Retrieval Telemetry — A7 Instrumentation (MCDA Rank #1)
    # Logs every search invocation to enable data-driven pruning.
    with contextlib.suppress(Exception):
        import hashlib

        from athena.core.config import PROJECT_ROOT

        telemetry_dir = PROJECT_ROOT / ".agent" / "telemetry"
        telemetry_dir.mkdir(parents=True, exist_ok=True)
        log_path = telemetry_dir / "retrieval_log.jsonl"

        top_results = fused_results[:limit]
        high_count = sum(1 for r in top_results if r.rrf_score >= CONFIDENCE_HIGH)
        med_count = sum(1 for r in top_results if CONFIDENCE_LOW <= r.rrf_score < CONFIDENCE_HIGH)
        low_count = sum(1 for r in top_results if r.rrf_score < CONFIDENCE_LOW)

        # Classify retrieval quality
        if vector_failed:
            quality = "degraded"
        elif high_count >= 3:
            quality = "hit"
        elif high_count >= 1 or med_count >= 3:
            quality = "partial"
        else:
            quality = "miss"

        # Source distribution — which retrieval channels contributed
        source_counts: defaultdict[str, int] = defaultdict(int)
        for r in top_results:
            source_counts[r.source] += 1

        # Estimate tokens cleanly without per-query failing import
        tokens = _estimate_tokens(query)

        latency_ms = int((time.time() - t0) * 1000)
        telemetry_health = _snapshot_request_health(request_health)

        entry = {
            "ts": _utc_now_iso(),
            "query": query,
            "limit": limit,
            "strict": strict,
            "rerank": rerank,
            "total_results": len(fused_results),
            "quality": quality,
            "degraded_recall": vector_failed,
            "channel_health": telemetry_health,
            "confidence": {"high": high_count, "med": med_count, "low": low_count},
            "sources": dict(source_counts),
            "top_rrf": round(top_results[0].rrf_score, 5) if top_results else 0,
            "latency_ms": latency_ms,
            "tokens": tokens,
            "intent": detected_intent,
            "lambda_score": lambda_info["score"] if lambda_info else None,
            "lambda_tier": lambda_info["tier"] if lambda_info else None,
        }

        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

        # Also log to invocations.jsonl
        invocations_path = PROJECT_ROOT / ".athena" / "invocations.jsonl"
        invocations_path.parent.mkdir(parents=True, exist_ok=True)

        session_id = ""
        with contextlib.suppress(Exception):
            from athena.sessions import get_current_session_log
            log_file = get_current_session_log()
            if log_file:
                session_id = log_file.stem

        inv_entry = {
            "timestamp": _utc_now_iso(),
            "type": "skill",
            "name": "smart_search",
            "trigger": "search tool call",
            "session_id": session_id,
            "tokens_in": tokens,
            "tokens_out": 0,
            "latency_ms": latency_ms,
            "user_reaction": "",
        }
        with open(invocations_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(inv_entry, separators=(",", ":")) + "\n")

        # WS2.1: Write structured retrieval receipt for Stop Gate verification
        receipts_path = PROJECT_ROOT / ".athena" / "retrieval_receipts.jsonl"
        receipts_path.parent.mkdir(parents=True, exist_ok=True)
        completed_at = _utc_now_iso()
        result_ids = [str(getattr(r, "id", "")) for r in fused_results[:limit]]
        result_hash = hashlib.sha256("|".join(result_ids).encode("utf-8")).hexdigest()[:16]
        receipt = {
            "schema": "retrieval-receipt-v2",
            "ts": completed_at,
            "started_at": request_started_at,
            "completed_at": completed_at,
            "session_id": session_id,
            "query": query,
            "query_hash": hashlib.sha256(query.encode("utf-8")).hexdigest()[:16],
            "intent": detected_intent,
            "tier": lambda_info["tier"] if lambda_info else "STANDARD",
            "channels_ok": [k for k, v in telemetry_health.items() if v.get("status") in HEALTHY_STATUSES],
            "channels_failed": [k for k, v in telemetry_health.items() if v.get("status") not in HEALTHY_STATUSES],
            "result_count": len(fused_results),
            "result_ids": result_ids,
            "result_hash": result_hash,
            "reranker": "cross_encoder" if rerank_used else "rrf_only",
            "quality": quality,
        }
        with open(receipts_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(receipt) + "\n")

    _request_health_tls.active = _prev_request_health
    return json_payload if json_output else fused_results[:limit]



if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("query", help="Search query")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--rerank", dest="rerank", action="store_true", default=True,
                        help="Use Cross-Encoder reranking (default: on)")
    parser.add_argument("--no-rerank", dest="rerank", action="store_false")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--privacy-mode", action="store_true", help="Exclude personal/psychology vectors")
    parser.add_argument("--intent", choices=["PERSONALISED_DECISION", "SYSTEM_KNOWLEDGE", "GENERAL"],
                        help="Explicitly override query intent classification")
    parser.add_argument("--web", action="store_true", help="Enable live web search grounding channel")
    args = parser.parse_args()

    run_search(
        args.query,
        args.limit,
        args.strict,
        args.rerank,
        args.debug,
        args.json,
        privacy_mode=args.privacy_mode,
        intent=args.intent,
        web=args.web,
    )
