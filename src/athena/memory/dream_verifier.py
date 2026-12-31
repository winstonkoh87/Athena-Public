"""
athena.memory.dream_verifier
============================

Deterministic (0 LLM tokens) transcript verifier and safe pruning driver
for `/dream` consolidation over `.athena/memory/SYSTEM_LEARNINGS.md`.

Verdicts:
- PRUNE_EXPIRED: non-pinned learning whose `expires_at` timestamp has passed.
- UNVERIFIED_CLAIM: completion/success claim contradicted by unresolved failure
  signals in its corresponding session log (prevents Pokémon-Red false memories).
- ALREADY_CODIFIED: substantive token overlap (>= 70% on >= 4 tokens) already
  present in `.context/CANONICAL.md`.
- READY_TO_GRADUATE: corresponding session log found with no unresolved failure.
- NEEDS_REVIEW: no corresponding session log on disk to verify against.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from athena.core import config
from athena.core.taint import is_tainted
from athena.memory.learnings import (
    _STORE_CACHE,
    _advisory_file_lock,
    _parse_system_row,
    _to_utc_now,
    atomic_write_text,
    check_extraction_hygiene,
    compact_learnings_stores,
    get_learnings_stats,
    is_expired,
    load_raw_system_learnings,
    load_system_learnings,
    normalize_learning_text,
)

_OPTIMISTIC_CLAIM_RE = re.compile(
    r"\b(?:fixed|resolved|shipped|passing|passed|verified|green|eliminated|cured|completed)\b",
    re.IGNORECASE,
)
_CONTRADICTION_SIGNAL_RE = re.compile(
    r"\b(?:FAILED|AssertionError|Traceback|reverted|rolled back|exit code [1-9]|BLOCKED|broken|rejected)\b",
    re.IGNORECASE,
)
_RECOVERY_SIGNAL_RE = re.compile(
    r"\b(?:all passed|0 failed|tests? green|fixed after|resolved after|passing now)\b",
    re.IGNORECASE,
)
_WORD_RE = re.compile(r"[a-z0-9]{3,}")
_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "are",
        "was",
        "were",
        "have",
        "has",
        "had",
        "not",
        "use",
        "using",
        "when",
        "into",
        "over",
        "only",
        "all",
        "per",
        "via",
    }
)

VERDICT_ORDER = (
    "PRUNE_EXPIRED",
    "UNVERIFIED_CLAIM",
    "ALREADY_CODIFIED",
    "READY_TO_GRADUATE",
    "NEEDS_REVIEW",
)


def _tokenize_substantive(text: str) -> set[str]:
    return {tok for tok in _WORD_RE.findall((text or "").lower()) if tok not in _STOPWORDS}


def _build_canonical_windows(canonical_path: Path) -> tuple[list[tuple[int, set[str]]], list[tuple[int, set[str]]]]:
    if not canonical_path.exists():
        return [], []
    lines = canonical_path.read_text(encoding="utf-8", errors="replace").splitlines()
    line_tokens = [_tokenize_substantive(line) for line in lines]
    single_lines: list[tuple[int, set[str]]] = []
    multi_windows: list[tuple[int, set[str]]] = []
    for idx, toks in enumerate(line_tokens):
        line_num = idx + 1
        if toks:
            single_lines.append((line_num, toks))
        # Rolling 3-line window catches rules split across wrapped bullets/tables
        if idx + 1 < len(line_tokens):
            merged = set(toks) | line_tokens[idx + 1]
            if idx + 2 < len(line_tokens):
                merged |= line_tokens[idx + 2]
            if merged:
                multi_windows.append((line_num, merged))
    return single_lines, multi_windows


def _find_doc_match(
    learning_text: str,
    windows: tuple[list[tuple[int, set[str]]], list[tuple[int, set[str]]]],
    doc_label: str = "CANONICAL.md",
) -> str | None:
    tokens = _tokenize_substantive(learning_text)
    single_lines, multi_windows = windows
    if len(tokens) < 4 or (not single_lines and not multi_windows):
        return None
    for candidate_list in (single_lines, multi_windows):
        best_line: int | None = None
        best_ratio = 0.0
        for line_num, win_tokens in candidate_list:
            ratio = len(tokens & win_tokens) / len(tokens)
            if ratio >= 0.70 and ratio > best_ratio:
                best_ratio = ratio
                best_line = line_num
        if best_line is not None:
            return f"{doc_label}#L{best_line}"
    return None


def _find_canonical_match(
    learning_text: str,
    windows: tuple[list[tuple[int, set[str]]], list[tuple[int, set[str]]]],
) -> str | None:
    return _find_doc_match(learning_text, windows, doc_label="CANONICAL.md")


def _index_session_logs(logs_dir: Path) -> dict[str, Path]:
    index: dict[str, Path] = {}
    if not logs_dir.exists():
        return index
    for candidate_dir in (logs_dir, logs_dir / "archive"):
        if not candidate_dir.is_dir():
            continue
        for entry in candidate_dir.iterdir():
            if entry.is_file() and entry.suffix == ".md":
                index.setdefault(entry.stem, entry)
    return index


def _resolve_session_log(session_id: str, logs_dir: Path, log_index: dict[str, Path]) -> Path | None:
    sid = (session_id or "").strip()
    if not sid or sid == "unknown":
        return None
    direct = logs_dir / f"{sid}.md"
    if direct.is_file():
        return direct
    archived = logs_dir / "archive" / f"{sid}.md"
    if archived.is_file():
        return archived
    if sid in log_index:
        return log_index[sid]
    suffix = f"-{sid}"
    for stem, path in log_index.items():
        if stem.endswith(suffix):
            return path
    return None


def _find_unresolved_contradictions(log_path: Path) -> list[str]:
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    contradiction_lines: list[int] = []
    last_recovery_line = 0
    for idx, line in enumerate(lines, 1):
        if _CONTRADICTION_SIGNAL_RE.search(line):
            contradiction_lines.append(idx)
        if _RECOVERY_SIGNAL_RE.search(line):
            last_recovery_line = idx

    unresolved = [ln for ln in contradiction_lines if ln > last_recovery_line]
    if not unresolved:
        return []
    return [f"{log_path.name}#L{ln}" for ln in unresolved[:3]]


def verify_pending_learnings(
    *,
    project_root: Path | None = None,
    system_path: Path | None = None,
    user_path: Path | None = None,
    session_logs_dir: Path | None = None,
    canonical_path: Path | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Deterministically verify pending SYSTEM_LEARNINGS.md rows at zero LLM token cost."""
    root = Path(project_root) if project_root is not None else None
    sys_file = (
        system_path
        if system_path is not None
        else ((root / ".athena" / "memory" / "SYSTEM_LEARNINGS.md") if root else config.SYSTEM_LEARNINGS_FILE)
    )
    usr_file = (
        user_path
        if user_path is not None
        else ((root / ".athena" / "memory" / "USER_PROFILE.yaml") if root else config.USER_PROFILE_FILE)
    )
    logs_dir = (
        session_logs_dir
        if session_logs_dir is not None
        else ((root / ".context" / "memories" / "session_logs") if root else config.SESSIONS_DIR)
    )
    canon_file = (
        canonical_path
        if canonical_path is not None
        else ((root / ".context" / "CANONICAL.md") if root else config.CANONICAL_PATH)
    )
    agents_file = (root / "AGENTS.md") if root else (config.PROJECT_ROOT / "AGENTS.md")

    now_utc = _to_utc_now(now)
    raw_rows = load_raw_system_learnings(sys_file)
    deduped_rows = load_system_learnings(sys_file)
    duplicate_count = max(0, len(raw_rows) - len(deduped_rows))
    stats = get_learnings_stats(user_path=usr_file, system_path=sys_file, now=now_utc)

    canonical_windows = _build_canonical_windows(canon_file)
    agents_windows = _build_canonical_windows(agents_file)
    log_index = _index_session_logs(logs_dir)

    counts: dict[str, int] = dict.fromkeys(VERDICT_ORDER, 0)
    by_verdict: dict[str, list[dict[str, Any]]] = {verdict: [] for verdict in VERDICT_ORDER}
    items: list[dict[str, Any]] = []

    for row in deduped_rows:
        if row.get("integrated"):
            continue

        learning_text = str(row.get("learning") or "")
        pinned = bool(row.get("pinned"))
        expires_at = row.get("expires_at")
        log_path = _resolve_session_log(str(row.get("session") or ""), logs_dir, log_index)

        evidence_lines: list[str] = []
        canonical_line: str | None = None

        if not pinned and is_expired(expires_at, now_utc):
            verdict = "PRUNE_EXPIRED"
        else:
            if _OPTIMISTIC_CLAIM_RE.search(learning_text) and log_path is not None:
                evidence_lines = _find_unresolved_contradictions(log_path)
            if evidence_lines:
                verdict = "UNVERIFIED_CLAIM"
            else:
                canonical_line = _find_doc_match(learning_text, canonical_windows, "CANONICAL.md")
                if canonical_line is None:
                    canonical_line = _find_doc_match(learning_text, agents_windows, "AGENTS.md")
                if canonical_line is not None:
                    verdict = "ALREADY_CODIFIED"
                elif log_path is not None:
                    verdict = "READY_TO_GRADUATE"
                else:
                    verdict = "NEEDS_REVIEW"

        item: dict[str, Any] = {
            "date": row.get("date", ""),
            "session": row.get("session", ""),
            "line_num": row.get("line_num", 0),
            "learning": learning_text,
            "pinned": pinned,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "verdict": verdict,
            "evidence_lines": evidence_lines,
            "canonical_line": canonical_line,
            "session_log": log_path.name if log_path is not None else None,
            "hygiene_warnings": check_extraction_hygiene(learning_text),
        }
        counts[verdict] += 1
        by_verdict[verdict].append(item)
        items.append(item)

    return {
        "counts": counts,
        "duplicate_count": duplicate_count,
        "total_pending": len(items),
        "stats": stats,
        "items": items,
        "by_verdict": by_verdict,
    }


