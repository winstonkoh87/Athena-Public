"""Tests for athena.intelligence.bilateral_harvester."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))


def test_scan_session_corpus_window_deltas(tmp_path: Path) -> None:
    """scan_session_corpus counts active/archived sessions and window-over-window marker deltas."""
    from athena.intelligence.bilateral_harvester import scan_session_corpus

    logs_dir = tmp_path / "session_logs"
    archive_dir = logs_dir / "archive"
    archive_dir.mkdir(parents=True)

    # Recent (<=90d from 2026-12-08): 2 logs, both have pre-registered CAL-028, 1 has relief-exit
    (logs_dir / "2026-12-01-session-S1800.md").write_text(
        "Logged CAL-028 and noticed a relief-exit.", encoding="utf-8"
    )
    (logs_dir / "2026-11-15-session-S1700.md").write_text(
        "Verified CAL-028 with Solo #7.", encoding="utf-8"
    )
    # Prior (91..180d from 2026-12-08): 1 log with efficiency trap
    (archive_dir / "2026-08-01-session-S700.md").write_text(
        "Caught efficiency trap early.", encoding="utf-8"
    )
    # Outside 180d: counted in total, excluded from windows
    (archive_dir / "2026-01-10-session-01.md").write_text(
        "Old log with efficiency trap.", encoding="utf-8"
    )

    res = scan_session_corpus(logs_dir, window_days=90, as_of=date(2026, 12, 8))
    assert res["total_sessions"] == 4
    assert res["active_dir_sessions"] == 2
    assert res["archived_sessions"] == 2
    assert res["recent_window_n"] == 2
    assert res["prior_window_n"] == 1
    assert res["markers"]["pre_registered_calibration"]["recent_per_100"] == 100.0
    assert res["markers"]["efficiency_trap"]["prior_per_100"] == 100.0
    assert res["markers"]["efficiency_trap"]["delta_per_100"] == -100.0


def test_update_meta_learning_file_idempotent_and_ascii_safe(tmp_path: Path) -> None:
    """update_meta_learning_file preserves human prose, avoids '$', and is idempotent."""
    from athena.intelligence.bilateral_harvester import (
        harvest_bilateral_snapshot,
        update_meta_learning_file,
    )

    # Minimal synthetic repo
    (tmp_path / ".context" / "calibration").mkdir(parents=True)
    (tmp_path / ".context" / "memories" / "session_logs").mkdir(parents=True)
    (tmp_path / ".context" / "telemetry").mkdir(parents=True)
    (tmp_path / ".agent" / "workflows").mkdir(parents=True)
    (tmp_path / ".agent" / "skills").mkdir(parents=True)
    (tmp_path / ".agent" / "telemetry").mkdir(parents=True)
    (tmp_path / ".athena").mkdir(parents=True)

    meta_path = tmp_path / ".context" / "META_LEARNING.md"
    human_prose = (
        "---\n"
        "created: '2026-05-08'\n"
        "last_updated: '2026-06-28'\n"
        "---\n\n"
        "# META_LEARNING.md\n\n"
        "Human-authored section that MUST remain untouched.\n"
    )
    meta_path.write_text(human_prose, encoding="utf-8")

    snap = harvest_bilateral_snapshot(tmp_path, window_days=90, as_of="2026-12-08")
    changed_first = update_meta_learning_file(meta_path, snap)
    assert changed_first is True
    first_content = meta_path.read_text(encoding="utf-8")
    assert "last_updated: '2026-12-08'" in first_content
    assert "Human-authored section that MUST remain untouched." in first_content
    assert "<!-- AUTO_BILATERAL_SNAPSHOT_START -->" in first_content
    assert "$" not in first_content

    changed_second = update_meta_learning_file(meta_path, snap)
    assert changed_second is False
    assert meta_path.read_text(encoding="utf-8") == first_content


def test_harvester_handles_missing_files_and_parses_telemetry(tmp_path: Path) -> None:
    """Telemetry auditors degrade safely on missing files and parse valid JSONL."""
    from athena.intelligence.bilateral_harvester import (
        audit_decision_receipts,
        audit_retrieval_telemetry,
        read_latest_harness_score,
    )

    assert audit_retrieval_telemetry(tmp_path / "missing.jsonl")["sampled_queries"] == 0
    assert audit_decision_receipts(tmp_path / "missing.jsonl")["total_receipts"] == 0
    assert read_latest_harness_score(tmp_path / "missing.jsonl")["enforced_score"] is None

    ret_file = tmp_path / "retrieval.jsonl"
    ret_file.write_text(
        json.dumps({"quality": "hit", "degraded_recall": False, "latency_ms": 100}) + "\n"
        + "not-json\n"
        + json.dumps({"quality": "degraded", "degraded_recall": True, "latency_ms": 300}) + "\n",
        encoding="utf-8",
    )
    ret = audit_retrieval_telemetry(ret_file)
    assert ret["sampled_queries"] == 2
    assert ret["degraded_rate"] == 0.5
    assert ret["avg_latency_ms"] == 200.0


def test_audit_invocation_telemetry_top5_share_and_empty(tmp_path: Path) -> None:
    """audit_invocation_telemetry guards empty logs and computes top-5 window share accurately."""
    from athena.intelligence.bilateral_harvester import audit_invocation_telemetry

    wf_dir = tmp_path / "workflows"
    skills_dir = tmp_path / "skills"
    wf_dir.mkdir()
    (skills_dir / "alpha").mkdir(parents=True)
    (skills_dir / "alpha" / "SKILL.md").write_text("# alpha", encoding="utf-8")
    inv_path = tmp_path / "invocations.jsonl"

    empty = audit_invocation_telemetry(
        inv_path, wf_dir, skills_dir, window_days=30, as_of=date(2026, 12, 11)
    )
    assert empty["window_invocations"] == 0
    assert empty["top5_share_pct"] == 0.0
    assert empty["top_items"] == []
    assert empty["zero_in_window"] == 1

    entries = (
        [("skill", "alpha")] * 5
        + [("workflow", "plan")] * 4
        + [("workflow", "audit")] * 3
        + [("workflow", "research")] * 2
        + [("workflow", "brief")] * 1
        + [("workflow", "do")] * 1
    )
    lines = [
        json.dumps({"type": kind, "name": name, "timestamp": "2026-12-10T10:00:00+00:00"})
        for kind, name in entries
    ]
    lines.append(
        json.dumps({"type": "workflow", "name": "stale", "timestamp": "2026-01-01T00:00:00+00:00"})
    )
    inv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    res = audit_invocation_telemetry(
        inv_path, wf_dir, skills_dir, window_days=30, as_of=date(2026, 12, 11)
    )
    assert res["total_invocations"] == 17
    assert res["window_invocations"] == 16
    assert res["top5_share_pct"] == 93.75
    assert len(res["top_items"]) == 5
    assert res["top_items"][0] == {"type": "skill", "name": "alpha", "window_count": 5}
    assert res["active_in_window"] == 1
    assert res["zero_in_window"] == 0
