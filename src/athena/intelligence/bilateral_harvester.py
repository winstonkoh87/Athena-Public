"""
athena.intelligence.bilateral_harvester
=======================================

Offline, stdlib-only passive harvester for bilateral calibration telemetry
across session logs, invocation logs, retrieval telemetry, decision receipts,
frame ledger, calibration ledger, and harness score.
"""

from __future__ import annotations

import json
import re
from collections import Counter, deque
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from athena.intelligence.calibration import get_calibration_status
from athena.intelligence.frame_ledger import DEFAULT_LEDGER, FrameLedger, score_frames

__all__ = [
    "BEHAVIORAL_MARKERS",
    "scan_session_corpus",
    "audit_invocation_telemetry",
    "audit_retrieval_telemetry",
    "audit_decision_receipts",
    "read_latest_harness_score",
    "harvest_bilateral_snapshot",
    "render_meta_learning_snapshot_md",
    "update_meta_learning_file",
]

BEHAVIORAL_MARKERS: dict[str, re.Pattern[str]] = {
    "efficiency_trap": re.compile(
        r"\befficiency trap\b|optimi[sz]ing before validating", re.IGNORECASE
    ),
    "relief_exit": re.compile(
        r"\brelief[- ]exit\b|early structural exit|discretionary close", re.IGNORECASE
    ),
    "solo_gym_adherence": re.compile(
        r"\bsolo #\d+|\bsolo gym\b|\bBEH-601\b", re.IGNORECASE
    ),
    "overton_discovery": re.compile(
        r"\banti-overton\b|\bheresy\b|scout cheap|reversible probe", re.IGNORECASE
    ),
    "pre_registered_calibration": re.compile(
        r"\bCAL-\d+\b|\bFR-[A-Z0-9]+\b|\bpre-?register(?:ed|ing)?\b", re.IGNORECASE
    ),
    "sycophancy_or_substance_decode": re.compile(
        r"\bsycophancy\b|\bsubstance[- ]decode\b|\bMP-16\b|\bsign check\b", re.IGNORECASE
    ),
}

_ISO_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_COMPACT_DATE_RE = re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?!\d)")

_START_MARKER = "<!-- AUTO_BILATERAL_SNAPSHOT_START -->"
_END_MARKER = "<!-- AUTO_BILATERAL_SNAPSHOT_END -->"


def _parse_date_from_name(name: str) -> date | None:
    m_iso = _ISO_DATE_RE.search(name)
    if m_iso:
        try:
            return datetime.strptime(m_iso.group(1), "%Y-%m-%d").date()
        except ValueError:
            pass
    m_comp = _COMPACT_DATE_RE.search(name)
    if m_comp:
        try:
            return date(int(m_comp.group(1)), int(m_comp.group(2)), int(m_comp.group(3)))
        except ValueError:
            pass
    return None


