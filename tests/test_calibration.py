"""Tests for athena.intelligence.calibration and MCP calibration_status."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))


def test_calibration_unconfigured_missing_ledger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from athena.intelligence.calibration import get_calibration_status

    missing = tmp_path / "missing_CALIBRATION_LEDGER.md"
    monkeypatch.setenv("ATHENA_CAL_LEDGER_PATH", str(missing))
    res = get_calibration_status()
    assert res["status"] == "unconfigured"
    assert res["resolved"] == 0
    assert res["brier"] is None
    assert res["overdue_ids"] == []


def test_calibration_scores_brier_overdue_and_domains(tmp_path: Path) -> None:
    from athena.intelligence.calibration import (
        format_calibration_report,
        get_calibration_status,
    )

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    ledger.write_text(
        """# Calibration Ledger

### CAL-001
- **Claim**: Feature A launches on schedule
- **Probability**: 0.80
- **Deadline**: 2026-01-10
- **Domain**: technical
- **Source**: session 2026-01-01
- **Outcome**: true
- **Resolved**: 2026-01-11

### CAL-002
- **Claim**: Trade B clears target
- **Probability**: 0.80
- **Deadline**: 2026-01-15
- **Domain**: trading
- **Source**: session 2026-01-02
- **Outcome**: false
- **Resolved**: 2026-01-16

### CAL-003
- **Claim**: Overdue unresolved prediction
- **Probability**: 0.60
- **Deadline**: 2026-02-01
- **Domain**: career
- **Source**: session 2026-01-20
- **Outcome**: pending
- **Resolved**: -

### CAL-004
- **Claim**: Future pending prediction
- **Probability**: 0.70
- **Deadline**: 2099-12-31
- **Domain**: technical
- **Source**: session 2026-02-01
- **Outcome**: pending
- **Resolved**: -
""",
        encoding="utf-8",
    )

    res = get_calibration_status(ledger_path=ledger, as_of="2026-11-19")
    assert res["status"] == "ok"
    assert res["total"] == 4
    assert res["resolved"] == 2
    assert res["pending"] == 2
    # ((0.8-1)^2 + (0.8-0)^2) / 2 = (0.04 + 0.64) / 2 = 0.34
    assert res["brier"] == pytest.approx(0.34, abs=1e-4)
    assert res["overdue_ids"] == ["CAL-003"]
    assert res["upcoming_ids"] == ["CAL-004"]
    assert res["by_domain"]["technical"]["brier"] == pytest.approx(0.04, abs=1e-4)
    assert res["by_domain"]["trading"]["brier"] == pytest.approx(0.64, abs=1e-4)

    report = format_calibration_report(res)
    assert "ATHENA CALIBRATION REPORT" in report
    assert "CAL-003" in report
    assert "$" not in report


def test_mcp_calibration_status_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from athena.core.permissions import TOOL_REGISTRY, get_permissions
    from athena.mcp_server import calibration_status

    assert "calibration_status" in TOOL_REGISTRY
    perms = get_permissions()
    perms.set_secret_mode(False)

    missing = tmp_path / "none.md"
    monkeypatch.setenv("ATHENA_CAL_LEDGER_PATH", str(missing))

    fn = getattr(calibration_status, "fn", calibration_status)
    out = fn()
    assert isinstance(out, dict)
    assert out["status"] == "unconfigured"
    assert "brier" in out


def test_fit_linear_shrinkage_overconfident_data() -> None:
    from athena.intelligence.calibration import fit_linear_shrinkage

    preds = [
        {"probability": 0.90, "outcome": "true" if i < 7 else "false"}
        for i in range(10)
    ]
    # (0.9 - 0.5) = 0.4; mean(actual - 0.5) = 0.7 - 0.5 = 0.2 -> optimal k = 0.2 / 0.4 = 0.5
    fit = fit_linear_shrinkage(preds)
    assert fit["k"] == pytest.approx(0.5, abs=1e-4)
    assert fit["shrunk_brier"] < fit["raw_brier"]
    assert fit["n"] == 10
    assert fit["sample_reliable"] is False


def test_fit_linear_shrinkage_well_calibrated_and_reliable_n() -> None:
    from athena.intelligence.calibration import MIN_RELIABLE_N, fit_linear_shrinkage

    assert MIN_RELIABLE_N == 30
    # 30 predictions at 0.80 with exactly 24 hits (80% hit rate) -> k == 1.0
    preds = [
        {"probability": 0.80, "outcome": "true" if i < 24 else "false"}
        for i in range(30)
    ]
    fit = fit_linear_shrinkage(preds)
    assert fit["k"] == pytest.approx(1.0, abs=1e-4)
    assert fit["n"] == 30
    assert fit["sample_reliable"] is True


def test_fit_linear_shrinkage_constant_half_edge_case() -> None:
    from athena.intelligence.calibration import fit_linear_shrinkage

    preds = [{"probability": 0.50, "outcome": "true"}, {"probability": 0.50, "outcome": "false"}]
    fit = fit_linear_shrinkage(preds)
    assert fit["k"] == 1.0
    assert fit["n"] == 2
    assert fit["sample_reliable"] is False


def test_format_calibration_report_shows_shrinkage_and_low_n_caveat(tmp_path: Path) -> None:
    from athena.intelligence.calibration import (
        format_calibration_report,
        get_calibration_status,
    )

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    ledger.write_text(
        """# Calibration Ledger

