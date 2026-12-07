"""
athena.intelligence.calibration
===============================

Pre-registered prediction calibration engine (Brier score, log-loss, buckets,
domain breakdown, overdue detection, and pre-registration integrity audit).

Stdlib only. ASCII output only (no LaTeX delimiters).
"""

from __future__ import annotations

import math
import os
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from athena.core.config import PROJECT_ROOT

__all__ = [
    "MIN_RELIABLE_N",
    "get_calibration_ledger_path",
    "parse_ledger",
    "validate_pre_registration",
    "fit_linear_shrinkage",
    "apply_shrinkage",
    "calibrate_probability",
    "compute_scores",
    "compute_bilateral_scores",
    "domain_breakdown",
    "append_prediction",
    "get_calibration_status",
    "format_calibration_report",
]

MIN_RELIABLE_N = 30


def get_calibration_ledger_path() -> Path:
    """Resolve CALIBRATION_LEDGER.md via env overrides, ATHENA_ROOT, or PROJECT_ROOT."""
    env_cal = os.environ.get("ATHENA_CAL_LEDGER_PATH")
    if env_cal:
        return Path(env_cal).resolve()
    env_root = os.environ.get("ATHENA_ROOT")
    if env_root:
        return Path(env_root).resolve() / ".context" / "calibration" / "CALIBRATION_LEDGER.md"
    return PROJECT_ROOT / ".context" / "calibration" / "CALIBRATION_LEDGER.md"


def parse_ledger(path: Path) -> list[dict[str, Any]]:
    """Parse all ### CAL-XXX prediction blocks from a calibration ledger markdown file."""
    content = path.read_text(encoding="utf-8")
    predictions: list[dict[str, Any]] = []

    blocks = re.split(r"### (CAL-\d+)", content)
    patterns = {
        "claim": r"\*\*Claim\*\*:\s*(.+)",
        "probability": r"\*\*Probability\*\*:\s*([\d.]+)",
        "operator_probability": r"\*\*Operator_Probability\*\*:\s*([\d.]+)",
        "ai_probability": r"\*\*AI_Probability\*\*:\s*([\d.]+)",
        "origin": r"\*\*Origin\*\*:\s*(.+)",
        "substrate": r"\*\*Substrate\*\*:\s*(.+)",
        "deadline": r"\*\*Deadline\*\*:\s*(.+)",
        "domain": r"\*\*Domain\*\*:\s*(.+)",
        "rationale": r"\*\*Rationale\*\*:\s*(.+)",
        "outcome": r"\*\*Outcome\*\*:\s*(.+)",
        "resolved_date": r"\*\*Resolved\*\*:\s*(.+)",
        "source_session": r"\*\*Source\*\*:\s*(.+)",
    }

    for i in range(1, len(blocks), 2):
        cal_id = blocks[i]
        body = blocks[i + 1]
        pred: dict[str, Any] = {"id": cal_id}

        for key, pattern in patterns.items():
            match = re.search(pattern, body)
            if match:
                pred[key] = match.group(1).strip()

        if "probability" in pred:
            try:
                pred["probability"] = float(pred["probability"])
            except ValueError:
                pred["probability"] = 0.5
        else:
            pred["probability"] = 0.5

        for opt_prob_key in ("operator_probability", "ai_probability"):
            if opt_prob_key in pred:
                try:
                    pred[opt_prob_key] = float(pred[opt_prob_key])
                except ValueError:
                    pred.pop(opt_prob_key, None)

        for opt_str_key in ("origin", "substrate"):
            if opt_str_key in pred:
                cleaned = str(pred[opt_str_key]).strip().lower()
                if cleaned and cleaned not in ("-", "—", "none", "n/a"):
                    pred[opt_str_key] = cleaned
                else:
                    pred.pop(opt_str_key, None)

        predictions.append(pred)

    return predictions


