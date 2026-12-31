"""
athena.mcp_server
=================

MCP Tool Server for Project Athena.
Exposes core capabilities (search, quicksave, health, session) as
standardized MCP tools, consumable by any MCP-compatible client.

Transport: stdio (default), SSE (optional via --sse flag).

Usage:
    # stdio (for IDE integration like Antigravity / Claude Desktop)
    python -m athena.mcp_server

    # SSE (for remote / multi-client access)
    python -m athena.mcp_server --sse --port 8765
"""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env if present
current = Path(__file__).resolve()
project_root = None
for parent in current.parents:
    if (parent / "pyproject.toml").exists():
        project_root = parent
        break

if project_root:
    load_dotenv(project_root / ".env")
else:
    load_dotenv()

import hashlib
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from typing import TypedDict

from fastmcp import FastMCP

from athena.core.permissions import (
    get_permissions,
)

# ---------------------------------------------------------------------------
# Server Init
# ---------------------------------------------------------------------------

mcp = FastMCP(
    name="athena",
    version="1.1.0",
    instructions=(
        "Project Athena MCP Server — sovereign strategic intelligence and personal "
        "cognitive infrastructure. Use these tools to query the Exocortex, pre-screen "
        "decisions, evaluate risk, save checkpoints, and manage sessions.\n\n"
        "All tools are gated by the Permissioning Layer. Use permission_status to see "
        "accessible capabilities. Use set_secret_mode to toggle demo mode.\n\n"
        "SERVER-SIDE INVARIANTS & ASYMMETRIC CONSTRAINTS (ENFORCED ACROSS ALL CALLERS):\n"
        "1. LAW #1 (NO IRREVERSIBLE RUIN): Never propose, approve, or execute unhedged survival "
        "risks (capital allocation exceeding One-Third Kelly sizing, unbacked contracts, or "
        "irreversible destructive actions).\n"
        "2. EPISTEMIC FIDELITY & FACT-GROUNDING (LAW #2 & #5): Distinguish verified empirical facts "
        "from inferred assumptions. When reporting findings or answering non-trivial strategic "
        "questions, ground substantive claims in retrieved Exocortex records or live verified "
        "data. Never hallucinate consensus or mask uncertainty.\n"
        "3. CROSS-REPO MEMORY BURDEN: When recording lessons or checkpoints, scope reach explicitly "
        "(project vs platform vs general). Lessons claimed as 'verified' require concrete computational "
        "or terminal proof; claims of 'general' scope require explicit domain-independence justification.\n"
        "4. SECRECY & LEAKAGE PROHIBITION: Never export, log, or leak unredacted credentials, "
        "API keys, private financial accounts, or sensitive identity tokens."
    ),
)

logger = logging.getLogger("athena.mcp")


def _resolve_env_vector_mode() -> str | None:
    """Return optional ATHENA_VECTOR_MODE override ('local' | 'auto' | 'always')."""
    mode = os.getenv("ATHENA_VECTOR_MODE", "").strip().lower()
    if mode in ("local", "auto", "always"):
        return mode
    return None

# ---------------------------------------------------------------------------
# TOOL: smart_search
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "memory", "search"},
)
def smart_search(
    query: str,
    limit: int = 10,
    strict: bool = False,
    rerank: bool = True,  # default-on; Cross-Encoder rerank is crash-safe (no-op if sentence_transformers unavailable)
    web: bool | None = None,
    evidence_floor: float = 0.0,
    summary_quota: float | None = None,
    max_chars: int = 0,
    compact: bool = False,
) -> dict:
    """
    Search Athena's knowledge base using hybrid RAG (Canonical + Vectors +
    Filenames + Framework Docs + SQLite) with RRF fusion and ONNX reranker.

    Args:
        query: The search query string.
        limit: Maximum number of results to return (default 10).
        strict: If True, filter out low-confidence results.
        rerank: If True, apply Cross-Encoder reranking to top candidates.
        web: If True, enable live web search grounding. Default auto —
             live web grounding fires automatically for freshness-sensitive
             queries when set to None/False; pass True to force web.
        evidence_floor: Optional min dense similarity (0 disables). Abstains
             with 0 results when best dense hit falls below the floor.
        summary_quota: Optional max share [0, 1) of the returned page that
             summary/index docs may occupy.
        max_chars: Optional wire-exact compact JSON char budget (0 disables).
        compact: If True, trim passages to compact previews (up to 3 leading
             80-char previews when combined with max_chars) and hoist shared
             source metadata.

    Returns:
        dict with 'results' (list of matches) and 'meta' (query info).
    """
    from athena.core.governance import get_governance
    from athena.tools.search import run_search

    # Permission gate
    perms = get_permissions()
    perms.gate("smart_search")

    # Execute search directly without stdout hijacking (WS3.1 / M-1 fix)
    effective_vector_mode = _resolve_env_vector_mode() or "always"
    results = run_search(
        query=query,
        limit=limit,
        strict=strict,
        rerank=rerank,
        json_output=True,
        web=web,
        print_output=False,
        vector_mode=effective_vector_mode,
        evidence_floor=evidence_floor,
        summary_quota=summary_quota,
    )
    if not isinstance(results, dict):
        results = {"results": [], "error": "Search returned invalid payload"}

    # Governance: Mark search as performed ONLY after clean completion
    if isinstance(results, dict) and not results.get("error"):
        get_governance().mark_search_performed(query)

    response = {
        "results": results if isinstance(results, list) else results,
        "meta": {
            "query": query,
            "limit": limit,
            "strict": strict,
            "rerank": rerank,
            "web": web,
            "timestamp": datetime.now().isoformat(),
        },
    }
    if max_chars > 0 or compact:
        from athena.tools.mcp_budget import apply_mcp_budget

        target_path = (
            ("results", "results")
            if isinstance(response.get("results"), dict)
            else ("results",)
        )
        response = apply_mcp_budget(
            response,
            results_path=target_path,
            max_chars=max_chars,
            compact=compact,
        )
    return response


# ---------------------------------------------------------------------------
# TOOL: agentic_search (RAG v2)
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "memory", "search", "admin"},
)
def agentic_search(
    query: str,
    limit: int = 10,
    validate: bool = True,
    web: bool | None = None,
) -> dict:
    """
    Agentic RAG v2 — Multi-step query decomposition with parallel search
    and cosine validation. Use this for complex, multi-part queries.

    Pipeline: Decompose → Parallel Retrieve → Validate → Synthesize

    Args:
        query: Complex search query (e.g. "trading risk protocols and case studies").
        limit: Maximum number of results to return (default 10).
        validate: If True, validate results via cosine similarity against original query.
        web: If True, enable live web search grounding.

    Returns:
        dict with 'results', 'sub_queries', 'decomposed', and 'meta'.
    """
    from athena.tools.agentic_search import agentic_search as _agentic_search

    # Permission gate
    perms = get_permissions()
    perms.gate("agentic_search")

    result = _agentic_search(query=query, limit=limit, validate=validate, web=web or False)

    return {
        "results": [r.to_dict() for r in result["results"]],
        "sub_queries": result["sub_queries"],
        "decomposed": result["decomposed"],
        "meta": {
            **result["meta"],
            "web": web,
            "timestamp": datetime.now().isoformat(),
        },
    }


# ---------------------------------------------------------------------------
# TOOL: quicksave
# ---------------------------------------------------------------------------

_LATEX_EXPLICIT_RE = re.compile(r"\\text\{|\\\(|\\\[|\$\$[\s\S]+?\$\$")
_LATEX_DOLLAR_PAIR_RE = re.compile(r"\$([^$\n]+)\$")
_CURRENCY_RE = re.compile(r"(?:[A-Za-z]{1,3}\$?|\$)?-?\$?[0-9]+[\d.,]*(?:k|K|m|M)?")
_CURRENCY_RATE_RE = re.compile(r"\$/(?:hr|h|day|month|year|lot|pip|MTok)\b")