### CAL-001
- **Claim**: Overconfident claim A
- **Probability**: 0.90
- **Deadline**: 2026-01-10
- **Domain**: technical
- **Outcome**: true
- **Resolved**: 2026-01-11

### CAL-002
- **Claim**: Overconfident claim B
- **Probability**: 0.90
- **Deadline**: 2026-01-15
- **Domain**: technical
- **Outcome**: false
- **Resolved**: 2026-01-16
""",
        encoding="utf-8",
    )
    res = get_calibration_status(ledger_path=ledger, as_of="2026-11-28")
    assert res["sample_reliable"] is False
    assert res["shrinkage"]["k"] == pytest.approx(0.0, abs=1e-4)

    report = format_calibration_report(res)
    assert "$" not in report
    assert "Shrinkage k" in report
    assert "n=2 < 30" in report


def test_frame_open_emits_non_breaking_overconfidence_advisory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from athena.core.permissions import get_permissions
    from athena.intelligence import frame_ledger
    from athena.mcp_server import frame_open

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    ledger.write_text(
        """# Calibration Ledger

### CAL-001
- **Claim**: Overconfident claim A
- **Probability**: 0.90
- **Deadline**: 2026-01-10
- **Domain**: technical
- **Outcome**: true
- **Resolved**: 2026-01-11

### CAL-002
- **Claim**: Overconfident claim B
- **Probability**: 0.90
- **Deadline**: 2026-01-15
- **Domain**: technical
- **Outcome**: false
- **Resolved**: 2026-01-16
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("ATHENA_CAL_LEDGER_PATH", str(ledger))
    monkeypatch.setattr(frame_ledger, "DEFAULT_LEDGER", tmp_path / "frames.jsonl")

    perms = get_permissions()
    perms.set_secret_mode(False)

    fn = getattr(frame_open, "fn", frame_open)
    payload = json.dumps({
        "literal_request": "Ship calibration advisory test",
        "candidate_reframe": "Attach non-blocking overconfidence warning at high priors",
        "discriminating_test": "Verify frame_open returns ok=True with DEC-140 advisory",
        "review_date": "2026-12-31",
        "reframe_prior": 0.85,
        "reversibility": 4,
    })
    out = fn(payload, session="test-cal", lite=True)
    assert out["ok"] is True
    assert "overconfidence_advisory" in out
    adv = out["overconfidence_advisory"]
    assert adv["max_prior"] == pytest.approx(0.85, abs=1e-4)
    assert "DEC-140" in adv["message"]