_SESSION_NUM_RE = re.compile(r"(?:^|[-_])session-(S)?0*(\d+)(?:[-_.]|$)", re.IGNORECASE)
_ALT_SESSION_NUM_RE = re.compile(r"^S0*(\d+)(?:[-_.]|$)", re.IGNORECASE)
_FNAME_ISO_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_FNAME_COMPACT_DATE_RE = re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?!\d)")


def _extract_filename_date(name: str) -> datetime | None:
    """Extract YYYY-MM-DD or YYYYMMDD date from a session log filename."""
    m_iso = _FNAME_ISO_DATE_RE.search(name)
    if m_iso:
        try:
            return datetime.strptime(m_iso.group(1), "%Y-%m-%d")
        except ValueError:
            pass
    m_compact = _FNAME_COMPACT_DATE_RE.search(name)
    if m_compact:
        try:
            return datetime(
                int(m_compact.group(1)),
                int(m_compact.group(2)),
                int(m_compact.group(3)),
            )
        except ValueError:
            pass
    return None


def _build_session_date_index(log_dir: Path) -> dict[str, datetime]:
    """Build exact session-number -> earliest date index across log_dir (recursive)."""
    if not log_dir.exists():
        return {}
    ranked: dict[str, tuple[bool, datetime]] = {}
    for log_file in log_dir.rglob("*.md"):
        name = log_file.name
        m = _SESSION_NUM_RE.search(name)
        is_s_prefixed = False
        raw_num: str | None = None
        if m:
            is_s_prefixed = bool(m.group(1))
            raw_num = m.group(2)
        else:
            m_alt = _ALT_SESSION_NUM_RE.search(name)
            if m_alt:
                is_s_prefixed = True
                raw_num = m_alt.group(1)
        if raw_num is None:
            continue
        dt = _extract_filename_date(name)
        if dt is None:
            continue
        key = str(int(raw_num))
        prev = ranked.get(key)
        if prev is None:
            ranked[key] = (is_s_prefixed, dt)
        else:
            prev_s, prev_dt = prev
            if (is_s_prefixed and not prev_s) or (is_s_prefixed == prev_s and dt < prev_dt):
                ranked[key] = (is_s_prefixed, dt)
    return {k: v[1] for k, v in ranked.items()}


def validate_pre_registration(
    predictions: list[dict[str, Any]],
    session_log_dir: Path | None = None,
) -> list[str]:
    """Validate pre-registration integrity: predictions must be logged before resolution."""
    log_dir = session_log_dir or (PROJECT_ROOT / ".context" / "memories" / "session_logs")
    session_dates = _build_session_date_index(log_dir)
    warnings: list[str] = []

    for p in predictions:
        outcome = str(p.get("outcome", "")).lower()
        if outcome not in ("true", "false", "partial"):
            continue

        cal_id = str(p["id"])
        source = str(p.get("source_session", ""))
        resolved_raw = str(p.get("resolved_date", ""))

        resolved_date = None
        date_match = re.search(r"(\d{4}-\d{2}-\d{2})", resolved_raw)
        if date_match:
            try:
                resolved_date = datetime.strptime(date_match.group(1), "%Y-%m-%d")
            except ValueError:
                pass

        if not source:
            warnings.append(
                f"  [WARN] {cal_id}: No source_session -- cannot verify pre-registration."
            )
            continue

        session_match = re.search(r"\bS0*(\d+)\b", source)
        source_date = None

        if session_match:
            session_key = str(int(session_match.group(1)))
            source_date = session_dates.get(session_key)
        else:
            source_date_match = re.search(r"(\d{4}-\d{2}-\d{2})", source)
            if source_date_match:
                try:
                    source_date = datetime.strptime(source_date_match.group(1), "%Y-%m-%d")
                except ValueError:
                    pass

        if source_date and resolved_date:
            if source_date > resolved_date:
                warnings.append(
                    f"  [FAIL] {cal_id}: PRE-REGISTRATION VIOLATION -- source date "
                    f"{source_date.strftime('%Y-%m-%d')} is AFTER resolution date "
                    f"{resolved_date.strftime('%Y-%m-%d')}. Prediction may be retroactive."
                )
            elif source_date == resolved_date:
                warnings.append(
                    f"  [WARN] {cal_id}: Same-day source and resolution -- "
                    f"pre-registration integrity ambiguous."
                )
        elif not source_date and resolved_date:
            warnings.append(
                f"  [INFO] {cal_id}: Source '{source}' -- session log not found, "
                f"pre-registration not mechanically verified."
            )

    return warnings