def apply_safe_dream_pruning(
    *,
    project_root: Path | None = None,
    system_path: Path | None = None,
    user_path: Path | None = None,
    dry_run: bool = True,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Deterministically deduplicate stores and prune non-pinned expired entries only."""
    root = Path(project_root) if project_root is not None else None
    sys_file = (
        system_path
        if system_path is not None
        else ((root / ".athena" / "memory" / "SYSTEM_LEARNINGS.md") if root else config.SYSTEM_LEARNINGS_FILE)
    )
    usr_file = (
        user_path
        if user_path is not None
        else ((root / ".athena" / "memory" / "USER_PROFILE.yaml") if root else config.USER_PROFILE_FILE)
    )
    return compact_learnings_stores(
        user_path=usr_file,
        system_path=sys_file,
        dry_run=dry_run,
        prune_expired=True,
        now=now,
    )


_ARCHIVE_HEADER = [
    "# System Learnings Archive",
    "",
    "> Lossless cold storage for pending learnings consolidated via `/dream`.",
    "> Active learnings remain in `.athena/memory/SYSTEM_LEARNINGS.md`.",
    "",
    "| Date | Session | Learning | Integrated |",
    "|------|---------|----------|------------|",
]


def _read_dream_state(state_file: Path) -> dict[str, Any]:
    if not state_file.is_file():
        return {}
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _parse_iso_datetime(raw: Any) -> datetime | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=_to_utc_now().tzinfo)


def _row_age_days(date_str: str, ref_date: date) -> int:
    try:
        parsed = date.fromisoformat(str(date_str or "").strip())
    except ValueError:
        return 0
    return max(0, (ref_date - parsed).days)


def _split_system_table(sys_file: Path) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    if not sys_file.is_file():
        return [], [], []
    lines = sys_file.read_text(encoding="utf-8", errors="replace").splitlines()
    header_lines: list[str] = []
    rows: list[dict[str, Any]] = []
    footer_lines: list[str] = []
    seen_first_row = False
    for line_num, line in enumerate(lines, 1):
        parsed = _parse_system_row(line, line_num)
        if parsed is not None:
            seen_first_row = True
            rows.append(parsed)
        elif not seen_first_row:
            header_lines.append(line)
        else:
            footer_lines.append(line)
    while footer_lines and not footer_lines[0].strip():
        footer_lines.pop(0)
    while footer_lines and not footer_lines[-1].strip():
        footer_lines.pop()
    return header_lines, rows, footer_lines


def _append_archive_rows(archive_file: Path, rows_to_archive: list[dict[str, Any]]) -> int:
    if not rows_to_archive:
        return 0
    archive_file.parent.mkdir(parents=True, exist_ok=True)
    if archive_file.is_file():
        existing_lines = archive_file.read_text(encoding="utf-8", errors="replace").splitlines()
    else:
        existing_lines = list(_ARCHIVE_HEADER)

    existing_norms: set[str] = set()
    for idx, line in enumerate(existing_lines, 1):
        parsed = _parse_system_row(line, idx)
        if parsed and parsed.get("norm"):
            existing_norms.add(str(parsed["norm"]))

    appended = 0
    for row in rows_to_archive:
        norm = row.get("norm") or normalize_learning_text(str(row.get("learning") or ""))
        if not norm or norm in existing_norms:
            continue
        existing_norms.add(norm)
        existing_lines.append(
            f"| {row['date']} | {row['session']} | {row['learning']} | {row['status']} |"
        )
        appended += 1

    if appended or not archive_file.is_file():
        atomic_write_text(archive_file, "\n".join(existing_lines) + "\n", mode=0o600)
    return appended


def _evaluate_dream_gates(
    state_file: Path,
    *,
    pending_now: int,
    backlog_threshold: int,
    min_hours: float,
    min_sessions: int,
    now_utc: datetime,
    dry_run: bool,
) -> dict[str, Any] | None:
    state = _read_dream_state(state_file)
    sessions_since = int(state.get("sessions_since_dream") or 0) + 1
    last_dt = _parse_iso_datetime(state.get("last_dream"))
    hours_since = ((now_utc - last_dt).total_seconds() / 3600.0) if last_dt is not None else None

    should_fire = (
        hours_since is None
        or (hours_since >= min_hours and sessions_since >= min_sessions)
        or pending_now >= backlog_threshold
    )
    if should_fire:
        return None

    if not dry_run:
        next_state = {
            "last_dream": state.get("last_dream"),
            "sessions_since_dream": sessions_since,
            "lock": False,
        }
        if "last_summary" in state:
            next_state["last_summary"] = state["last_summary"]
        atomic_write_text(state_file, json.dumps(next_state, indent=2) + "\n", mode=0o600)

    return {
        "status": "skipped",
        "reason": "gates_not_met",
        "sessions_since_dream": sessions_since,
        "hours_since_last_dream": round(hours_since, 2) if hours_since is not None else None,
        "pending": pending_now,
        "written": False,
    }


def _partition_dream_rows(
    rows: list[dict[str, Any]],
    verification: dict[str, Any],
    *,
    retention_days: int,
    unverified_retention_days: int,
    max_active_pending: int,
    today_date: date,
    today_str: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    by_line: dict[int, dict[str, Any]] = {}
    by_norm: dict[str, dict[str, Any]] = {}
    for item in verification.get("items", []):
        if isinstance(item, dict):
            if item.get("line_num"):
                by_line[int(item["line_num"])] = item
            norm = normalize_learning_text(str(item.get("learning") or ""))
            if norm:
                by_norm.setdefault(norm, item)

    ready_candidates: list[tuple[int, dict[str, Any], int]] = []
    outcomes: dict[int, tuple[str, dict[str, Any]]] = {}
    counters = {
        "codified": 0,
        "archived_ready": 0,
        "archived_unverified": 0,
        "archived_unmatched": 0,
    }

    for idx, row in enumerate(rows):
        if row.get("integrated"):
            outcomes[idx] = ("keep", row)
            continue

        ver_item = by_line.get(int(row["line_num"])) or by_norm.get(str(row.get("norm") or ""))
        verdict = str((ver_item or {}).get("verdict") or "READY_TO_GRADUATE")
        canon_ref = (ver_item or {}).get("canonical_line")
        age_days = _row_age_days(str(row.get("date") or ""), today_date)

        if verdict == "ALREADY_CODIFIED" and canon_ref:
            counters["codified"] += 1
            outcomes[idx] = ("keep", {**row, "status": f"✅ {canon_ref}", "integrated": True})
        elif row.get("pinned"):
            outcomes[idx] = ("keep", row)
        elif verdict == "UNVERIFIED_CLAIM":
            if age_days > unverified_retention_days:
                counters["archived_unverified"] += 1
                outcomes[idx] = ("archive", {**row, "status": f"⚠️ Archived (unverified {today_str})"})
            else:
                outcomes[idx] = ("keep", row)
        elif verdict == "NEEDS_REVIEW":
            if age_days > unverified_retention_days:
                counters["archived_unmatched"] += 1
                outcomes[idx] = ("archive", {**row, "status": f"📦 Archived (unmatched-session {today_str})"})
            else:
                outcomes[idx] = ("keep", row)
        else:
            ready_candidates.append((idx, row, age_days))

    eligible = [(idx, row) for idx, row, age_days in ready_candidates if age_days <= retention_days]
    eligible.sort(key=lambda pair: (str(pair[1].get("date") or ""), int(pair[1].get("line_num") or 0)), reverse=True)
    keep_ready_indices = {idx for idx, _ in eligible[: max(0, max_active_pending)]}

    for idx, row, _ in ready_candidates:
        if idx in keep_ready_indices:
            outcomes[idx] = ("keep", row)
        else:
            counters["archived_ready"] += 1
            outcomes[idx] = ("archive", {**row, "status": f"📦 Archived (auto-dream {today_str})"})

    kept_rows: list[dict[str, Any]] = []
    archive_rows: list[dict[str, Any]] = []
    for idx in range(len(rows)):
        action, updated_row = outcomes[idx]
        if action == "archive":
            archive_rows.append(updated_row)
        else:
            kept_rows.append(updated_row)

    return kept_rows, archive_rows, counters


def run_auto_dream(
    *,
    project_root: Path | None = None,
    system_path: Path | None = None,
    user_path: Path | None = None,
    archive_path: Path | None = None,
    state_path: Path | None = None,
    session_logs_dir: Path | None = None,
    canonical_path: Path | None = None,
    gated: bool = False,
    dry_run: bool = False,
    retention_days: int = 7,
    unverified_retention_days: int = 14,
    max_active_pending: int = 30,
    backlog_threshold: int = 50,
    min_hours: float = 24.0,
    min_sessions: int = 5,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Deterministically consolidate, graduate codified rules, and archive stale learnings."""
    root = Path(project_root) if project_root is not None else config.PROJECT_ROOT
    sys_file = Path(system_path) if system_path is not None else (root / ".athena" / "memory" / "SYSTEM_LEARNINGS.md")
    usr_file = Path(user_path) if user_path is not None else (root / ".athena" / "memory" / "USER_PROFILE.yaml")
    arch_file = Path(archive_path) if archive_path is not None else (sys_file.parent / "SYSTEM_LEARNINGS_ARCHIVE.md")
    state_file = Path(state_path) if state_path is not None else (root / ".agent" / "temp" / "dream_state.json")
    logs_dir = (
        Path(session_logs_dir)
        if session_logs_dir is not None
        else (root / ".context" / "memories" / "session_logs")
    )
    canon_file = Path(canonical_path) if canonical_path is not None else (root / ".context" / "CANONICAL.md")

    if is_tainted(project_root=root):
        return {"status": "blocked", "reason": "tainted", "written": False}

    now_utc = _to_utc_now(now)
    today_date = now_utc.date()
    today_str = today_date.isoformat()
    state_file.parent.mkdir(parents=True, exist_ok=True)
    run_lock = state_file.parent / ".auto_dream.run.lock"

    with _advisory_file_lock(run_lock):
        pre_stats = get_learnings_stats(user_path=usr_file, system_path=sys_file, now=now_utc)
        before_pending = int(pre_stats.get("system_pending") or 0)

        if gated:
            gate_skip = _evaluate_dream_gates(
                state_file,
                pending_now=before_pending,
                backlog_threshold=backlog_threshold,
                min_hours=min_hours,
                min_sessions=min_sessions,
                now_utc=now_utc,
                dry_run=dry_run,
            )
            if gate_skip is not None:
                return gate_skip

        compact_res = compact_learnings_stores(
            user_path=usr_file,
            system_path=sys_file,
            dry_run=dry_run,
            prune_expired=True,
            now=now_utc,
        )
        sys_compact = compact_res.get("system", {})
        usr_compact = compact_res.get("user", {})

        verification = verify_pending_learnings(
            project_root=root,
            system_path=sys_file,
            user_path=usr_file,
            session_logs_dir=logs_dir,
            canonical_path=canon_file,
            now=now_utc,
        )

        header_lines, parsed_rows, footer_lines = _split_system_table(sys_file)
        kept_rows, archive_rows, counters = _partition_dream_rows(
            parsed_rows,
            verification,
            retention_days=retention_days,
            unverified_retention_days=unverified_retention_days,
            max_active_pending=max_active_pending,
            today_date=today_date,
            today_str=today_str,
        )

        appended_archive = 0
        wrote_system = False
        if not dry_run:
            appended_archive = _append_archive_rows(arch_file, archive_rows)
            if archive_rows or counters["codified"] > 0:
                out_lines = list(header_lines)
                for row in kept_rows:
                    out_lines.append(
                        f"| {row['date']} | {row['session']} | {row['learning']} | {row['status']} |"
                    )
                if footer_lines:
                    out_lines.append("")
                    out_lines.extend(footer_lines)
                atomic_write_text(sys_file, "\n".join(out_lines) + "\n", mode=0o600)
                _STORE_CACHE.clear()
                wrote_system = True

        after_pending = sum(1 for row in kept_rows if not row.get("integrated"))
        summary = {
            "before_pending": before_pending,
            "after_pending": after_pending,
            "codified": counters["codified"],
            "archived_ready": counters["archived_ready"],
            "archived_unverified": counters["archived_unverified"],
            "archived_unmatched": counters["archived_unmatched"],
            "archive_appended": appended_archive if not dry_run else len(archive_rows),
            "expired_removed": int(sys_compact.get("expired_removed") or 0) + int(usr_compact.get("expired_removed") or 0),
            "dupes_removed": int(sys_compact.get("removed") or 0) + int(usr_compact.get("removed") or 0),
        }
        if not dry_run:
            atomic_write_text(
                state_file,
                json.dumps(
                    {
                        "last_dream": now_utc.isoformat(),
                        "sessions_since_dream": 0,
                        "lock": False,
                        "last_summary": summary,
                    },
                    indent=2,
                )
                + "\n",
                mode=0o600,
            )

        return {
            "status": "dry_run" if dry_run else "applied",
            "written": (not dry_run) and (wrote_system or appended_archive > 0),
            "state_path": str(state_file),
            "archive_path": str(arch_file),
            **summary,
        }