def test_format_calibration_report_emits_overconfidence_advisory(tmp_path: Path) -> None:
    from athena.intelligence.calibration import (
        format_calibration_report,
        get_calibration_status,
    )

    miscal_ledger = tmp_path / "miscal.md"
    miscal_ledger.write_text(
        """# Calibration Ledger

### CAL-001
- **Claim**: Overconfident miss 1
- **Probability**: 0.90
- **Deadline**: 2026-01-10
- **Domain**: technical
- **Source**: session 2026-01-01
- **Outcome**: false
- **Resolved**: 2026-01-11

### CAL-002
- **Claim**: Overconfident miss 2
- **Probability**: 0.80
- **Deadline**: 2026-01-15
- **Domain**: technical
- **Source**: session 2026-01-02
- **Outcome**: false
- **Resolved**: 2026-01-16
""",
        encoding="utf-8",
    )
    miscal_report = format_calibration_report(get_calibration_status(ledger_path=miscal_ledger, as_of="2026-12-07"))
    assert "OVERCONFIDENCE ADVISORY" in miscal_report
    assert "$" not in miscal_report

    good_ledger = tmp_path / "good.md"
    good_ledger.write_text(
        """# Calibration Ledger

### CAL-001
- **Claim**: Calibrated hit
- **Probability**: 0.80
- **Deadline**: 2026-01-10
- **Domain**: technical
- **Source**: session 2026-01-01
- **Outcome**: true
- **Resolved**: 2026-01-11
""",
        encoding="utf-8",
    )
    good_report = format_calibration_report(get_calibration_status(ledger_path=good_ledger, as_of="2026-12-07"))
    # At 0.80 actual 1.00 (gap 0.20) vs 0.80: wait - use 0.70 or check well-calibrated bucket (0.8 with 4/5 = 0.80)
    # Use 5 entries at 0.80 (4 true, 1 false -> actual 0.80, gap 0.00)
    good_ledger.write_text(
        "\n".join(
            [
                "# Calibration Ledger",
                *[
                    f"\n### CAL-00{i}\n- **Claim**: Item {i}\n- **Probability**: 0.80\n- **Deadline**: 2026-01-10\n- **Domain**: technical\n- **Source**: session 2026-01-01\n- **Outcome**: {'true' if i < 5 else 'false'}\n- **Resolved**: 2026-01-11\n"
                    for i in range(1, 6)
                ],
            ]
        ),
        encoding="utf-8",
    )
    good_report = format_calibration_report(get_calibration_status(ledger_path=good_ledger, as_of="2026-12-07"))
    assert "OVERCONFIDENCE ADVISORY" not in good_report


def test_validate_pre_registration_exact_session_matching(tmp_path: Path) -> None:
    """S583 must NOT match S1583; slugged and archived logs must resolve accurately."""
    from athena.intelligence.calibration import validate_pre_registration

    log_dir = tmp_path / "session_logs"
    archive_dir = log_dir / "archive"
    archive_dir.mkdir(parents=True)

    (log_dir / "2026-07-06-session-S583.md").write_text("# S583", encoding="utf-8")
    (log_dir / "2026-11-07-session-S1583.md").write_text("# S1583", encoding="utf-8")
    (log_dir / "2026-09-02-session-S871-underspecified-opt.md").write_text("# S871", encoding="utf-8")
    (archive_dir / "2026-03-01-session-S100.md").write_text("# S100", encoding="utf-8")

    preds = [
        {"id": "CAL-004", "outcome": "false", "source_session": "S583", "resolved_date": "2026-08-06"},
        {"id": "CAL-013", "outcome": "true", "source_session": "S871", "resolved_date": "2026-09-30"},
        {"id": "CAL-099", "outcome": "true", "source_session": "S100", "resolved_date": "2026-03-10"},
    ]
    warnings = validate_pre_registration(preds, session_log_dir=log_dir)
    assert warnings == []


def test_bilateral_attribution_and_substrate_scores(tmp_path: Path) -> None:
    """parse_ledger and compute_bilateral_scores track operator vs AI priors and substrates."""
    from athena.intelligence.calibration import get_calibration_status

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    lines = ["# Calibration Ledger", "## Active Predictions", "## Resolved Predictions"]
    # 5 trading entries where operator (0.80) beats AI (0.40) on 5 hits
    for i in range(1, 6):
        lines.append(
            f"\n### CAL-00{i}\n- **Claim**: Trade {i}\n- **Probability**: 0.70\n"
            "- **Operator_Probability**: 0.80\n- **AI_Probability**: 0.40\n"
            "- **Origin**: operator\n- **Substrate**: gemini\n"
            "- **Deadline**: 2026-11-10\n- **Domain**: trading\n"
            "- **Source**: 2026-11-01\n- **Outcome**: true\n- **Resolved**: 2026-11-11\n"
        )
    # 5 technical entries where AI (0.20) beats operator (0.80) on 5 misses
    for i in range(6, 11):
        lines.append(
            f"\n### CAL-0{i:02d}\n- **Claim**: Tech {i}\n- **Probability**: 0.50\n"
            "- **Operator_Probability**: 0.80\n- **AI_Probability**: 0.20\n"
            "- **Origin**: joint\n- **Substrate**: claude\n"
            "- **Deadline**: 2026-11-10\n- **Domain**: technical\n"
            "- **Source**: 2026-11-01\n- **Outcome**: false\n- **Resolved**: 2026-11-11\n"
        )
    ledger.write_text("\n".join(lines), encoding="utf-8")

    status = get_calibration_status(ledger_path=ledger, as_of="2026-12-08")
    bil = status["bilateral"]
    assert bil["attributed_n"] == 10
    assert bil["unattributed_n"] == 0
    assert bil["disagreement_n"] == 10
    assert bil["operator_wins"] == 5
    assert bil["ai_wins"] == 5
    assert bil["ties"] == 0
    assert bil["operator_brier"] == pytest.approx(0.34, abs=1e-4)
    assert bil["ai_brier"] == pytest.approx(0.20, abs=1e-4)
    assert bil["by_domain"]["trading"]["recommended_posture"] == "operator_ground_lead"
    assert bil["by_domain"]["technical"]["recommended_posture"] == "ai_pushback_high"
    assert set(bil["by_substrate"].keys()) == {"claude", "gemini"}
    assert bil["by_substrate"]["gemini"]["resolved"] == 5