def fit_linear_shrinkage(predictions: list[dict[str, Any]]) -> dict[str, Any]:
    """Fit Brier-optimal linear shrinkage p' = 0.5 + k * (p - 0.5), k in [0, 1]."""
    outcome_map = {"true": 1.0, "false": 0.0, "partial": 0.5}
    resolved = [
        p for p in predictions
        if str(p.get("outcome", "")).lower() in outcome_map
    ]
    n = len(resolved)
    if n == 0:
        return {
            "k": 1.0,
            "raw_brier": None,
            "shrunk_brier": None,
            "n": 0,
            "sample_reliable": False,
        }

    pairs = [
        (float(p.get("probability", 0.5)), outcome_map[str(p.get("outcome", "")).lower()])
        for p in resolved
    ]
    xs = [prob - 0.5 for prob, _ in pairs]
    ys = [actual - 0.5 for _, actual in pairs]
    denom = sum(x * x for x in xs)
    if denom <= 1e-12:
        k = 1.0
    else:
        raw_k = sum(x * y for x, y in zip(xs, ys, strict=True)) / denom
        k = max(0.0, min(1.0, raw_k))

    raw_brier = sum((prob - actual) ** 2 for prob, actual in pairs) / n
    shrunk_brier = sum(((0.5 + k * (prob - 0.5)) - actual) ** 2 for prob, actual in pairs) / n
    return {
        "k": round(k, 4),
        "raw_brier": round(raw_brier, 4),
        "shrunk_brier": round(shrunk_brier, 4),
        "n": n,
        "sample_reliable": n >= MIN_RELIABLE_N,
    }