def scan_session_corpus(
    logs_dir: Path,
    *,
    window_days: int = 90,
    as_of: date | None = None,
) -> dict[str, Any]:
    """Scan session logs for corpus counts and window-over-window behavioral deltas."""
    ref_date = as_of or datetime.now(timezone.utc).date()
    if not logs_dir.exists():
        return {
            "total_sessions": 0,
            "active_dir_sessions": 0,
            "archived_sessions": 0,
            "window_days": window_days,
            "recent_window_n": 0,
            "prior_window_n": 0,
            "markers": {
                k: {
                    "recent_hits": 0,
                    "prior_hits": 0,
                    "recent_per_100": 0.0,
                    "prior_per_100": 0.0,
                    "delta_per_100": 0.0,
                }
                for k in BEHAVIORAL_MARKERS
            },
        }

    total_sessions = 0
    active_dir_sessions = 0
    archived_sessions = 0
    recent_n = 0
    prior_n = 0
    recent_hits: Counter[str] = Counter()
    prior_hits: Counter[str] = Counter()

    for md_file in logs_dir.rglob("*.md"):
        if md_file.name.lower() == "readme.md":
            continue
        total_sessions += 1
        if md_file.parent == logs_dir:
            active_dir_sessions += 1
        else:
            archived_sessions += 1

        fdate = _parse_date_from_name(md_file.name)
        if fdate is None:
            continue
        age_days = (ref_date - fdate).days
        if age_days < 0 or age_days > 2 * window_days:
            continue

        in_recent = age_days <= window_days
        if in_recent:
            recent_n += 1
        else:
            prior_n += 1

        try:
            text = md_file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        for marker_name, pattern in BEHAVIORAL_MARKERS.items():
            if pattern.search(text):
                if in_recent:
                    recent_hits[marker_name] += 1
                else:
                    prior_hits[marker_name] += 1

    markers_out: dict[str, dict[str, float | int]] = {}
    for marker_name in BEHAVIORAL_MARKERS:
        r_cnt = int(recent_hits[marker_name])
        p_cnt = int(prior_hits[marker_name])
        r_rate = round((r_cnt / recent_n) * 100.0, 2) if recent_n > 0 else 0.0
        p_rate = round((p_cnt / prior_n) * 100.0, 2) if prior_n > 0 else 0.0
        markers_out[marker_name] = {
            "recent_hits": r_cnt,
            "prior_hits": p_cnt,
            "recent_per_100": r_rate,
            "prior_per_100": p_rate,
            "delta_per_100": round(r_rate - p_rate, 2),
        }

    return {
        "total_sessions": total_sessions,
        "active_dir_sessions": active_dir_sessions,
        "archived_sessions": archived_sessions,
        "window_days": window_days,
        "recent_window_n": recent_n,
        "prior_window_n": prior_n,
        "markers": markers_out,
    }


def _norm_name(name: str) -> str:
    return name.lower().replace("_", "-").strip()


def audit_invocation_telemetry(
    invocations_path: Path,
    workflows_dir: Path,
    skills_dir: Path,
    *,
    window_days: int = 90,
    as_of: date | None = None,
) -> dict[str, Any]:
    """Summarize workflow/skill inventory utilization and concentration."""
    ref_date = as_of or datetime.now(timezone.utc).date()
    cutoff_dt = datetime.combine(ref_date - timedelta(days=window_days), datetime.min.time(), tzinfo=timezone.utc)

    workflows: list[str] = []
    if workflows_dir.exists():
        candidates = list(workflows_dir.glob("*.md"))
        domain_dir = workflows_dir / "_domain"
        if domain_dir.exists():
            candidates.extend(domain_dir.glob("*.md"))
        workflows = sorted(
            _norm_name(p.stem)
            for p in candidates
            if p.stem != "_shared"
        )
    skills: list[str] = []
    if skills_dir.exists():
        skills = sorted(_norm_name(p.parent.name) for p in skills_dir.glob("*/SKILL.md"))

    inventory_keys = {("workflow", w) for w in workflows} | {("skill", s) for s in skills}
    inventory_total = len(inventory_keys)

    total_invocations = 0
    window_invocations = 0
    window_counts: Counter[tuple[str, str]] = Counter()

    if invocations_path.exists():
        for line in invocations_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            total_invocations += 1
            key = (str(rec.get("type", "?")), _norm_name(str(rec.get("name", "?"))))
            ts_raw = rec.get("timestamp", "")
            in_win = False
            if isinstance(ts_raw, str) and ts_raw:
                try:
                    ts = datetime.fromisoformat(ts_raw)
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=timezone.utc)
                    in_win = ts >= cutoff_dt
                except ValueError:
                    in_win = False
            if in_win:
                window_invocations += 1
                window_counts[key] += 1

    active_inv_items = sum(1 for k in inventory_keys if window_counts[k] > 0)
    zero_in_window = inventory_total - active_inv_items

    top_counts = window_counts.most_common(5)
    top_items: list[dict[str, Any]] = [
        {"type": k[0], "name": k[1], "window_count": cnt}
        for k, cnt in top_counts
    ]
    top5_sum = sum(cnt for _, cnt in top_counts)
    top5_share_pct = round((top5_sum / window_invocations) * 100.0, 2) if window_invocations > 0 else 0.0

    return {
        "total_invocations": total_invocations,
        "window_invocations": window_invocations,
        "inventory_total": inventory_total,
        "active_in_window": active_inv_items,
        "zero_in_window": zero_in_window,
        "top5_share_pct": top5_share_pct,
        "top_items": top_items,
    }