def test_apply_shrinkage_and_calibrate_probability_domain_fallback(tmp_path: Path) -> None:
    """calibrate_probability uses domain k when n>=5 and global k when domain n<5."""
    from athena.intelligence.calibration import (
        apply_shrinkage,
        calibrate_probability,
        get_calibration_status,
    )

    assert apply_shrinkage(0.90, 0.50) == pytest.approx(0.70, abs=1e-4)
    assert apply_shrinkage(1.50, 1.00) == 1.0

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    blocks = ["# Calibration Ledger"]
    # 5 technical entries -> k = 0.0 (0.90 vs 0.5 hit rate -> 0.5 - 0.5 = 0)
    for i in range(1, 6):
        outcome = "true" if i <= 2 else "false"
        blocks.append(
            f"\n### CAL-00{i}\n- **Claim**: T{i}\n- **Probability**: 0.90\n"
            f"- **Domain**: technical\n- **Source**: 2026-11-01\n- **Outcome**: {outcome}\n- **Resolved**: 2026-11-02\n"
        )
    # 2 trading entries -> n<5 so falls back to global k
    for i in range(6, 8):
        blocks.append(
            f"\n### CAL-00{i}\n- **Claim**: Tr{i}\n- **Probability**: 0.90\n"
            "- **Domain**: trading\n- **Source**: 2026-11-01\n- **Outcome**: true\n- **Resolved**: 2026-11-02\n"
        )
    ledger.write_text("\n".join(blocks), encoding="utf-8")
    status = get_calibration_status(ledger_path=ledger, as_of="2026-12-08")

    dom_cal = calibrate_probability(0.90, domain="technical", status=status)
    assert dom_cal["shrinkage_source"] == "domain"
    assert dom_cal["k"] == pytest.approx(0.0, abs=1e-4)
    assert dom_cal["calibrated_prob"] == pytest.approx(0.50, abs=1e-4)
    assert dom_cal["overconfidence_alert"] is True

    fb_cal = calibrate_probability(0.90, domain="trading", status=status)
    assert fb_cal["shrinkage_source"] == "global"
    assert fb_cal["n"] == 7


def test_append_prediction_round_trip(tmp_path: Path) -> None:
    """append_prediction assigns monotonic CAL-NNN IDs and parses cleanly."""
    from athena.intelligence.calibration import append_prediction, parse_ledger

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    ledger.write_text(
        "# Calibration Ledger\n\n## Active Predictions\n\n<!-- TEMPLATE\n### CAL-XXX\n-->\n\n## Resolved Predictions\n",
        encoding="utf-8",
    )
    id1 = append_prediction(
        ledger,
        claim="First bilateral claim",
        probability=0.75,
        deadline="2026-12-31",
        domain="technical",
        rationale="Unit test",
        source="manual probe",
        operator_probability=0.80,
        ai_probability=0.65,
        origin="joint",
        substrate="gemini",
    )
    id2 = append_prediction(
        ledger,
        claim="Second claim",
        probability=0.60,
        deadline="2026-12-31",
        domain="trading",
        rationale="Unit test 2",
        source="S1862",
    )
    assert id1 == "CAL-001"
    assert id2 == "CAL-002"
    parsed = parse_ledger(ledger)
    assert len(parsed) == 2
    by_id = {p["id"]: p for p in parsed}
    assert by_id["CAL-001"]["operator_probability"] == pytest.approx(0.80)
    assert by_id["CAL-001"]["ai_probability"] == pytest.approx(0.65)
    assert by_id["CAL-001"]["substrate"] == "gemini"
    assert "$" not in ledger.read_text(encoding="utf-8")


