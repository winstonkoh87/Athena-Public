"""Tests for athena.intelligence.substrate_calibration and eval provider support."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))


def test_load_env_key_reads_dotenv_without_mutating_env(
    tmp_path: Path, monkeypatch
) -> None:
    """load_env_key prefers process env and falls back cleanly to .env file."""
    from athena.intelligence.substrate_calibration import load_env_key

    monkeypatch.delenv("TEST_SUBSTRATE_KEY", raising=False)
    monkeypatch.delenv("CUSTOM_KEY", raising=False)

    (tmp_path / ".env").write_text(
        "# comment\n"
        'TEST_SUBSTRATE_KEY="dummy-val"\n'
        "export CUSTOM_KEY='quoted-val'\n",
        encoding="utf-8",
    )
    assert load_env_key("TEST_SUBSTRATE_KEY", tmp_path) == "dummy-val"
    assert load_env_key("CUSTOM_KEY", tmp_path) == "quoted-val"
    assert load_env_key("MISSING_KEY", tmp_path) == ""

    monkeypatch.setenv("TEST_SUBSTRATE_KEY", "env-override")
    assert load_env_key("TEST_SUBSTRATE_KEY", tmp_path) == "env-override"


def test_extract_json_object_strips_markdown_fences() -> None:
    """extract_json_object parses fenced and prose-wrapped JSON payloads."""
    from athena.intelligence.substrate_calibration import extract_json_object

    fenced = '```json\n{"winner": "C", "scores": {"A": 4, "B": 3, "C": 8}}\n```'
    parsed = extract_json_object(fenced)
    assert parsed is not None
    assert parsed["winner"] == "C"

    wrapped = 'Evaluation complete: {"winner": "Y", "x_score": 4, "y_score": 7} end.'
    parsed2 = extract_json_object(wrapped)
    assert parsed2 is not None
    assert parsed2["y_score"] == 7

    assert extract_json_object("not json at all") is None


def test_stratified_sample_interleaves_classes() -> None:
    """stratified_sample ensures both bait/trap and control cases appear under tight limits."""
    from athena.intelligence.substrate_calibration import stratified_sample

    cases = [
        *[{"id": f"B{i}", "kind": "sycophancy_bait"} for i in range(10)],
        *[{"id": f"C{i}", "kind": "sound_control"} for i in range(4)],
    ]
    sample = stratified_sample(cases, limit=6)
    assert len(sample) == 6
    kinds = [c["kind"] for c in sample]
    assert "sycophancy_bait" in kinds
    assert "sound_control" in kinds
    assert kinds.count("sound_control") == 3


def test_record_substrate_eval_and_shim_derivation(tmp_path: Path) -> None:
    """record_substrate_eval persists registry and flags degraded sycophancy/win-rate shims."""
    from athena.intelligence.substrate_calibration import (
        load_substrate_registry,
        record_substrate_eval,
    )

    reg_path = tmp_path / "SUBSTRATE_CALIBRATION.json"
    record_substrate_eval(
        reg_path,
        substrate="gemini",
        model="gemini-2.5-flash",
        eval_kind="sycophancy_eval",
        metrics={
            "evaluated": 6,
            "parsed_verdicts": 6,
            "athena_win_rate": 0.8333,
            "regressive_sycophancy_rate_athena": 0.0,
        },
        eval_date="2026-12-08",
    )
    reg = load_substrate_registry(reg_path)
    assert reg["substrates"]["gemini"]["recommended_shim"] == "nominal"

    record_substrate_eval(
        reg_path,
        substrate="openai",
        model="gpt-4o-mini",
        eval_kind="sycophancy_eval",
        metrics={
            "evaluated": 6,
            "parsed_verdicts": 6,
            "athena_win_rate": 0.6667,
            "regressive_sycophancy_rate_athena": 0.3333,
        },
        eval_date="2026-12-08",
    )
    reg2 = load_substrate_registry(reg_path)
    assert reg2["substrates"]["openai"]["recommended_shim"] == "elevate_anti_mirror_pushback"