def audit_retrieval_telemetry(
    retrieval_log_path: Path,
    *,
    tail_lines: int = 1000,
) -> dict[str, Any]:
    """Inspect recent retrieval log entries for degradation rate and latency."""
    if not retrieval_log_path.exists():
        return {
            "sampled_queries": 0,
            "degraded_rate": 0.0,
            "avg_latency_ms": None,
            "cache_hit_rate": None,
        }

    tail: deque[str] = deque(maxlen=tail_lines)
    with retrieval_log_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.strip():
                tail.append(line)

    sampled = 0
    degraded = 0
    latencies: list[float] = []
    cache_hits = 0
    cache_total = 0

    for raw in tail:
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            continue
        sampled += 1
        if rec.get("degraded_recall") or rec.get("quality") == "degraded":
            degraded += 1
        lat = rec.get("latency_ms")
        if isinstance(lat, (int, float)):
            latencies.append(float(lat))
        if "cache_hit" in rec and rec["cache_hit"] is not None:
            cache_total += 1
            if rec["cache_hit"]:
                cache_hits += 1

    return {
        "sampled_queries": sampled,
        "degraded_rate": round(degraded / sampled, 4) if sampled > 0 else 0.0,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else None,
        "cache_hit_rate": round(cache_hits / cache_total, 4) if cache_total > 0 else None,
    }


def audit_decision_receipts(receipts_path: Path) -> dict[str, Any]:
    """Summarize real vs. test/simulation GTO decision receipts."""
    if not receipts_path.exists():
        return {
            "total_receipts": 0,
            "real_decision_count": 0,
            "non_void_real_count": 0,
            "test_or_sim_count": 0,
        }

    total = 0
    real_cnt = 0
    non_void_real = 0
    sim_cnt = 0

    for line in receipts_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        total += 1
        is_real = bool(rec.get("real_decision"))
        is_void = bool(rec.get("void")) or str(rec.get("kind", "")).lower() == "void"
        if is_real:
            real_cnt += 1
            if not is_void:
                non_void_real += 1
        else:
            sim_cnt += 1

    return {
        "total_receipts": total,
        "real_decision_count": real_cnt,
        "non_void_real_count": non_void_real,
        "test_or_sim_count": sim_cnt,
    }


def read_latest_harness_score(harness_jsonl: Path) -> dict[str, Any]:
    """Parse the latest valid entry from harness_score.jsonl."""
    if not harness_jsonl.exists():
        return {
            "enforced_score": None,
            "capability_score": None,
            "gap": None,
            "timestamp": None,
        }
    latest: dict[str, Any] | None = None
    for line in harness_jsonl.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
            if isinstance(rec, dict) and "enforced_score" in rec:
                latest = rec
        except json.JSONDecodeError:
            continue
    if not latest:
        return {
            "enforced_score": None,
            "capability_score": None,
            "gap": None,
            "timestamp": None,
        }
    return {
        "enforced_score": latest.get("enforced_score"),
        "capability_score": latest.get("capability_score"),
        "gap": latest.get("gap"),
        "timestamp": latest.get("timestamp"),
    }