def test_decision_screen_emits_calibration_shrinkage_when_confident(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """decision_screen with confidence>=0.75 attaches calibration dict and ASCII shrinkage line."""
    import json
    from unittest.mock import patch

    from athena.core.permissions import get_permissions
    from athena.mcp_server import decision_screen

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    ledger.write_text(
        "\n".join([
            "# Calibration Ledger",
            "### CAL-001\n- **Claim**: Hit\n- **Probability**: 0.90\n- **Domain**: trading\n- **Outcome**: true\n- **Resolved**: 2026-11-01",
            "### CAL-002\n- **Claim**: Miss\n- **Probability**: 0.90\n- **Domain**: trading\n- **Outcome**: false\n- **Resolved**: 2026-11-02",
        ]),
        encoding="utf-8",
    )
    monkeypatch.setenv("ATHENA_CAL_LEDGER_PATH", str(ledger))
    get_permissions().set_secret_mode(False)

    fn = getattr(decision_screen, "fn", decision_screen)
    payload = json.dumps({
        "domain": "trading",
        "mev": 500.0,
        "eu": 100.0,
        "eo": 50.0,
    })
    with patch(
        "athena.intelligence.gto_engine.log_decision_receipt",
        return_value={"receipt_id": "GTO-TEST", "verdict": "POSITIVE_EEV", "top": "execute"},
    ):
        out = fn(action="eev", payload_json=payload, confidence=0.85)
    assert "calibration" in out
    assert out["calibration"]["overconfidence_alert"] is True
    assert out["calibration"]["calibrated_prob"] == pytest.approx(0.5, abs=1e-4)
    assert "DEC-140" in out["ascii_table"]
    cal_lines = [ln for ln in out["ascii_table"].splitlines() if "calibration:" in ln]
    assert len(cal_lines) == 1
    assert "$" not in cal_lines[0]


def test_context_gate_injects_calibration_shrinkage_on_decision_not_system_knowledge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """context_gate injects CALIBRATION SHRINKAGE (DEC-140) on PERSONALISED_DECISION when Brier>0.25."""
    from unittest.mock import patch

    from athena.core.permissions import get_permissions
    from athena.mcp_server import context_gate, reset_context_gate_session_state

    ledger = tmp_path / "CALIBRATION_LEDGER.md"
    ledger.write_text(
        "\n".join([
            "# Calibration Ledger",
            "### CAL-001\n- **Claim**: Miss 1\n- **Probability**: 0.90\n- **Domain**: trading\n- **Outcome**: false\n- **Resolved**: 2026-11-01",
            "### CAL-002\n- **Claim**: Miss 2\n- **Probability**: 0.80\n- **Domain**: trading\n- **Outcome**: false\n- **Resolved**: 2026-11-02",
        ]),
        encoding="utf-8",
    )
    monkeypatch.setenv("ATHENA_CAL_LEDGER_PATH", str(ledger))
    get_permissions().set_secret_mode(False)

    fn = getattr(context_gate, "fn", context_gate)
    fake_search = {"results": []}

    reset_context_gate_session_state()
    with patch("athena.tools.search.run_search", return_value=fake_search):
        dec_out = fn("Should I accept this client rate or trade this setup?", limit=3, web=False)
    assert dec_out["intent"] == "PERSONALISED_DECISION"
    assert dec_out["calibration_guard"] is not None
    assert "CALIBRATION SHRINKAGE (DEC-140)" in dec_out["directive"]

    reset_context_gate_session_state()
    with patch("athena.tools.search.run_search", return_value=fake_search):
        sys_out = fn("How does classify_query_intent work in search.py?", limit=3, web=False)
    assert sys_out["intent"] == "SYSTEM_KNOWLEDGE"
    assert sys_out["calibration_guard"] is None
    assert "CALIBRATION SHRINKAGE (DEC-140)" not in sys_out["directive"]