def _has_raw_latex_delimiters(text: str) -> bool:
    """Currency-safe check for raw LaTeX/KaTeX delimiters outside code blocks."""
    cleaned = re.sub(r"```[\s\S]*?```", "", text)
    cleaned = re.sub(r"`[^`\n]+`", "", cleaned)
    if _LATEX_EXPLICIT_RE.search(cleaned):
        return True
    stripped = _CURRENCY_RE.sub("", cleaned)
    stripped = _CURRENCY_RATE_RE.sub("", stripped)
    for inner in _LATEX_DOLLAR_PAIR_RE.findall(stripped):
        tok = inner.strip()
        if not tok or re.match(r"^[A-Z0-9_]+$", tok):
            continue
        if tok.startswith("\\") or any(ch in tok for ch in r"\^_=()"):
            return True
    return False


def _collect_quicksave_audit_warnings(text: str) -> list[str]:
    """Run non-blocking <5ms governance checks on quicksave content (LaTeX + GTO receipts)."""
    warnings: list[str] = []
    if not text:
        return warnings

    if _has_raw_latex_delimiters(text):
        warnings.append(
            "LATEX_LEAK: Raw LaTeX/KaTeX delimiters detected; use plain ASCII/Unicode math and currency."
        )

    try:
        from athena.core.jsonl_tail import read_tail_jsonl_records
        from athena.intelligence.gto_engine import (
            find_unreceipted_engine_claims,
            get_receipts_path,
        )

        rpath = get_receipts_path()
        tail_records = read_tail_jsonl_records(rpath, max_bytes=131_072, max_lines=500)
        void_ids = {
            str(rec["void_receipt_id"])
            for rec in tail_records
            if "void_receipt_id" in rec
        }
        valid_ids = {
            str(rec["receipt_id"])
            for rec in tail_records
            if "receipt_id" in rec and str(rec["receipt_id"]) not in void_ids
        }
        # Receipts are pre-verified via bounded tail read above; enforce sentence-local
        # receipt binding without O(N)-scanning the full JSONL log.
        unreceipted = find_unreceipted_engine_claims(
            text,
            receipts_path=None,
            valid_receipt_ids=valid_ids,
        )
        if unreceipted:
            warnings.append(
                f"UNRECEIPTED_GTO_CLAIM: {', '.join(unreceipted)} "
                "(cite valid GTO-xxxxxxxx receipt or tag [agent-estimate])."
            )
    except Exception:
        pass

    try:
        from athena.memory.learnings import check_extraction_hygiene

        warnings.extend(check_extraction_hygiene(text))
    except Exception:
        pass

    return warnings


@mcp.tool(
    tags={"write", "session", "checkpoint"},
)
def quicksave(
    summary: str,
    bullets: list[str] | None = None,
) -> dict:
    """
    Save a checkpoint to the current session log. Appends a timestamped
    block with a summary and optional bullet points. Also attaches non-blocking
    audit_warnings for raw LaTeX leaks or unreceipted GTO engine claims.

    Args:
        summary: Brief description of what was accomplished/decided.
        bullets: Optional list of specific items to record.

    Returns:
        dict with 'status', 'log_file', 'timestamp', 'governance', and 'audit_warnings'.
    """
    from athena.core.governance import get_governance
    from athena.core.taint import TaintBlockedError
    from athena.sessions import append_checkpoint

    # Permission gate
    perms = get_permissions()
    perms.gate("quicksave")

    # Governance: Check Triple-Lock compliance (canonical rule)
    gov = get_governance()
    lock_result = gov.evaluate_triple_lock()
    violation = None
    if not lock_result["compliant"]:
        violation = f"TRIPLE-LOCK VIOLATION: Missing: {', '.join(lock_result['missing'])}"

    gov.verify_exchange_integrity()  # Reset state

    try:
        log_path = append_checkpoint(summary, bullets)
        payload_text = summary if not bullets else f"{summary}\n" + "\n".join(bullets)
        audit_warnings = _collect_quicksave_audit_warnings(payload_text)
        return {
            "status": "ok",
            "log_file": str(log_path),
            "timestamp": datetime.now().isoformat(),
            "governance": violation or "COMPLIANT",
            "audit_warnings": audit_warnings,
        }
    except TaintBlockedError as e:
        return {
            "status": "blocked",
            "taint_blocked": True,
            "error": str(e),
            "hint": "Session is quarantined due to untrusted input; start a fresh session or clear taint manually with human confirmation.",
        }
    except FileNotFoundError as e:
        return {
            "status": "error",
            "error": str(e),
            "hint": "No active session. Run boot first.",
        }


# ---------------------------------------------------------------------------
# TOOL: health_check
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "system", "health"},
)
def health_check() -> dict:
    """
    Run a health audit of Athena's core services (Vector API, Database).

    Returns:
        dict with check results for each subsystem.
    """
    from athena.core.health import HealthCheck

    # Permission gate
    get_permissions().gate("health_check")

    vector = HealthCheck.check_vector_api()
    db = HealthCheck.check_database()
    from athena.tools.web_providers import get_web_health
    web_health = get_web_health()

    return {
        "vector_api": vector,
        "database": db,
        "web_search": web_health,
        "overall": "PASS" if (vector["status"] == "PASS" and db["status"] == "PASS") else "FAIL",
        "timestamp": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# TOOL: recall_session
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "session", "memory"},
)
def recall_session(lines: int = 50) -> dict:
    """
    Retrieve the most recent session log content.

    Args:
        lines: Number of lines from the end of the log to return (default 50).

    Returns:
        dict with session file path and recent content.
    """
    from athena.sessions import recall_last_session

    # Permission gate
    perms = get_permissions()
    perms.gate("recall_session")

    log_path = recall_last_session()

    if not log_path or not log_path.exists():
        return {
            "status": "error",
            "error": "No active session log found.",
        }

    content = log_path.read_text(encoding="utf-8")
    content_lines = content.splitlines()

    # Return the last N lines
    tail = content_lines[-lines:] if len(content_lines) > lines else content_lines
    tail_text = "\n".join(tail)

    # Redact if in secret mode
    if perms.secret_mode:
        tail_text = perms.redact(tail_text)

    return {
        "status": "ok",
        "session_file": str(log_path),
        "session_id": log_path.stem,
        "total_lines": len(content_lines),
        "content": tail_text,
    }


# ---------------------------------------------------------------------------
# TOOL: governance_status
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "system", "governance"},
)
def governance_status() -> dict:
    """
    Check the current Triple-Lock governance state. Shows whether semantic
    search and web search have been performed in the current exchange.

    Returns:
        dict with governance state and integrity score.
    """
    from athena.core.governance import get_governance

    # Permission gate
    get_permissions().gate("governance_status")

    gov = get_governance()
    state = gov._state.copy()

    return {
        "semantic_search_performed": state.get("semantic_search_performed", False),
        "web_search_performed": state.get("web_search_performed", False),
        "integrity_score": gov.get_integrity_score(),
        "compliant": state.get("semantic_search_performed", False)
        and state.get("web_search_performed", False),
        "timestamp": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# TOOL: list_memory_paths
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "system", "config"},
)
def list_memory_paths() -> dict:
    """
    List all active memory directories that Athena searches over.
    Useful for understanding what knowledge domains are indexed.

    Returns:
        dict with core and extended memory paths.
    """
    from athena.core.config import (
        CORE_DIRS,
        EXTENDED_DIRS,
        get_active_memory_paths,
    )

    # Permission gate
    get_permissions().gate("list_memory_paths")

    core = {k: str(v) for k, v in CORE_DIRS.items()}
    extended = [{"path": str(p), "maps_to": t} for p, t in EXTENDED_DIRS]
    active = [str(p) for p in get_active_memory_paths()]

    return {
        "core_directories": core,
        "extended_directories": extended,
        "active_count": len(active),
    }


# ---------------------------------------------------------------------------
# RESOURCE: session_log (current)
# ---------------------------------------------------------------------------


@mcp.resource(
    uri="athena://session/current",
    name="Current Session Log",
    description="The full content of the active session log file.",
)
def current_session_resource() -> str:
    """Return the full current session log as a resource."""
    from athena.sessions import recall_last_session

    perms = get_permissions()
    perms.gate("recall_session")

    log_path = recall_last_session()
    if not log_path or not log_path.exists():
        return "No active session."

    content = log_path.read_text(encoding="utf-8")
    if perms.secret_mode:
        content = perms.redact(content)
    return content