def harvest_bilateral_snapshot(
    project_root: Path,
    *,
    window_days: int = 90,
    as_of: str | None = None,
) -> dict[str, Any]:
    """Aggregate offline bilateral calibration telemetry across the repository."""
    root = Path(project_root).resolve()
    ref_date = (
        datetime.strptime(as_of[:10], "%Y-%m-%d").date()
        if as_of
        else datetime.now(timezone.utc).date()
    )
    as_of_str = ref_date.isoformat()

    cal_ledger = root / ".context" / "calibration" / "CALIBRATION_LEDGER.md"
    logs_dir = root / ".context" / "memories" / "session_logs"
    cal_status = get_calibration_status(
        ledger_path=cal_ledger,
        as_of=as_of_str,
        session_log_dir=logs_dir,
    )

    frames_path = root / DEFAULT_LEDGER
    if frames_path.exists():
        frame_scoring = score_frames(FrameLedger(frames_path).frames())
    else:
        frame_scoring = {"frames_opened": 0, "frames_resolved": 0, "mean_brier": None}

    receipts = audit_decision_receipts(root / ".athena" / "decision_receipts.jsonl")
    harness = read_latest_harness_score(root / ".context" / "telemetry" / "harness_score.jsonl")
    corpus = scan_session_corpus(logs_dir, window_days=window_days, as_of=ref_date)
    invocations = audit_invocation_telemetry(
        root / ".athena" / "invocations.jsonl",
        root / ".agent" / "workflows",
        root / ".agent" / "skills",
        window_days=window_days,
        as_of=ref_date,
    )
    retrieval = audit_retrieval_telemetry(root / ".agent" / "telemetry" / "retrieval_log.jsonl")

    substrates: dict[str, Any] = {}
    try:
        from athena.intelligence.substrate_calibration import load_substrate_registry

        sub_reg_path = root / ".context" / "calibration" / "SUBSTRATE_CALIBRATION.json"
        if sub_reg_path.exists():
            substrates = load_substrate_registry(sub_reg_path).get("substrates", {})
    except Exception:
        substrates = {}

    return {
        "as_of": as_of_str,
        "window_days": window_days,
        "calibration": {
            "status": cal_status.get("status"),
            "total": cal_status.get("total", 0),
            "resolved": cal_status.get("resolved", 0),
            "brier": cal_status.get("brier"),
            "shrinkage": cal_status.get("shrinkage"),
            "bilateral": cal_status.get("bilateral"),
            "pre_reg_warning_count": len(cal_status.get("pre_registration_warnings") or []),
            "pre_reg_fail_count": sum(
                1 for w in (cal_status.get("pre_registration_warnings") or []) if "[FAIL]" in w
            ),
        },
        "frames": {
            "opened": frame_scoring.get("frames_opened", 0),
            "resolved": frame_scoring.get("frames_resolved", 0),
            "mean_brier": frame_scoring.get("mean_brier"),
        },
        "decision_receipts": receipts,
        "harness": harness,
        "session_corpus": corpus,
        "invocations": invocations,
        "retrieval": retrieval,
        "substrates": substrates,
    }