def compute_scores(predictions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute Brier score, log-loss, and 0.1-wide calibration buckets."""
    resolved = [
        p for p in predictions
        if str(p.get("outcome", "")).lower() in ("true", "false", "partial")
    ]
    pending_n = len([p for p in predictions if str(p.get("outcome", "")).lower() == "pending"])
    voided_n = len([p for p in predictions if str(p.get("outcome", "")).lower() == "void"])
    shrinkage = fit_linear_shrinkage(predictions)

    if not resolved:
        return {
            "total": len(predictions),
            "resolved": 0,
            "pending": pending_n,
            "voided": voided_n,
            "brier": None,
            "log_loss": None,
            "calibration": {},
            "shrinkage": shrinkage,
            "sample_reliable": False,
        }

    brier_sum = 0.0
    log_loss_sum = 0.0
    buckets: dict[float, dict[str, float]] = defaultdict(lambda: {"count": 0.0, "hits": 0.0})
    outcome_map = {"true": 1.0, "false": 0.0, "partial": 0.5}

    for p in resolved:
        prob = float(p.get("probability", 0.5))
        actual = outcome_map.get(str(p.get("outcome", "")).lower(), 0.5)

        brier_sum += (prob - actual) ** 2

        prob_clamped = max(min(prob, 0.999), 0.001)
        if actual == 1.0:
            log_loss_sum += -math.log(prob_clamped)
        elif actual == 0.0:
            log_loss_sum += -math.log(1.0 - prob_clamped)
        else:
            log_loss_sum += -(
                actual * math.log(prob_clamped)
                + (1.0 - actual) * math.log(1.0 - prob_clamped)
            )

        bucket = round(prob, 1)
        buckets[bucket]["count"] += 1
        buckets[bucket]["hits"] += actual

    n = len(resolved)
    calibration: dict[float, dict[str, Any]] = {}
    for bucket, data in sorted(buckets.items()):
        cnt = int(data["count"])
        actual_rate = data["hits"] / cnt if cnt > 0 else 0.0
        calibration[bucket] = {
            "predicted": bucket,
            "actual": round(actual_rate, 3),
            "n": cnt,
            "gap": round(abs(bucket - actual_rate), 3),
        }

    return {
        "total": len(predictions),
        "resolved": n,
        "pending": pending_n,
        "voided": voided_n,
        "brier": round(brier_sum / n, 4),
        "log_loss": round(log_loss_sum / n, 4),
        "calibration": calibration,
        "shrinkage": shrinkage,
        "sample_reliable": n >= MIN_RELIABLE_N,
    }


def apply_shrinkage(prob: float, k: float) -> float:
    """Apply linear calibration shrinkage p' = 0.5 + k * (p - 0.5), clamped to [0, 1]."""
    shrunk = 0.5 + float(k) * (float(prob) - 0.5)
    return round(max(0.0, min(1.0, shrunk)), 4)


def compute_bilateral_scores(predictions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute operator vs. AI prior attribution and per-substrate scores."""
    outcome_map = {"true": 1.0, "false": 0.0, "partial": 0.5}
    resolved = [
        p for p in predictions
        if str(p.get("outcome", "")).lower() in outcome_map
    ]
    attributed = [
        p for p in resolved
        if p.get("operator_probability") is not None and p.get("ai_probability") is not None
    ]
    attributed_n = len(attributed)
    unattributed_n = len(resolved) - attributed_n

    def _subset_metrics(items: list[dict[str, Any]]) -> dict[str, Any]:
        if not items:
            return {
                "attributed_n": 0,
                "operator_brier": None,
                "ai_brier": None,
                "joint_brier": None,
                "disagreement_n": 0,
                "operator_wins": 0,
                "ai_wins": 0,
                "ties": 0,
            }
        op_sq = 0.0
        ai_sq = 0.0
        joint_sq = 0.0
        disagree_n = 0
        op_wins = 0
        ai_wins = 0
        ties = 0
        for p in items:
            actual = outcome_map[str(p.get("outcome", "")).lower()]
            op_p = float(p["operator_probability"])
            ai_p = float(p["ai_probability"])
            joint_p = float(p.get("probability", 0.5))
            op_err = (op_p - actual) ** 2
            ai_err = (ai_p - actual) ** 2
            op_sq += op_err
            ai_sq += ai_err
            joint_sq += (joint_p - actual) ** 2
            if abs(op_p - ai_p) >= 0.10 - 1e-12:
                disagree_n += 1
                if abs(op_err - ai_err) <= 1e-9:
                    ties += 1
                elif op_err < ai_err:
                    op_wins += 1
                else:
                    ai_wins += 1
        cnt = len(items)
        return {
            "attributed_n": cnt,
            "operator_brier": round(op_sq / cnt, 4),
            "ai_brier": round(ai_sq / cnt, 4),
            "joint_brier": round(joint_sq / cnt, 4),
            "disagreement_n": disagree_n,
            "operator_wins": op_wins,
            "ai_wins": ai_wins,
            "ties": ties,
        }

    overall = _subset_metrics(attributed)

    by_domain_items: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in attributed:
        by_domain_items[str(p.get("domain", "unknown"))].append(p)

    by_domain: dict[str, dict[str, Any]] = {}
    for domain, items in sorted(by_domain_items.items()):
        m = _subset_metrics(items)
        n_dom = m["attributed_n"]
        op_b = m["operator_brier"]
        ai_b = m["ai_brier"]
        if n_dom < 5 or op_b is None or ai_b is None:
            posture = "insufficient_data"
        elif ai_b + 0.05 < op_b:
            posture = "ai_pushback_high"
        elif op_b + 0.05 < ai_b:
            posture = "operator_ground_lead"
        else:
            posture = "balanced"
        m["recommended_posture"] = posture
        by_domain[domain] = m

    by_sub_items: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in resolved:
        sub = p.get("substrate")
        if sub:
            by_sub_items[str(sub)].append(p)

    by_substrate: dict[str, dict[str, Any]] = {}
    for sub, items in sorted(by_sub_items.items()):
        sub_scores = compute_scores(items)
        by_substrate[sub] = {
            "resolved": sub_scores["resolved"],
            "brier": sub_scores["brier"],
            "shrinkage": sub_scores["shrinkage"],
        }

    return {
        **overall,
        "unattributed_n": unattributed_n,
        "by_domain": by_domain,
        "by_substrate": by_substrate,
    }


def domain_breakdown(predictions: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Compute calibration scores grouped by domain."""
    by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in predictions:
        domain = str(p.get("domain", "unknown"))
        by_domain[domain].append(p)
    return {domain: compute_scores(preds) for domain, preds in by_domain.items()}


def calibrate_probability(
    prob: float,
    domain: str | None = None,
    *,
    status: dict[str, Any] | None = None,
    ledger_path: Path | str | None = None,
) -> dict[str, Any]:
    """Return raw vs. empirically shrunk probability using domain (if n>=5) or global k."""
    raw_clamped = max(0.0, min(1.0, float(prob)))
    cal_status = status if status is not None else get_calibration_status(ledger_path=ledger_path)
    if cal_status.get("status") != "ok":
        return {
            "raw_prob": round(raw_clamped, 4),
            "calibrated_prob": round(raw_clamped, 4),
            "k": 1.0,
            "shrinkage_source": "none",
            "domain": domain,
            "n": 0,
            "sample_reliable": False,
            "overconfidence_alert": False,
        }

    by_domain = cal_status.get("by_domain") or {}
    dom_entry = by_domain.get(domain) if domain else None
    if dom_entry and int(dom_entry.get("resolved", 0)) >= 5:
        shrink_info = dom_entry.get("shrinkage") or {}
        k_val = float(shrink_info.get("k", 1.0))
        n_val = int(dom_entry.get("resolved", 0))
        reliable = bool(dom_entry.get("sample_reliable", n_val >= MIN_RELIABLE_N))
        source = "domain"
    else:
        shrink_info = cal_status.get("shrinkage") or {}
        k_val = float(shrink_info.get("k", 1.0))
        n_val = int(cal_status.get("resolved", 0))
        reliable = bool(cal_status.get("sample_reliable", n_val >= MIN_RELIABLE_N))
        source = "global"

    calibrated = apply_shrinkage(raw_clamped, k_val)
    overconf_alert = (abs(raw_clamped - 0.5) >= 0.25) and (not reliable or k_val < 0.75)
    return {
        "raw_prob": round(raw_clamped, 4),
        "calibrated_prob": calibrated,
        "k": round(k_val, 4),
        "shrinkage_source": source,
        "domain": domain,
        "n": n_val,
        "sample_reliable": reliable,
        "overconfidence_alert": overconf_alert,
    }


def append_prediction(
    ledger_path: Path,
    *,
    claim: str,
    probability: float,
    deadline: str,
    domain: str,
    rationale: str,
    source: str,
    operator_probability: float | None = None,
    ai_probability: float | None = None,
    origin: str | None = None,
    substrate: str | None = None,
) -> str:
    """Append a new pre-registered CAL-NNN entry under Active Predictions and return its ID."""
    prob = float(probability)
    if not (0.0 <= prob <= 1.0):
        raise ValueError(f"probability must be in [0.0, 1.0], got {probability}")
    for opt_name, opt_val in (
        ("operator_probability", operator_probability),
        ("ai_probability", ai_probability),
    ):
        if opt_val is not None and not (0.0 <= float(opt_val) <= 1.0):
            raise ValueError(f"{opt_name} must be in [0.0, 1.0], got {opt_val}")

    existing_text = ledger_path.read_text(encoding="utf-8") if ledger_path.exists() else ""
    existing_nums = [int(m) for m in re.findall(r"###\s+CAL-(\d+)", existing_text)]
    next_num = (max(existing_nums) + 1) if existing_nums else 1
    cal_id = f"CAL-{next_num:03d}"

    src_clean = source.strip()
    if not re.search(r"\d{4}-\d{2}-\d{2}|\bS\d+\b", src_clean):
        today_iso = datetime.now().strftime("%Y-%m-%d")
        src_clean = f"{src_clean} ({today_iso})" if src_clean else today_iso

    lines = [
        f"### {cal_id}",
        f"- **Claim**: {claim.strip()}",
        f"- **Probability**: {prob:.2f}",
    ]
    if operator_probability is not None:
        lines.append(f"- **Operator_Probability**: {float(operator_probability):.2f}")
    if ai_probability is not None:
        lines.append(f"- **AI_Probability**: {float(ai_probability):.2f}")
    if origin:
        lines.append(f"- **Origin**: {origin.strip().lower()}")
    if substrate:
        lines.append(f"- **Substrate**: {substrate.strip().lower()}")
    lines.extend([
        f"- **Deadline**: {deadline.strip()}",
        f"- **Domain**: {domain.strip().lower()}",
        f"- **Rationale**: {rationale.strip()}",
        f"- **Source**: {src_clean}",
        "- **Outcome**: pending",
        "- **Resolved**: -",
    ])
    block = "\n".join(lines) + "\n"

    if not existing_text:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text("# Calibration Ledger\n\n## Active Predictions\n\n" + block, encoding="utf-8")
        return cal_id

    active_idx = existing_text.find("## Active Predictions")
    if active_idx != -1:
        after_active = existing_text[active_idx:]
        comment_end = after_active.find("-->")
        resolved_rel = after_active.find("## Resolved Predictions")
        if comment_end != -1 and (resolved_rel == -1 or comment_end < resolved_rel):
            insert_at = active_idx + comment_end + len("-->")
        else:
            line_end = existing_text.find("\n", active_idx)
            insert_at = line_end + 1 if line_end != -1 else len(existing_text)
        prefix = existing_text[:insert_at].rstrip("\n")
        suffix = existing_text[insert_at:].lstrip("\n")
        new_text = prefix + "\n\n" + block + ("\n" + suffix if suffix else "")
    else:
        new_text = existing_text.rstrip("\n") + "\n\n" + block

    ledger_path.write_text(new_text, encoding="utf-8")
    return cal_id


def get_calibration_status(
    ledger_path: Path | str | None = None,
    *,
    as_of: str | None = None,
    session_log_dir: Path | None = None,
) -> dict[str, Any]:
    """Return complete calibration telemetry without crashing on unconfigured workspaces."""
    path = Path(ledger_path).resolve() if ledger_path is not None else get_calibration_ledger_path()
    if not path.exists():
        return {
            "status": "unconfigured",
            "ledger_path": str(path),
            "total": 0,
            "resolved": 0,
            "pending": 0,
            "voided": 0,
            "brier": None,
            "log_loss": None,
            "calibration": {},
            "shrinkage": fit_linear_shrinkage([]),
            "sample_reliable": False,
            "by_domain": {},
            "bilateral": compute_bilateral_scores([]),
            "overdue_ids": [],
            "overdue": [],
            "upcoming_ids": [],
            "upcoming": [],
            "pre_registration_warnings": [],
        }

    predictions = parse_ledger(path)
    scores = compute_scores(predictions)
    by_domain = domain_breakdown(predictions)
    bilateral = compute_bilateral_scores(predictions)
    pre_reg_warnings = validate_pre_registration(predictions, session_log_dir=session_log_dir)

    today = (as_of or datetime.now().strftime("%Y-%m-%d"))[:10]
    pending = [p for p in predictions if str(p.get("outcome", "")).lower() == "pending"]

    def _due(p: dict[str, Any]) -> str:
        raw = str(p.get("deadline", "9999-12-31")).strip()
        m = re.search(r"\d{4}-\d{2}-\d{2}", raw)
        return m.group(0) if m else "9999-12-31"

    overdue_items = sorted([p for p in pending if _due(p) < today], key=_due)
    upcoming_items = sorted([p for p in pending if _due(p) >= today], key=_due)

    def _compact_item(p: dict[str, Any]) -> dict[str, str]:
        return {
            "id": str(p["id"]),
            "deadline": _due(p),
            "domain": str(p.get("domain", "unknown")),
            "claim": str(p.get("claim", "?"))[:80],
        }

    return {
        "status": "ok",
        "ledger_path": str(path),
        **scores,
        "by_domain": by_domain,
        "bilateral": bilateral,
        "overdue_ids": [str(p["id"]) for p in overdue_items],
        "overdue": [_compact_item(p) for p in overdue_items],
        "upcoming_ids": [str(p["id"]) for p in upcoming_items],
        "upcoming": [_compact_item(p) for p in upcoming_items],
        "pre_registration_warnings": pre_reg_warnings,
    }


def format_calibration_report(status: dict[str, Any]) -> str:
    """Render an ASCII-only calibration report from get_calibration_status()."""
    lines = [
        "=" * 60,
        "  ATHENA CALIBRATION REPORT",
        f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "=" * 60,
        "",
    ]

    if status.get("status") == "unconfigured":
        lines.extend([
            f"  Ledger not found at: {status.get('ledger_path')}",
            "  Calibration is unconfigured in this workspace (0 resolved predictions).",
            "",
            "=" * 60,
        ])
        return "\n".join(lines)

    lines.extend([
        f"  Total predictions:  {status['total']}",
        f"  Resolved:           {status['resolved']}",
        f"  Pending:            {status['pending']}",
    ])
    if status.get("voided"):
        lines.append(f"  Voided (excluded):  {status['voided']}  (premise never materialized)")
    lines.append("")

    brier = status.get("brier")
    if brier is not None:
        if brier < 0.1:
            band = "(excellent)"
        elif brier < 0.2:
            band = "(good)"
        elif brier < 0.25:
            band = "(average)"
        else:
            band = "(needs improvement)"
        lines.append(f"  Brier Score:        {brier:.4f}  {band}")
        lines.append(f"  Log-Loss:           {status['log_loss']:.4f}")
        n_res = int(status.get("resolved", 0))
        sample_reliable = bool(status.get("sample_reliable", n_res >= MIN_RELIABLE_N))
        if sample_reliable:
            lines.append(f"  Sample Reliability: OK (n={n_res} >= {MIN_RELIABLE_N})")
        else:
            lines.append(
                f"  Sample Reliability: LOW (n={n_res} < {MIN_RELIABLE_N}; treat Brier as directional only)"
            )
        shrinkage = status.get("shrinkage") or {}
        if shrinkage.get("shrunk_brier") is not None:
            lines.append(
                f"  Shrinkage k:        {shrinkage['k']:.3f}  "
                f"(shrunk Brier: {shrinkage['shrunk_brier']:.4f}; p' = 0.5 + k*(p - 0.5))"
            )
        lines.append("")

        cal_buckets = status.get("calibration") or {}
        if cal_buckets:
            lines.append("  Calibration Buckets:")
            lines.append(f"  {'Predicted':>10} {'Actual':>8} {'N':>4} {'Gap':>6}")
            lines.append(f"  {'-' * 10} {'-' * 8} {'-' * 4} {'-' * 6}")
            extreme_miscal: list[str] = []
            for _, data in sorted(cal_buckets.items()):
                gap_marker = " [!]" if data["gap"] > 0.15 else ""
                lines.append(
                    f"  {data['predicted']:>10.1f} "
                    f"{data['actual']:>8.3f} "
                    f"{data['n']:>4} "
                    f"{data['gap']:>6.3f}{gap_marker}"
                )
                if (data["predicted"] >= 0.8 or data["predicted"] <= 0.2) and data["gap"] > 0.15:
                    extreme_miscal.append(
                        f"p={data['predicted']:.1f} -> actual={data['actual']:.1%} (n={data['n']})"
                    )
            if extreme_miscal:
                k_val = shrinkage.get("k")
                k_note = f" | shrinkage k={k_val:.3f}" if k_val is not None else ""
                lines.append(
                    f"  [!] OVERCONFIDENCE ADVISORY: extreme buckets miscalibrated ({', '.join(extreme_miscal)}{k_note})"
                )
            lines.append("")

        lines.append("  Domain Breakdown:")
        for domain, dscores in (status.get("by_domain") or {}).items():
            if dscores["resolved"] > 0:
                lines.append(
                    f"    {domain:>12}: Brier={dscores['brier']:.4f} (n={dscores['resolved']})"
                )
            else:
                lines.append(f"    {domain:>12}: no resolved predictions yet")
    else:
        lines.append("  No resolved predictions yet. Resolve some and re-run.")

    bilateral = status.get("bilateral") or {}
    if status.get("resolved", 0) > 0:
        attr_n = int(bilateral.get("attributed_n", 0))
        unattr_n = int(bilateral.get("unattributed_n", 0))
        lines.append("")
        lines.append("  Bilateral Attribution:")
        if attr_n > 0:
            lines.append(
                f"    Attributed: {attr_n} (unattributed: {unattr_n}) | "
                f"Operator Brier={bilateral['operator_brier']:.4f} vs "
                f"AI Brier={bilateral['ai_brier']:.4f}"
            )
            lines.append(
                f"    Disagreements (>=0.10): {bilateral['disagreement_n']} "
                f"(op wins={bilateral['operator_wins']}, ai wins={bilateral['ai_wins']}, "
                f"ties={bilateral['ties']})"
            )
        else:
            lines.append(
                f"    Attributed: 0/{status['resolved']} resolved predictions "
                "(add Operator_Probability & AI_Probability on new entries)."
            )
        by_sub = bilateral.get("by_substrate") or {}
        if by_sub:
            sub_parts = [f"{sub}={info['brier']:.4f}(n={info['resolved']})" for sub, info in by_sub.items()]
            lines.append(f"    Substrates: {', '.join(sub_parts)}")

    overdue = status.get("overdue") or []
    if overdue:
        lines.extend([
            "",
            f"  [!] OVERDUE -- RESOLVE NOW ({len(overdue)}): deadline passed, still pending.",
            "      Set outcome true/false/partial in CALIBRATION_LEDGER.md.",
        ])
        for item in overdue:
            lines.append(f"    ! {item['id']}: {item['claim'][:60]}... (due: {item['deadline']})")

    upcoming = status.get("upcoming") or []
    if upcoming:
        lines.extend(["", "  Pending Predictions (upcoming):"])
        for item in upcoming:
            lines.append(f"    {item['id']}: {item['claim'][:60]}... (due: {item['deadline']})")

    warnings = status.get("pre_registration_warnings") or []
    if warnings:
        lines.extend(["", "  PRE-REGISTRATION INTEGRITY:"])
        lines.extend(warnings)
    elif status.get("resolved", 0) > 0:
        lines.extend(["", "  Pre-registration: All resolved predictions verified."])

    lines.extend(["", "=" * 60])
    return "\n".join(lines)