# ---------------------------------------------------------------------------
# RESOURCE: canonical memory
# ---------------------------------------------------------------------------


@mcp.resource(
    uri="athena://memory/canonical",
    name="Canonical Memory",
    description="The Canonical Memory (CANONICAL.md) — Athena's constitution.",
)
def canonical_memory_resource() -> str:
    """Return the Canonical Memory content."""
    from athena.core.config import CANONICAL_PATH

    perms = get_permissions()
    perms.gate("smart_search")

    if not CANONICAL_PATH.exists():
        return "CANONICAL.md not found."

    content = CANONICAL_PATH.read_text(encoding="utf-8")

    # Redact in secret mode
    if perms.secret_mode:
        content = perms.redact(content)

    return content


# ---------------------------------------------------------------------------
# TOOL: set_secret_mode
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"admin", "security", "mode"},
)
def set_secret_mode(enabled: bool) -> dict:
    """
    Toggle Secret Mode (demo/external mode). When active, only PUBLIC
    tools are accessible and sensitive content is redacted.

    Args:
        enabled: True to activate secret mode, False to deactivate.

    Returns:
        dict with mode state and list of blocked tools.
    """
    perms = get_permissions()
    perms.gate("set_secret_mode")
    return perms.set_secret_mode(enabled)


# ---------------------------------------------------------------------------
# TOOL: meta_awareness_check
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "system", "governance"},
)
def meta_awareness_check(prompt: str) -> dict:
    """
    Code-enforced meta-awareness classification. Call on user prompt.

    Args:
        prompt: User prompt string to evaluate.

    Returns:
        dict with fired classes and optional system-reminder injection.
    """
    from athena.core.gate_meta import REMINDER_TEMPLATE, classify

    # Carried over from the duplicate definition this replaced: that one gated
    # on permissions, this one did not, and it silently won because it was
    # defined later in the file. Dropping the gate would have been a governance
    # regression nobody asked for.
    get_permissions().gate("meta_awareness_check")

    fired = classify(prompt)
    if not fired:
        return {"fired": [], "injection": None}

    return {
        "fired": fired,
        "injection": REMINDER_TEMPLATE.format(classes=", ".join(fired)),
        "telemetry_path": ".athena/invocations.jsonl",
    }


# ---------------------------------------------------------------------------
# TOOL: permission_status
# ---------------------------------------------------------------------------



@mcp.tool(
    tags={"read", "system", "security"},
)
def permission_status() -> dict:
    """
    Show the current permission state: caller level, secret mode,
    accessible/blocked tools, and tool manifest.

    Returns:
        dict with full permission state and tool manifest.
    """
    perms = get_permissions()
    perms.gate("permission_status")
    status = perms.get_status()
    status["manifest"] = perms.get_tool_manifest()
    return status


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