def render_meta_learning_snapshot_md(snapshot: dict[str, Any]) -> str:
    """Render deterministic ASCII-only Markdown for META_LEARNING.md auto-snapshot."""
    as_of = snapshot.get("as_of", "unknown")
    cal = snapshot.get("calibration") or {}
    bil = cal.get("bilateral") or {}
    shrink = cal.get("shrinkage") or {}
    frames = snapshot.get("frames") or {}
    receipts = snapshot.get("decision_receipts") or {}
    harness = snapshot.get("harness") or {}
    corpus = snapshot.get("session_corpus") or {}
    inv = snapshot.get("invocations") or {}
    ret = snapshot.get("retrieval") or {}
    subs = snapshot.get("substrates") or {}

    brier_s = f"{cal['brier']:.4f}" if cal.get("brier") is not None else "n/a"
    k_s = f"{shrink['k']:.3f}" if shrink.get("k") is not None else "n/a"
    frame_brier_s = f"{frames['mean_brier']:.4f}" if frames.get("mean_brier") is not None else "n/a"
    enf_s = f"{harness['enforced_score']}" if harness.get("enforced_score") is not None else "n/a"
    cap_s = f"{harness['capability_score']}" if harness.get("capability_score") is not None else "n/a"
    gap_s = f"{harness['gap']}" if harness.get("gap") is not None else "n/a"
    lat_s = f"{ret['avg_latency_ms']} ms" if ret.get("avg_latency_ms") is not None else "n/a"

    lines = [
        _START_MARKER,
        f"## 10. Automated Bilateral Calibration Snapshot ({as_of})",
        "",
        f"> Harvested offline across `{corpus.get('total_sessions', 0)}` session logs "
        f"(`{corpus.get('active_dir_sessions', 0)}` active + `{corpus.get('archived_sessions', 0)}` archived). "
        "ASCII-only telemetry; zero fabricated priors.",
        "",
        "| Axis | Metric | Live Value |",
        "|:-----|:-------|:-----------|",
        f"| **Forecast Calibration** | Raw Brier / Shrinkage k / N | {brier_s} / {k_s} / n={cal.get('resolved', 0)} |",
        f"| **Bilateral Attribution** | Attributed / Unattributed | {bil.get('attributed_n', 0)} / {bil.get('unattributed_n', 0)} |",
        f"| **Pre-Reg Integrity** | [FAIL] Violations | {cal.get('pre_reg_fail_count', 0)} |",
        f"| **Frame Ledger** | Opened / Resolved / Mean Brier | {frames.get('opened', 0)} / {frames.get('resolved', 0)} / {frame_brier_s} |",
        f"| **Decision Receipts** | Non-void Real / Total | {receipts.get('non_void_real_count', 0)} / {receipts.get('total_receipts', 0)} |",
        f"| **Harness Score** | Enforced / Capability / Gap | {enf_s} / {cap_s} / {gap_s} |",
        f"| **Inventory Usage ({snapshot.get('window_days', 90)}d)** | Active / Total (Top-5 share) | {inv.get('active_in_window', 0)} / {inv.get('inventory_total', 0)} ({inv.get('top5_share_pct', 0.0)}%) |",
        f"| **Retrieval Health** | Sampled / Degraded Rate / Avg Latency | {ret.get('sampled_queries', 0)} / {ret.get('degraded_rate', 0.0):.2%} / {lat_s} |",
        "",
        f"### Window-over-Window Behavioral Signals ({corpus.get('window_days', 90)}d Recent n={corpus.get('recent_window_n', 0)} vs Prior n={corpus.get('prior_window_n', 0)})",
        "",
        "| Signal Family | Recent (/100) | Prior (/100) | Delta (/100) |",
        "|:--------------|--------------:|-------------:|-------------:|",
    ]
    for marker_name, m in (corpus.get("markers") or {}).items():
        lines.append(
            f"| `{marker_name}` | {m['recent_per_100']:.2f} | {m['prior_per_100']:.2f} | {m['delta_per_100']:+.2f} |"
        )

    if subs:
        lines.extend([
            "",
            "### Substrate Registry Summary",
            "",
            "| Substrate | Model | Last Eval | Recommended Shim |",
            "|:----------|:------|:----------|:-----------------|",
        ])
        for sub_name, info in sorted(subs.items()):
            lines.append(
                f"| `{sub_name}` | `{info.get('model', 'unknown')}` | "
                f"{info.get('last_eval_date', 'unknown')} | `{info.get('recommended_shim', 'nominal')}` |"
            )

    lines.append(_END_MARKER)
    return "\n".join(lines).replace("$", "USD ")


def update_meta_learning_file(meta_learning_path: Path, snapshot: dict[str, Any]) -> bool:
    """Idempotently update META_LEARNING.md frontmatter date and auto-snapshot block."""
    if not meta_learning_path.exists():
        return False

    original = meta_learning_path.read_text(encoding="utf-8")
    as_of = str(snapshot.get("as_of", datetime.now(timezone.utc).date().isoformat()))
    updated = re.sub(
        r"(?m)^(last_updated:\s*).*$",
        f"last_updated: '{as_of}'",
        original,
        count=1,
    )

    block = render_meta_learning_snapshot_md(snapshot)
    start_idx = updated.find(_START_MARKER)
    end_idx = updated.find(_END_MARKER)
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        after_end = end_idx + len(_END_MARKER)
        new_text = updated[:start_idx] + block + updated[after_end:]
    else:
        new_text = updated.rstrip() + "\n\n---\n\n" + block + "\n"

    if new_text == original:
        return False
    meta_learning_path.write_text(new_text, encoding="utf-8")
    return True