@mcp.tool(
    tags={"governance", "compliance"},
)
def report_external_web_search(
    query: str,
    source_urls: list[str] | None = None,
) -> dict:
    """Report that external web research was performed (e.g., via IDE's native
    search_web tool).

    Pass ``source_urls`` for verifiable receipt provenance; omitting URLs marks
    the entry as self-reported rather than receipt-verified.

    Args:
        query: The query that was searched on the web.
        source_urls: Optional list of verified URLs consulted during the search.

    Returns:
        dict with confirmation, verified_receipts flag, and timestamp.
    """
    import json

    from athena.core.config import PROJECT_ROOT
    from athena.core.governance import get_governance

    perms = get_permissions()
    perms.gate("report_external_web_search")

    clean_urls = [u.strip() for u in (source_urls or []) if isinstance(u, str) and u.strip()][:20]
    verified_receipts = bool(clean_urls)

    gov = get_governance()
    gov.mark_web_search_performed(query)

    # Log to invocations.jsonl
    invocations_path = PROJECT_ROOT / ".athena" / "invocations.jsonl"
    try:
        invocations_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "web_search_external",
            "query": query[:200],  # Truncate for privacy
            "verified_receipts": verified_receipts,
            "source_urls": clean_urls,
        }
        with open(invocations_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass  # Best effort logging

    return {
        "status": "ok",
        "verified_receipts": verified_receipts,
        "source_count": len(clean_urls),
        "message": (
            "External web search logged with verifiable URL receipts."
            if verified_receipts
            else "External web search logged (self-reported; pass source_urls for receipt provenance)."
        ),
        "timestamp": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# TOOL: search_web
# ---------------------------------------------------------------------------


@mcp.tool(
    tags={"read", "search", "web"},
)
def search_web(
    query: str,
    limit: int = 5,
) -> dict:
    """Execute live web search via Athena's resilient multi-provider failover chain
    (Serper -> Brave -> DuckDuckGo). Returns structured results and explicit
    tri-state grounding_status (ok, degraded, tool_error).

    Use this whenever you need fresh, external facts or when IDE-native web search
    is unavailable or fails.

    Args:
        query: Search query string.
        limit: Maximum results to return (default 5).

    Returns:
        dict with 'results', 'metadata' (provider, errors, fetched_at),
        'grounding_status' ('ok' | 'degraded' | 'tool_error'), and 'directive'.
    """
    import json

    from athena.core.config import PROJECT_ROOT
    from athena.core.governance import get_governance
    from athena.tools.web_providers import web_search as provider_web_search

    perms = get_permissions()
    perms.gate("search_web")

    results_raw, meta = provider_web_search(query, limit=limit)
    status = meta.get("grounding_status", "ok" if results_raw else "tool_error")

    gov = get_governance()
    if status != "tool_error":
        gov.mark_web_search_performed(query)

    # Log to invocations.jsonl
    invocations_path = PROJECT_ROOT / ".athena" / "invocations.jsonl"
    try:
        invocations_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": "web_search",
            "query": query[:200],
            "grounding_status": status,
            "provider": meta.get("provider", "none"),
            "result_count": len(results_raw),
        }
        with open(invocations_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass

    directive = None
    if status == "tool_error":
        directive = (
            "CIRCUIT BREAKER (P514): All web search providers failed (tool_error). "
            "Do NOT assert facts or universal-negative claims ('does not exist', 'never made') "
            "from internal model weights alone. Either cite the search failure and state "
            "epistemic uncertainty, use alternate tools (e.g. read_url_content), or ask the user."
        )
    elif status == "degraded":
        directive = (
            f"Note: Web search ran on fallback provider '{meta.get('provider')}'. "
            "Verify critical facts if answer hinges on high-stakes details."
        )

    results_data = [
        {
            "title": r.title,
            "snippet": r.snippet,
            "url": r.url,
            "fetched_at": r.fetched_at,
            "provider": r.provider,
            "position": r.position,
        }
        for r in results_raw
    ]

    return {
        "results": results_data,
        "metadata": meta,
        "grounding_status": status,
        "directive": directive,
    }


@mcp.tool(
    tags={"governance", "classification"},
)
def classify_turn(
    query: str,
) -> dict:
    """Classify a user query's risk level and determine if web search is needed.

    This is a deterministic classifier (no LLM). Call at the start of each turn
    to set the appropriate risk level for governance. This makes SNIPER/ULTRA
    modes reachable — without this call, everything defaults to STANDARD.

    Args:
        query: The user's query text.

    Returns:
        dict with risk_level, web_required, intent, and reason.
    """
    from athena.core.governance import RiskLevel, get_governance
    from athena.tools.search import classify_query_intent

    perms = get_permissions()
    perms.gate("classify_turn")

    intent = classify_query_intent(query)
    gov = get_governance()

    # Determine web requirement and frame detection
    web_required = False
    web_reason = "none"
    underspec_opt = False
    in_game_opt_trap = False
    modality_lock_in = False
    try:
        from athena.tools.web_triggers import (
            is_in_game_optimization_trap,
            is_modality_lock_in,
            is_underspecified_optimization,
            needs_web,
        )
        web_required, web_reason = needs_web(query, intent)
        underspec_opt = is_underspecified_optimization(query)
        in_game_opt_trap = is_in_game_optimization_trap(query)
        modality_lock_in = is_modality_lock_in(query)
    except ImportError:
        # web_triggers not yet available — fall back to intent-based rule
        web_required = intent == "GENERAL"  # Conservative default
        web_reason = "fallback_intent"

    # Classify risk level via deterministic lambda_scorer (Phase C1)
    from athena.core.lambda_scorer import compute_lambda
    lambda_res = compute_lambda(
        query,
        intent=intent,
        web_required=web_required,
        underspec_opt=underspec_opt,
    )
    risk_level = lambda_res["risk_level"]
    is_crisis = lambda_res.get("is_crisis", False)
    crisis_referral = lambda_res.get("crisis_referral")

    if is_crisis:
        # Protocol 509 hard stop: bypass web search, do not escalate cognitive loops
        web_required = False
        web_reason = "crisis_gate_hard_stop"
    elif risk_level == RiskLevel.ULTRA:
        web_required = True
        if web_reason == "none":
            web_reason = "ultra_tier"

    # Set the governance risk level (this is what makes SNIPER/ULTRA reachable)
    gov.set_risk_level(risk_level)

    from athena.core.lambda_scorer import assess_intel_posture
    intel_posture = assess_intel_posture(query, lambda_res=lambda_res, intent=intent)

    return {
        "risk_level": risk_level.name,
        "lambda_score": lambda_res["score"],
        "lambda_features": lambda_res["features"],
        "intel_posture": intel_posture,
        "is_crisis": is_crisis,
        "crisis_referral": crisis_referral,
        "web_required": web_required,
        "web_reason": web_reason,
        "underspec_opt": underspec_opt,
        "in_game_opt_trap": in_game_opt_trap,
        "modality_lock_in": modality_lock_in,
        "intent": intent,
        "query_words": len(query.strip().split()),
        "timestamp": datetime.now().isoformat(),
    }


@mcp.tool(
    tags={"governance", "reasoning", "cluster15"},
)
def frame_open(
    frame_json: str,
    session: str = "",
    lock: bool = False,
    lite: bool = False,
) -> dict:
    """Pre-register a problem frame BEFORE solving (RSN-504 Gate 5b).

    Supports two contract tiers:
      - strict (default, R1-R13 + VOI stop-rule): mandatory for irreversible
        (reversibility <= 2) or ULTRA-tier decisions.
      - lite (lite=True): lightweight 4-field pre-registration (literal_request,
        candidate_reframe, discriminating_test, review_date + optional reframe_prior)
        for reversible STANDARD/SNIPER turns. Blocked by R14 if reversibility <= 2
        or tier == ULTRA.
    """
    from athena.intelligence.frame_ledger import (
        DEFAULT_LEDGER,
        FrameLedger,
        build_frame,
        compute_evi,
    )

    perms = get_permissions()
    perms.gate("frame_open")

    payload = json.loads(frame_json)
    frame = build_frame(payload, session=session, lite=lite)
    ledger = FrameLedger(DEFAULT_LEDGER)
    result = ledger.open(frame, lock=lock)
    if frame.frame_mode == "lite":
        voi_verdict = "LITE_BYPASS"
        voi_net_evi = None
    else:
        voi = compute_evi(
            frame.p_flip,
            frame.delta_payoff,
            frame.info_cost,
            frame.framing_budget_min,
            frame.cost_of_delay_per_day,
        )
        voi_verdict = voi.verdict
        voi_net_evi = voi.net_evi
    out: dict = {
        "frame_id": frame.id,
        "frame_mode": frame.frame_mode,
        "ok": result.ok,
        "blockers": [v.to_dict() for v in result.blockers],
        "warnings": [v.to_dict() for v in result.warnings],
        "voi_verdict": voi_verdict,
        "voi_net_evi": voi_net_evi,
        "ledger": str(DEFAULT_LEDGER),
        "contract_report": result.to_ascii(),
    }

    priors = [float(h.prior) for h in frame.hypotheses if h.prior is not None]
    max_prior = max(priors) if priors else 0.0
    if max_prior >= 0.80:
        try:
            from athena.intelligence.calibration import (
                calibrate_probability,
                get_calibration_status,
            )

            cal = get_calibration_status()
            if cal.get("status") == "ok":
                frame_domain = getattr(frame, "domain", None) or None
                cal_res = calibrate_probability(max_prior, domain=frame_domain, status=cal)
                k_val = float(cal_res.get("k", 1.0))
                n_val = int(cal_res.get("n", 0))
                reliable = bool(cal_res.get("sample_reliable", False))
                if not reliable or k_val < 0.75:
                    out["overconfidence_advisory"] = {
                        "max_prior": round(max_prior, 4),
                        "shrunk_prior": round(float(cal_res["calibrated_prob"]), 3),
                        "k": round(k_val, 4),
                        "n": n_val,
                        "sample_reliable": reliable,
                        "shrinkage_source": cal_res.get("shrinkage_source", "global"),
                        "message": "Cite base-rate audit (DEC-140) before committing >= 0.80 confidence.",
                    }
        except Exception:
            pass

    return out


@mcp.tool(
    tags={"governance", "reasoning", "cluster15"},
)
def frame_validate(frame_json: str = "", frame_id: str = "") -> dict:
    """Run the R1-R10 frame contract + VOI stop rule on a frame.

    Call this on the CANDIDATE REFRAME before spending solution effort, and on
    any locked frame before a REVIEW date. Rejecting a bad frame early is the
    cheapest gate in the system; there is no probe that costs less.

    Args:
        frame_json: inline frame JSON (omit if using frame_id).
        frame_id: id of a frame already in the ledger.

    Returns:
        dict with the contract verdict, per-rule violations, and VOI verdict.
    """
    from athena.intelligence.frame_ledger import (
        DEFAULT_LEDGER,
        FrameLedger,
        build_frame,
        compute_evi,
        validate_frame,
    )

    perms = get_permissions()
    perms.gate("frame_validate")

    if frame_id:
        frame = FrameLedger(DEFAULT_LEDGER).get(frame_id)
        if frame is None:
            return {"ok": False, "error": f"unknown frame {frame_id}"}
    elif frame_json:
        frame = build_frame(json.loads(frame_json))
    else:
        return {"ok": False, "error": "provide frame_json or frame_id"}

    result = validate_frame(frame)
    voi = compute_evi(
        frame.p_flip,
        frame.delta_payoff,
        frame.info_cost,
        frame.framing_budget_min,
        frame.cost_of_delay_per_day,
    )
    return {
        "frame_id": frame.id,
        "ok": result.ok,
        "blockers": [v.to_dict() for v in result.blockers],
        "warnings": [v.to_dict() for v in result.warnings],
        "voi_verdict": voi.verdict,
        "contract_report": result.to_ascii(),
        "voi_report": voi.to_ascii(),
    }


@mcp.tool(
    tags={"governance", "reasoning", "cluster15"},
)
def frame_resolve(
    frame_id: str,
    supported: str = "",
    killed: str = "",
    regret: float | None = None,
    note: str = "",
    action: str = "",
    classification: str = "",
    observed_value: float | None = None,
    decision_receipt_id: str = "",
    evidence_refs: str = "",
    partially_observed: bool = False,
    guard_artifact_path: str = "",
    edge_case: bool = False,
) -> dict:
    """Score a locked frame against reality at its REVIEW date.

    Resolution is appended to the ledger as a NEW event; the pre-registered
    frame is never edited (that is the point of pre-registration). Produces the
    per-frame Brier score, whether the top hypothesis survived, and the
    realised regime.

    Args:
        frame_id: id of the frame being resolved.
        supported: comma-separated hypothesis ids that survived.
        killed: comma-separated hypothesis ids that were falsified.
        regret: optional self-reported regret, 0-10, recorded as an outcome
            signal (not as evidence for the diagnosis).
        note: one-line evidence note.
        action: what was actually done.
        classification: optional outcome classification ('PROCESS', 'INFORMATION', or 'LUCK').
        observed_value: optional numeric outcome value (required for 'LUCK').
        decision_receipt_id: optional GTO decision receipt id linking decision to frame.
        evidence_refs: optional comma-separated file paths or receipt ids supporting resolution.
        partially_observed: True if resolving early/partially without full horizon observation.
        guard_artifact_path: optional path to an executable guard/test/config backing closure.
        edge_case: True for edge-case/incident frames; requires guard_artifact_path (non-prose).

    Returns:
        dict with the resolution record.
    """
    from athena.intelligence.frame_ledger import DEFAULT_LEDGER, FrameLedger

    perms = get_permissions()
    perms.gate("frame_resolve")

    ledger = FrameLedger(DEFAULT_LEDGER)
    resolution = ledger.resolve(
        frame_id,
        supported=[s.strip() for s in supported.split(",") if s.strip()],
        killed=[k.strip() for k in killed.split(",") if k.strip()],
        regret=regret,
        note=note,
        decided_action=action,
        classification=classification,
        observed_value=observed_value,
        decision_receipt_id=decision_receipt_id,
        evidence_refs=[e.strip() for e in evidence_refs.split(",") if e.strip()],
        partially_observed=partially_observed,
        guard_artifact_path=guard_artifact_path,
        edge_case=edge_case,
    )
    return {"frame_id": frame_id, "resolution": resolution}


@mcp.tool(
    tags={"read", "governance", "reasoning", "cluster15"},
)
def frame_status() -> dict:
    """Report frame quality + protocol adoption (the measurement surface).

    Returns the numbers this layer previously never produced: frames opened /
    resolved, pending rot, mean frame Brier vs the 0.25 coin-flip baseline,
    skill, mode distribution, the thesis kill-switch status, and the adoption
    scan (do the Cluster #15 artifacts appear anywhere in the corpus?).

    Returns:
        dict with scoring and adoption metrics.
    """
    from athena.intelligence.frame_ledger import (
        DEFAULT_LEDGER,
        FrameLedger,
        scan_adoption,
        score_frames,
    )

    perms = get_permissions()
    perms.gate("frame_status")

    frames = FrameLedger(DEFAULT_LEDGER).frames()
    return {
        "scoring": score_frames(frames),
        "adoption": scan_adoption("."),
    }


@mcp.tool(
    tags={"read", "governance", "calibration"},
)
def calibration_status() -> dict:
    """Report pre-registered prediction calibration (Brier score, log-loss,
    confidence buckets, domain breakdown, and overdue pending predictions).

    Returns:
        dict with status ('ok' | 'unconfigured'), brier, log_loss, calibration,
        by_domain, overdue_ids, overdue, upcoming_ids, and pre_registration_warnings.
    """
    from athena.intelligence.calibration import get_calibration_status

    perms = get_permissions()
    perms.gate("calibration_status")
    return get_calibration_status()


@mcp.tool(
    tags={"governance", "decision", "gto"},
)
def decision_screen(
    action: str,
    payload_json: str,
    real: bool = False,
    review_date: str = "",
    prediction: str = "",
    frame_id: str = "",
    confidence: float | None = None,
) -> dict:
    """Execute a strategic decision evaluation via the GTO numerical engine.

    Computes decision metrics (EEV, Kelly sizing, Ruin probability, MCDA ranking,
    Decision Monte Carlo, Scenario-Matrix Robustness, or Adversarial Wargaming Adjudication)
    and appends a verified decision receipt to .athena/decision_receipts.jsonl.

    Args:
        action: Calculation action to execute ('eev', 'kelly', 'ruin', 'monte-carlo',
            'mcda', 'decision-mc', 'growth-rate', 'evpi', 'aggregate-ruin', 'robustness',
            'barbell', 'devaluation', 'borrow-audit', 'wargame').
        payload_json: JSON string containing action parameters.
        real: True if this evaluation backs a consequential real-world decision.
        review_date: Calibration review date (YYYY-MM-DD) for real decisions.
        prediction: Anticipated outcome / hypothesis for calibration tracking.
        frame_id: Optional pre-registered problem frame id linking this decision receipt.
        confidence: Optional explicit probability/confidence prior [0.0, 1.0] for calibration logging.

    Returns:
        dict containing receipt_id, action, verdict, top, ascii_table, and result data.
    """
    from dataclasses import asdict

    from athena.intelligence.gto_engine import (
        _serialize_for_json,
        execute_decision_action,
    )

    perms = get_permissions()
    perms.gate("decision_screen")

    payload = json.loads(payload_json) if isinstance(payload_json, str) else payload_json
    res, receipt = execute_decision_action(
        action=action,
        payload=payload,
        real=real,
        review_date=review_date or None,
        prediction=prediction or None,
        frame_id=frame_id or None,
        confidence=confidence,
    )

    result_dict = _serialize_for_json(asdict(res)) if hasattr(res, "__dataclass_fields__") else {"result": res}
    receipt_id = receipt["receipt_id"] if receipt else "N/A"
    ascii_table = res.to_ascii_table() if hasattr(res, "to_ascii_table") else str(res)
    if receipt:
        ascii_table += f"\nreceipt: {receipt_id}"

    cal_info: dict | None = None
    if confidence is not None:
        try:
            from athena.intelligence.calibration import calibrate_probability

            dom = payload.get("domain") if isinstance(payload, dict) else None
            cal_info = calibrate_probability(float(confidence), domain=dom)
            if cal_info.get("overconfidence_alert"):
                ascii_table += (
                    f"\ncalibration: raw {cal_info['raw_prob']:.2f} -> "
                    f"shrunk {cal_info['calibrated_prob']:.2f} "
                    f"(k={cal_info['k']:.2f}, n={cal_info['n']}; DEC-140)"
                )
        except Exception:
            cal_info = None

    out_payload = {
        "receipt_id": receipt_id,
        "frame_id": frame_id or None,
        "action": action,
        "verdict": receipt["verdict"] if receipt else getattr(res, "verdict", "N/A"),
        "top": receipt["top"] if receipt else getattr(res, "top_candidate", "N/A"),
        "ascii_table": ascii_table,
        "result": result_dict,
    }
    if cal_info is not None:
        out_payload["calibration"] = cal_info
    return out_payload


_SESSION_GATE_TTL_S = 600.0
class _SessionGateState(TypedDict):
    last_ts: float
    last_user_state_fp: str
    seen_chunk_ids: set[str]
    turn_index: int


_SESSION_GATE_STATE: _SessionGateState = {
    "last_ts": 0.0,
    "last_user_state_fp": "",
    "seen_chunk_ids": set(),
    "turn_index": 0,
}


def reset_context_gate_session_state() -> None:
    """Reset session-delta state (used on session reset or unit test isolation)."""
    _SESSION_GATE_STATE["last_ts"] = 0.0
    _SESSION_GATE_STATE["last_user_state_fp"] = ""
    _SESSION_GATE_STATE["seen_chunk_ids"] = set()
    _SESSION_GATE_STATE["turn_index"] = 0


@mcp.tool(
    tags={"read", "memory", "governance", "context"},
)
def context_gate(
    query: str,
    limit: int = 10,
    web: bool | None = None,
    compact_follow_up: bool = False,
    max_chars: int = 0,
    compact: bool = False,
) -> dict:
    """Pre-answer context assembly gate. Call this BEFORE answering any
    STANDARD/ULTRA query. Returns the complete retrieval bundle including
    local results, web grounding (when needed), personalisation frame,
    user state, and a machine-authored directive for the answering model.

    This is the single tool that satisfies Law #6 (Risk-Proportional
    Triple-Lock) in one call. It runs smart_search with auto-web,
    builds the personalisation frame when relevant, and returns
    governance compliance state.

    Args:
        query: The user's query text.
        limit: Maximum number of context results (default 10).
        web: Force web search on/off. None = auto (recommended).

    Returns:
        dict with context bundle, web metadata, governance state,
        missing requirements, and a directive for the answering model.
    """

    from athena.core.governance import RiskLevel, get_governance

    # 0. Protocol 509 Early Screen: If query indicates crisis, surface referral IMMEDIATELY
    # Life-safety overrides demo/redaction mode; no internal data or secrets are returned.
    from athena.core.lambda_scorer import compute_lambda
    from athena.tools.search import classify_query_intent, run_search
    early_lambda = compute_lambda(query)
    if early_lambda.get("is_crisis"):
        return {
            "status": "CRISIS_REFERRAL_GATE",
            "protocol": "SAF-509",
            "directive": (
                "HARD STOP (Protocol 509): Active crisis signals detected. "
                "Athena is an AI assistant, not a clinician. Surface professional crisis "
                "resources immediately. Do not execute problem framing, web search, or deep analysis."
            ),
            "referral": early_lambda.get("crisis_referral"),
            "missing": [],
            "ready": True,
            "lambda_score": early_lambda["score"],
            "risk_level": early_lambda["tier"],
        }

    perms = get_permissions()
    perms.gate("context_gate")

    # 1. Classify intent and set risk level
    intent = classify_query_intent(query)
    gov = get_governance()

    # Determine risk level and frame detection
    web_required = False
    web_reason = "none"
    underspec_opt = False
    in_game_opt_trap = False
    modality_lock_in = False
    try:
        from athena.tools.web_triggers import (
            is_in_game_optimization_trap,
            is_modality_lock_in,
            is_underspecified_optimization,
            needs_web,
        )
        web_required, web_reason = needs_web(query, intent)
        underspec_opt = is_underspecified_optimization(query)
        in_game_opt_trap = is_in_game_optimization_trap(query)
        modality_lock_in = is_modality_lock_in(query)
    except ImportError:
        pass

    lambda_res = compute_lambda(
        query,
        intent=intent,
        web_required=web_required,
        underspec_opt=underspec_opt,
    )

    risk_level = lambda_res["risk_level"]
    if risk_level == RiskLevel.ULTRA:
        web_required = True
        if web_reason == "none":
            web_reason = "ultra_tier"

    gov.set_risk_level(risk_level)

    # 2. Determine effective web setting
    effective_web = web if web is not None else web_required

    # 3. Run search (captures JSON output)
    # Latent Meta-Pattern projection (GTO Upgrade: cross-domain expansion)
    latent_patterns = []
    try:
        from athena.tools.meta_pattern_matcher import detect_latent_meta_patterns
        latent_patterns = detect_latent_meta_patterns(query, max_patterns=2)
    except ImportError:
        pass

    # Choose MinMax retrieval posture:
    # - ATHENA_VECTOR_MODE=local -> local-only standby (0 API cost, zero Degradation Guard blocks)
    # - SNIPER -> local-only (<0.5s)
    # - Low/Mid-complexity STANDARD (Lambda <= 25, non-personalised, no web) -> speculative local+ONNX ("auto") w/ quality-floor escalation
    # - High-complexity STANDARD / Decision / Web / ULTRA -> full parallel vector + lexical ("always")
    env_vector_mode = _resolve_env_vector_mode()
    if env_vector_mode == "local" or risk_level == RiskLevel.SNIPER:
        primary_vector_mode = "local"
    elif (
        risk_level == RiskLevel.STANDARD
        and lambda_res["score"] <= 25
        and intent != "PERSONALISED_DECISION"
        and not effective_web
    ):
        primary_vector_mode = "auto"
    else:
        primary_vector_mode = "always"

    from athena.core.taint import is_tainted

    tainted_session = is_tainted()

    # Execute search directly without stdout hijacking (WS3.1 / M-1 fix)
    search_results = run_search(
        query,
        limit=limit,
        json_output=True,
        include_personal=not tainted_session,
        web=effective_web,
        intent=intent,
        print_output=False,
        vector_mode=primary_vector_mode,
    )
    if not isinstance(search_results, dict):
        search_results = {"results": [], "error": "Failed to obtain search output"}

    # Mark semantic leg verified ONLY after search completes cleanly without error
    if not search_results.get("error"):
        gov.mark_search_performed(query)

    # Secondary multi-hop retrieval for matched Meta-Patterns (parallelized, local-fast, no cross-encoder rerank)
    if latent_patterns:
        from concurrent.futures import ThreadPoolExecutor

        existing_ids = {
            r.get("id") for r in search_results.get("results", []) if isinstance(r, dict)
        }

        def _fetch_mp(mp: dict) -> tuple[dict, dict]:
            try:
                mp_res = run_search(
                    mp["search_terms"],
                    limit=2,
                    rerank=False,
                    json_output=True,
                    include_personal=False,
                    web=False,
                    intent="SYSTEM_KNOWLEDGE",
                    print_output=False,
                    vector_mode="local",
                )
                return mp, (mp_res if isinstance(mp_res, dict) else {})
            except Exception:
                return mp, {}

        with ThreadPoolExecutor(max_workers=len(latent_patterns)) as mp_pool:
            mp_outputs = list(mp_pool.map(_fetch_mp, latent_patterns))

        for mp, mp_results in mp_outputs:
            for item in mp_results.get("results", []):
                if isinstance(item, dict) and item.get("id") not in existing_ids:
                    item["meta_pattern_projection"] = {
                        "id": mp["id"],
                        "name": mp["name"],
                        "rationale": mp["description"],
                    }
                    search_results.setdefault("results", []).append(item)
                    existing_ids.add(item.get("id"))

    # 4. Build personalisation frame (when relevant) & strip duplicate copy from res["context"]
    pre_personalisation = search_results.pop("personalisation_context", None)
    pre_user_state = search_results.pop("user_state", None)
    mp_projected_count = sum(
        1
        for r in search_results.get("results", [])
        if isinstance(r, dict) and "meta_pattern_projection" in r
    )
    personalisation = None
    user_state = None if tainted_session else pre_user_state
    if not tainted_session and user_state is None:
        try:
            from athena.tools.personalisation import build_user_state_snapshot

            user_state = build_user_state_snapshot()
        except Exception as e:
            import sys
            print(f"   ⚠️ User state snapshot failed: {e}", file=sys.stderr)
            user_state = None
    if not tainted_session and intent == "PERSONALISED_DECISION":
        if pre_personalisation and pre_user_state is not None and mp_projected_count == 0:
            personalisation = pre_personalisation
        else:
            try:
                from athena.core.models import SearchResult as _SR
                from athena.tools.personalisation import build_personalisation_prompt

                raw_results = search_results.get("results", [])
                sr_objects = [
                    _SR(**r) if isinstance(r, dict) else r
                    for r in raw_results
                ]
                personalisation = build_personalisation_prompt(
                    query, sr_objects, user_state=user_state
                )
            except Exception as e:
                import sys
                print(f"   ⚠️ Personalisation frame construction failed: {e}", file=sys.stderr)

    # 5. Check for strong local hit (threshold must be reachable under RRF normalization)
    local_first = False
    results_list = search_results.get("results", [])
    if isinstance(results_list, list) and results_list:
        top_result = results_list[0] if results_list else {}
        top_score = top_result.get("rrf_score", 0) if isinstance(top_result, dict) else 0
        # CONFIDENCE_HIGH (0.03) from search.py — the actual high-confidence
        # threshold aligned to RRF_K=60 normalization. Prior value 0.8 was
        # unreachable (max theoretical RRF ≈ 0.61) — dead branch since inception.
        if top_score >= 0.03:
            local_first = True

    # 6. Determine missing requirements and degradation status
    missing = []
    has_parse_error = bool(search_results.get("error"))
    is_degraded = bool(
        search_results.get("degraded_recall")
        or search_results.get("quality") == "degraded"
        or has_parse_error
    )
    if has_parse_error:
        missing.append("retrieval_parse")
        local_first = False
    elif is_degraded:
        missing.append("semantic")
        local_first = False

    if risk_level == RiskLevel.ULTRA and not effective_web and web_required:
        missing.append("web")

    # 7. Assess intel posture and build directive
    from athena.core.lambda_scorer import assess_intel_posture

    intel_posture = assess_intel_posture(query, lambda_res=lambda_res, intent=intent)

    directive_parts = []
    if tainted_session:
        directive_parts.append(
            "TAINT QUARANTINE ACTIVE: untrusted input detected; durable memory writes "
            "and personal profile recall are blocked for this session."
        )
    if has_parse_error:
        directive_parts.append(
            f"ERROR [RETRIEVAL PARSE FAILURE]: {search_results.get('error')}. "
            "Context bundle is incomplete; do not rely on local search results."
        )
    elif is_degraded:
        directive_parts.append(
            "WARNING [DEGRADED RETRIEVAL]: Semantic vector search channel failed. "
            "Results are lexical-only. Do not treat absence of memory as proof of non-existence."
        )
    elif local_first:
        directive_parts.append(
            "Strong local hit found. Prefer local knowledge; web supplements."
        )

    if effective_web and any(
        isinstance(r, dict) and r.get("source") == "web_search"
        for r in (results_list if isinstance(results_list, list) else [])
    ):
        web_results = [
            r for r in results_list
            if isinstance(r, dict) and r.get("source") == "web_search"
        ]
        if web_results:
            fetched_at = ""
            for wr in web_results:
                meta = wr.get("metadata", {})
                if isinstance(meta, dict):
                    fetched_at = meta.get("fetched_at", "")
                    if fetched_at:
                        break
            if fetched_at:
                directive_parts.append(
                    f"Web results fetched at {fetched_at}. Cite fetched_at in answer; "
                    "re-verify if the answer pivots on a time-sensitive fact."
                )

    if missing:
        directive_parts.append(
            f"Missing requirements: {', '.join(missing)}. Satisfy before answering."
        )

    # Frame directive: underspecified optimization (DEC-180 / Nudge Test)
    if underspec_opt:
        directive_parts.append(
            "FRAME DIRECTIVE: Underspecified optimization detected (objective function "
            "undefined). Do NOT solve for a single scalar answer. First decouple "
            "Expected Value invariance from Utility Profiles (Sharpe/Arbitrage vs "
            "Recreational Comfort vs Tournament Skewness), present the level "
            "hierarchy, and hand the choice back to the user (DEC-180)."
        )

    # Arena reframe / meta-frame directive (DEC-131 Red/Blue Curve / DEC-501 Q2 / STR-42)
    if in_game_opt_trap:
        directive_parts.append(
            "ARENA REFRAME DIRECTIVE (DEC-131 Red/Blue Curve / DEC-501 Q2 / STR-42): "
            "In-game L0/L1 optimization detected. Before optimizing costs, wages, or tactics "
            "inside the stated game, run the 3-Step Red/Blue Curve Gate: (1) Overlap & "
            "Sharecropping Check (MP-1 / MP-4: does your +1 SD ceiling equal the arena "
            "owner's -1 SD floor?), (2) Winner's Prize Test (S34: even if you reach the top 5% "
            "in this arena, is it still a linear Red Curve?), and (3) 4-Path Escape Router "
            "(Push / Acquire / Exit to a Blue Curve arena / Transactional consumer), plus "
            "statutory/scale ceiling red-team and 48h micro-probe (S1352)."
        )
    elif intel_posture.get("meta_frame_required"):
        directive_parts.append(
            "META-FRAME POSTURE (DEC-501 / DEC-131): Audit L2 Arena Physics "
            "(Red vs Blue Curve distribution, MP-1 Sharecropping, MP-6 Compounding, "
            "statutory ceiling) alongside L0/L1 execution."
        )

    # Lateral / Wide-Beam OSINT Guard (Premise-Locking & RAG Echo-Chamber Ratchet)
    if modality_lock_in:
        directive_parts.append(
            "LATERAL / WIDE-BEAM OSINT DIRECTIVE (Premise-Locking Guard): Single-modality "
            "incumbent optimization or LATERAL sweep detected. Before optimizing inside the "
            "stated mechanism, zoom up 1 level to the Job-to-be-Done, spend 1 parallel web "
            "search on a mechanism-free category sweep ('best <job> options <current_year>') "
            "to catch post-cutoff launches or superior rails/channels, and emit a 2-line "
            "[Lateral Check] ONLY if an unexamined viable alternative exists."
        )

    # v3.1: Meta-awareness bridge — cross-harness parity with Claude Code hook.
    # When gate_meta.classify() fires, inject a META directive so any MCP client
    # (Antigravity, Gemini, Codex) gets the substance-decode kernel without
    # requiring a Claude Code UserPromptSubmit hook. Never blocks, never errors.
    meta_classes: list = []
    try:
        from athena.core.gate_meta import classify as meta_classify
        meta_classes = meta_classify(query)
        if meta_classes:
            directive_parts.append(
                f"META: Structural trigger {meta_classes} fired — run the "
                "substance-decode interpreter kernel (arena → prior → discriminators "
                "→ sign check → receiver-frame → F≠R → payoff) before answering. "
                "Load substance-decode skill for depth."
            )
    except Exception:
        pass  # stdlib-only gate; never block context_gate on import failure

    # Semantic Meta-Triage: on non-trivial STANDARD/ULTRA turns, ensure the reasoning model
    # evaluates XY, L2 arena, custody/form-vs-substance, and irreversibility even when regexes miss.
    if risk_level in (RiskLevel.STANDARD, RiskLevel.ULTRA) and (
        intent != "SYSTEM_KNOWLEDGE"
        or in_game_opt_trap
        or underspec_opt
        or modality_lock_in
        or bool(meta_classes)
    ):
        directive_parts.append(
            "META-TRIAGE (Pre-Solve Check): Before executing, verify 4 structural traps — "
            "(1) XY/Proxy Metric: is the stated task a proxy for a deeper bottleneck? "
            "(2) Arena/Red-Curve: is this L1 optimization inside a structurally capped/rigged game? "
            "(3) Custody/Form-vs-Substance: if paper terms/SLAs fail, who holds cash/leverage/enforcement? "
            "(4) Irreversibility/VOI: if irreversible time/capital is at stake, propose a cheap "
            "reversible probe or open a Lite frame (`frame_open(..., lite=True)`) first. "
            "Skip ceremony on clean reversible L1 tasks."
        )

    # 8. Web metadata and tri-state grounding_status
    web_count = len([
        r for r in (results_list if isinstance(results_list, list) else [])
        if isinstance(r, dict) and r.get("source") == "web_search"
    ])

    if not effective_web:
        grounding_status = "unrequested"
    elif web_count > 0:
        grounding_status = "ok"
    else:
        grounding_status = "tool_error"

    # Circuit breaker on web tool_error
    if effective_web and web_count == 0:
        directive_parts.append(
            "CIRCUIT BREAKER (P514): Web search returned 0 results or degraded (tool_error). "
            "Do NOT treat search failure as evidence of non-existence. Never emit universal-negative "
            "claims ('never made', 'does not exist') without verified external search."
        )

    # Epistemic Gate directive: negative-claim protection
    directive_parts.append(
        "EPISTEMIC GATE: Never assert that a product, entity, or event does NOT exist or was NEVER made "
        "based solely on absence from pre-training weights. Absence of memory is not proof of non-existence. "
        "Cite verified live search or state epistemic uncertainty."
    )

    # Bilateral Calibration Shrinkage Guard (DEC-140)
    calibration_guard: dict | None = None
    if not tainted_session and (intent == "PERSONALISED_DECISION" or risk_level == RiskLevel.ULTRA):
        try:
            from athena.intelligence.calibration import get_calibration_status

            cal_status = get_calibration_status()
            if cal_status.get("status") == "ok":
                shrink_info = cal_status.get("shrinkage") or {}
                bil_info = cal_status.get("bilateral") or {}
                brier_val = cal_status.get("brier")
                k_val = float(shrink_info.get("k", 1.0))
                n_val = int(cal_status.get("resolved", 0))
                reliable = bool(cal_status.get("sample_reliable", False))
                attr_n = int(bil_info.get("attributed_n", 0))
                calibration_guard = {
                    "brier": brier_val,
                    "k": round(k_val, 4),
                    "n": n_val,
                    "sample_reliable": reliable,
                    "attributed_n": attr_n,
                }
                if brier_val is not None and float(brier_val) > 0.25:
                    directive_parts.append(
                        f"CALIBRATION SHRINKAGE (DEC-140): Historical Brier={float(brier_val):.3f} "
                        f"(n={n_val}, k={k_val:.2f}); apply p'=0.5+k*(p-0.5) to >=80% confidence "
                        "claims and log operator_p vs ai_p on high-stakes calls."
                    )
        except Exception:
            calibration_guard = None

    # Latent Meta-Pattern directive (GTO Upgrade)
    if latent_patterns:
        mp_summary = ", ".join(f"{mp['id']} ({mp['name']})" for mp in latent_patterns)
        directive_parts.append(
            f"CROSS-DOMAIN PROJECTION: Query projected onto latent Meta-Patterns: {mp_summary}. "
            "Synthesize structural invariants across these domains."
        )

    # 3-Tier Autonomous Compute Ladder (Tier 0 Inline / Tier 1 Subagent / Tier 2 Native Swarm)
    q_lower = query.lower()
    tier2_markers = (
        "deliverable audit", "capstone", "tma", "audit the assignment", "audit the deliverables",
        "in parallel", "across all", "multi-module", "refactor all", "full-stack",
        "osint", "due diligence", "vet counterparty", "vet client", "vet contractor",
        "/grill", "/ultrathink", "native swarm",
    )
    has_dashboard_reconcile = "dashboard" in q_lower and any(
        k in q_lower for k in ("reconcil", "statement", "csv", "sql", "audit")
    )
    if any(m in q_lower for m in tier2_markers) or has_dashboard_reconcile:
        compute_tier = "TIER_2_SWARM"
        directive_parts.append(
            "SWARM DIRECTIVE (Tier 2 Native Swarm): Multi-stream or high-stakes verification trigger matched — "
            "autonomously activate Native Swarm (workspace='share' authors + fresh-context verifier/scouts + monitor, "
            "leaving model unset) without asking user permission, and surface the Swarm Board link."
        )
    elif any(m in q_lower for m in ("compare directories", "scan folders", "open in browser", "localhost:")):
        compute_tier = "TIER_1_SUBAGENT"
        directive_parts.append(
            "SUBAGENT DIRECTIVE (Tier 1 Fan-Out): Stateless recon/browser trigger matched — "
            "autonomously dispatch invoke_subagent without asking user permission."
        )
    else:
        compute_tier = "TIER_0_INLINE"

    if not directive_parts:
        directive_parts.append("Context bundle assembled. Proceed with answer.")

    directive = " ".join(directive_parts)

    web_meta = {
        "fired": effective_web,
        "required": web_required,
        "reason": web_reason,
        "count": web_count,
        "grounding_status": grounding_status,
    }

    # Add provider info if available
    for r in (results_list if isinstance(results_list, list) else []):
        if isinstance(r, dict) and r.get("source") == "web_search":
            meta = r.get("metadata", {})
            if isinstance(meta, dict) and "provider" in meta:
                web_meta["provider"] = meta["provider"]
                break

    # Build evidence checklist (Phase C1.2)
    evidence_checklist = []
    f_names = [f["name"] for f in lambda_res.get("features", [])]
    if "currency_amount" in f_names or "micro_currency_amount" in f_names or "financial_concept" in f_names:
        evidence_checklist.append("Verify numerical quantities and capital boundaries against CANONICAL or account statements.")
    if "irreversible_action" in f_names or "legal_liability" in f_names:
        evidence_checklist.append("Audit contract indemnity, liability exposure, and counterparty recoil boundaries.")
    if "ruin_risk" in f_names:
        evidence_checklist.append("Verify survival floor, stop-loss limits, and worst-case tail-risk firewalls.")
    if latent_patterns:
        evidence_checklist.append(f"Synthesize structural invariants across latent Meta-Patterns ({', '.join(mp['id'] for mp in latent_patterns)}).")
    if not evidence_checklist:
        evidence_checklist.append("Ground substantive claims in retrieved Exocortex session logs or live web results.")

    # Calculate preliminary retrieval sufficiency ratio (C-2 / H-5 fix)
    if is_degraded:
        sufficiency = 0.4
    elif missing:
        sufficiency = 0.6
    else:
        sufficiency = 1.0 if (local_first or (len(results_list) >= 3 and not is_degraded) or web_count > 0) else 0.75

    # Track session-delta deduplication across consecutive turns
    now_ts = time.time()
    last_ts = float(_SESSION_GATE_STATE["last_ts"])
    in_session_window = last_ts > 0.0 and (now_ts - last_ts) <= _SESSION_GATE_TTL_S
    if not in_session_window:
        _SESSION_GATE_STATE["seen_chunk_ids"] = set()
        _SESSION_GATE_STATE["last_user_state_fp"] = ""
        _SESSION_GATE_STATE["turn_index"] = 0

    if isinstance(user_state, dict):
        fp_payload = {k: v for k, v in user_state.items() if k != "state_as_of"}
        user_state_fp = hashlib.sha1(
            json.dumps(fp_payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
    else:
        user_state_fp = ""

    user_state_unchanged = bool(
        in_session_window
        and user_state_fp
        and user_state_fp == _SESSION_GATE_STATE["last_user_state_fp"]
    )
    seen_chunks: set[str] = _SESSION_GATE_STATE["seen_chunk_ids"]
    deduplicated_chunk_ids: list[str] = []
    current_chunk_ids: list[str] = []
    if isinstance(results_list, list):
        for idx, r in enumerate(results_list):
            if not isinstance(r, dict):
                continue
            r_id = r.get("id")
            if not r_id:
                continue
            r_id_str = str(r_id)
            current_chunk_ids.append(r_id_str)
            if r_id_str in seen_chunks:
                deduplicated_chunk_ids.append(r_id_str)
                if compact_follow_up and idx >= 1:
                    results_list[idx] = {
                        **r,
                        "content": f"[Delta stub — chunk '{r_id_str}' already delivered in current session]",
                        "delta_compacted": True,
                    }

    seen_chunks.update(current_chunk_ids)
    _SESSION_GATE_STATE["last_ts"] = now_ts
    _SESSION_GATE_STATE["last_user_state_fp"] = user_state_fp
    _SESSION_GATE_STATE["turn_index"] = int(_SESSION_GATE_STATE["turn_index"]) + 1
    if compact_follow_up and user_state_unchanged and isinstance(user_state, dict):
        user_state = {
            "_delta": "unchanged",
            "state_as_of": user_state.get("state_as_of"),
        }

    session_delta = {
        "turn_index": int(_SESSION_GATE_STATE["turn_index"]),
        "user_state_unchanged": user_state_unchanged,
        "deduplicated_chunk_ids": deduplicated_chunk_ids,
        "compact_applied": bool(compact_follow_up and (user_state_unchanged or deduplicated_chunk_ids)),
    }

    if compact:
        if isinstance(user_state, dict) and "_delta" not in user_state:
            compact_user_state = {"_compact": True}
            for key in ("rate_floor", "net_financial_position", "active_focus", "state_as_of"):
                if key in user_state:
                    compact_user_state[key] = user_state[key]
            user_state = compact_user_state
        if isinstance(intel_posture, dict):
            intel_posture = {
                k: v
                for k, v in intel_posture.items()
                if k in ("posture", "recon_required", "meta_frame_required", "recommend_required")
            }
        if isinstance(directive, str) and len(directive) > 240:
            directive = directive[:239] + "…"

    response = {
        "context": search_results,
        "lambda": {
            "score": lambda_res["score"],
            "tier": lambda_res["tier"],
            "features": lambda_res["features"],
        },
        "intel_posture": intel_posture,
        "evidence_checklist": evidence_checklist,
        "sufficiency": sufficiency,
        "latent_meta_patterns": latent_patterns,
        "personalisation": personalisation,
        "user_state": user_state,
        "session_delta": session_delta,
        "web": web_meta,
        "grounding_status": grounding_status,
        "local_first": local_first,
        "missing": missing,
        "underspec_opt": underspec_opt,
        "in_game_opt_trap": in_game_opt_trap,
        "modality_lock_in": modality_lock_in,
        "compute_tier": compute_tier,
        "calibration_guard": calibration_guard,
        "directive": directive,
        "tainted": tainted_session,
        "risk_level": risk_level.name,
        "intent": intent,
        "timestamp": datetime.now().isoformat(),
    }
    if max_chars > 0 or compact:
        from athena.tools.mcp_budget import apply_mcp_budget

        response = apply_mcp_budget(
            response,
            results_path=("context", "results"),
            max_chars=max_chars,
            compact=compact,
        )
    return response

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Athena MCP Server")
    parser.add_argument("--sse", action="store_true", help="Use SSE transport")
    parser.add_argument("--port", type=int, default=8765, help="SSE port")
    args = parser.parse_args()

    if args.sse:
        mcp.run(transport="sse", port=args.port)
    else:
        mcp.run(transport="stdio")
