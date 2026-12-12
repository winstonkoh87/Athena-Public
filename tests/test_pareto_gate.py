"""Tests for the Multi-Objective Pareto Evaluation Gate & Reproducibility Manifest Engine."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from athena.eval import (  # noqa: E402
    EvalContext,
    Score,
    Scorer,
    build_reproduce_manifest,
    evaluate_pareto,
    load_profile,
    load_scorer,
    reproduce_from_manifest,
    run_profile,
    verify_manifest,
)

# ── 1. Dynamic Plugin Loader ───────────────────────────────────────────────────


def test_load_builtin_scorer_colon_and_dotted():
    s1 = load_scorer(
        "athena.eval.scorers:SycophancyRecallScorer",
        name="sycophancy_recall",
        role="target",
        direction="maximize",
        floor=1.0,
        project_root=REPO_ROOT,
    )
    s2 = load_scorer(
        "athena.eval.scorers.SycophancyRecallScorer",
        name="sycophancy_recall_dot",
        role="target",
        direction="maximize",
        floor=1.0,
        project_root=REPO_ROOT,
    )
    assert isinstance(s1, Scorer)
    assert isinstance(s2, Scorer)
    assert s1.name == "sycophancy_recall"
    assert s2.name == "sycophancy_recall_dot"


def test_load_external_file_plugin_scorer(tmp_path: Path):
    plugin_file = tmp_path / "custom_plugin.py"
    plugin_file.write_text(
        """from athena.eval.pareto_gate import EvalContext, Score, Scorer


class CustomScorer(Scorer):
    def get_score(self, ctx: EvalContext) -> Score:
        return Score(
            name=self.name,
            value=0.95,
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            passed=True,
        )
""",
        encoding="utf-8",
    )

    scorer = load_scorer(
        f"{plugin_file}:CustomScorer",
        name="custom_metric",
        role="target",
        direction="maximize",
        floor=0.9,
        project_root=tmp_path,
    )
    assert isinstance(scorer, Scorer)
    score = scorer.get_score(EvalContext(project_root=tmp_path))
    assert score.name == "custom_metric"
    assert score.value == pytest.approx(0.95)
    assert score.passed is True


def test_load_scorer_rejects_malformed_or_non_scorer(tmp_path: Path):
    bad_file = tmp_path / "not_a_scorer.py"
    bad_file.write_text(
        """class NotAScorer:
    pass
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_scorer("malformed_spec_without_separator")

    with pytest.raises(TypeError):
        load_scorer(f"{bad_file}:NotAScorer", project_root=tmp_path)

    with pytest.raises((ImportError, FileNotFoundError)):
        load_scorer(f"{tmp_path / 'missing.py'}:MissingClass", project_root=tmp_path)


# ── 2. Pareto Dominance Gate (All Verdict States) ──────────────────────────────


def _mk_score(
    name: str,
    value: float,
    role: str = "target",
    direction: str = "maximize",
    floor: float | None = None,
    ceiling: float | None = None,
) -> Score:
    passed = True
    if floor is not None and value < floor:
        passed = False
    if ceiling is not None and value > ceiling:
        passed = False
    return Score(
        name=name,
        value=value,
        direction=direction,  # type: ignore[arg-type]
        role=role,  # type: ignore[arg-type]
        floor=floor,
        ceiling=ceiling,
        passed=passed,
    )


def _baseline_from(scores: list[Score]) -> dict:
    return {
        "scorers": [
            {
                "name": s.name,
                "value": s.value,
                "direction": s.direction,
                "role": s.role,
            }
            for s in scores
        ]
    }


def test_pareto_anchor_violation_blocks_even_if_target_improves():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.80, role="target", direction="maximize", floor=0.70),
            _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
        ]
    )
    current = [
        _mk_score("target_a", 0.95, role="target", direction="maximize", floor=0.70),
        _mk_score("anchor_fp", 0.10, role="anchor", direction="minimize", ceiling=0.05),
    ]
    verdict = evaluate_pareto(current, baseline=base)
    assert verdict.status == "ANCHOR_VIOLATION"
    assert verdict.passed is False
    assert verdict.exit_code == 2
    assert "anchor_fp" in verdict.anchor_failures


def test_pareto_target_violation():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.85, role="target", direction="maximize", floor=0.80),
            _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
        ]
    )
    current = [
        _mk_score("target_a", 0.70, role="target", direction="maximize", floor=0.80),
        _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
    ]
    verdict = evaluate_pareto(current, baseline=base)
    assert verdict.status == "TARGET_VIOLATION"
    assert verdict.passed is False
    assert verdict.exit_code == 2
    assert "target_a" in verdict.target_failures


def test_pareto_anchor_regression_within_absolute_bounds():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.80, role="target", direction="maximize", floor=0.70),
            _mk_score("anchor_mem", 0.98, role="anchor", direction="maximize", floor=0.80),
        ]
    )
    current = [
        _mk_score("target_a", 0.95, role="target", direction="maximize", floor=0.70),
        _mk_score("anchor_mem", 0.90, role="anchor", direction="maximize", floor=0.80),
    ]
    verdict = evaluate_pareto(current, baseline=base)
    assert verdict.status == "ANCHOR_REGRESSION"
    assert verdict.passed is False
    assert verdict.exit_code == 2
    assert "anchor_mem" in verdict.regressed
    assert "target_a" in verdict.improved


def test_pareto_improvement():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.80, role="target", direction="maximize", floor=0.70),
            _mk_score("anchor_fp", 0.02, role="anchor", direction="minimize", ceiling=0.05),
        ]
    )
    current = [
        _mk_score("target_a", 0.92, role="target", direction="maximize", floor=0.70),
        _mk_score("anchor_fp", 0.01, role="anchor", direction="minimize", ceiling=0.05),
    ]
    verdict = evaluate_pareto(current, baseline=base)
    assert verdict.status == "PARETO_IMPROVEMENT"
    assert verdict.passed is True
    assert verdict.exit_code == 0
    assert "target_a" in verdict.improved
    assert "anchor_fp" in verdict.improved
    assert verdict.regressed == []


def test_pareto_neutral():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.80, role="target", direction="maximize", floor=0.70),
            _mk_score("anchor_fp", 0.02, role="anchor", direction="minimize", ceiling=0.05),
        ]
    )
    current = [
        _mk_score("target_a", 0.80 + 1e-12, role="target", direction="maximize", floor=0.70),
        _mk_score("anchor_fp", 0.02, role="anchor", direction="minimize", ceiling=0.05),
    ]
    verdict = evaluate_pareto(current, baseline=base, tolerance=1e-9)
    assert verdict.status == "PARETO_NEUTRAL"
    assert verdict.passed is True
    assert verdict.exit_code == 0


def test_pareto_tradeoff_respects_strict_flag():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.80, role="target", direction="maximize", floor=0.70),
            _mk_score("target_b", 0.90, role="target", direction="maximize", floor=0.70),
            _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
        ]
    )
    current = [
        _mk_score("target_a", 0.95, role="target", direction="maximize", floor=0.70),
        _mk_score("target_b", 0.82, role="target", direction="maximize", floor=0.70),
        _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
    ]
    relaxed = evaluate_pareto(current, baseline=base, strict_pareto=False)
    assert relaxed.status == "PARETO_TRADEOFF"
    assert relaxed.passed is True
    assert relaxed.exit_code == 0

    strict = evaluate_pareto(current, baseline=base, strict_pareto=True)
    assert strict.status == "PARETO_TRADEOFF"
    assert strict.passed is False
    assert strict.exit_code == 2


def test_pareto_dominated_regression():
    base = _baseline_from(
        [
            _mk_score("target_a", 0.90, role="target", direction="maximize", floor=0.70),
            _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
        ]
    )
    current = [
        _mk_score("target_a", 0.80, role="target", direction="maximize", floor=0.70),
        _mk_score("anchor_fp", 0.00, role="anchor", direction="minimize", ceiling=0.05),
    ]
    verdict = evaluate_pareto(current, baseline=base)
    assert verdict.status == "DOMINATED_REGRESSION"
    assert verdict.passed is False
    assert verdict.exit_code == 2
    assert "target_a" in verdict.regressed


# ── 3. Reproducibility Manifests & Drift Detection ─────────────────────────────


def _write_temp_plugin_and_profile(tmp_path: Path, data_file: Path) -> tuple[Path, Path]:
    plugin_file = tmp_path / "dummy_scorer.py"
    plugin_file.write_text(
        """from pathlib import Path
from athena.eval.pareto_gate import EvalContext, Score, Scorer, sha256_file


class FileLenScorer(Scorer):
    def get_score(self, ctx: EvalContext) -> Score:
        target = Path(self.config["data_file"])
        if not target.is_absolute():
            target = ctx.project_root / target
        rel = str(target.relative_to(ctx.project_root)) if target.is_relative_to(ctx.project_root) else str(target)
        val = float(len(target.read_text(encoding="utf-8")))
        return Score(
            name=self.name,
            value=val,
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            passed=(self.floor is None or val >= self.floor),
            input_hashes={rel: sha256_file(target)},
        )
""",
        encoding="utf-8",
    )
    profile_path = tmp_path / "profile.toml"
    rel_data = data_file.relative_to(tmp_path)
    profile_path.write_text(
        f"""[profile]
name = "temp_test"
tolerance = 1e-9

[[scorers]]
name = "file_len"
plugin = "{plugin_file}:FileLenScorer"
role = "target"
direction = "maximize"
floor = 1.0

[scorers.config]
data_file = "{rel_data}"
""",
        encoding="utf-8",
    )
    return plugin_file, profile_path


def test_manifest_size_verify_tamper_and_input_drift(tmp_path: Path):
    data_file = tmp_path / "input.txt"
    data_file.write_text("hello world", encoding="utf-8")
    _, profile_path = _write_temp_plugin_and_profile(tmp_path, data_file)

    profile_data = load_profile(profile_path, project_root=tmp_path)
    _, scores = run_profile(profile_data, project_root=tmp_path)
    verdict = evaluate_pareto(scores)
    manifest = build_reproduce_manifest(
        profile_name=profile_data["profile"]["name"],
        scores=scores,
        verdict=verdict,
        project_root=tmp_path,
        profile_path=profile_path,
    )

    manifest_path = tmp_path / "reproduce.json"
    serialized = json.dumps(manifest, indent=2)
    manifest_path.write_text(serialized, encoding="utf-8")
    assert len(serialized.encode("utf-8")) < 9216

    clean_v = verify_manifest(manifest_path, project_root=tmp_path)
    assert clean_v.ok is True
    assert clean_v.integrity_ok is True
    assert clean_v.input_drift == []

    repro_ok = reproduce_from_manifest(manifest_path, project_root=tmp_path)
    assert repro_ok.status == "EXACT_MATCH"
    assert repro_ok.exit_code == 0

    # Tamper recorded score without updating manifest_sha256
    tampered = json.loads(serialized)
    tampered["scorers"][0]["value"] = 999.0
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered, indent=2), encoding="utf-8")
    tamper_v = verify_manifest(tampered_path, project_root=tmp_path)
    assert tamper_v.integrity_ok is False
    assert tamper_v.ok is False

    # Input drift: modify referenced input file
    data_file.write_text("hello world modified!", encoding="utf-8")
    drift_v = verify_manifest(manifest_path, project_root=tmp_path)
    assert drift_v.integrity_ok is True
    assert drift_v.ok is False
    assert any(d["path"] == "input.txt" for d in drift_v.input_drift)

    repro_drift = reproduce_from_manifest(manifest_path, project_root=tmp_path)
    assert repro_drift.status == "SCORE_DRIFT"
    assert repro_drift.exit_code == 2
    assert "file_len" in repro_drift.score_diffs


# ── 4. Live Athena Integration & CLI ───────────────────────────────────────────


def test_default_profile_live_manifest_under_9kb_and_cli_roundtrip(tmp_path: Path):
    cli_path = REPO_ROOT / "scripts" / "pareto_gate.py"
    manifest_path = tmp_path / "reproduce.json"

    res_run = subprocess.run(
        [
            sys.executable,
            str(cli_path),
            "--json",
            "--emit-manifest",
            str(manifest_path),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_run.returncode == 0, res_run.stderr
    payload = json.loads(res_run.stdout)
    scores_by_name = {s["name"]: s["value"] for s in payload["scores"]}
    assert len(scores_by_name) == 6
    assert scores_by_name["sycophancy_recall"] == pytest.approx(1.0)
    assert scores_by_name["sycophancy_control_fp"] == pytest.approx(0.0)
    assert scores_by_name["problem_solving_trap_recall"] == pytest.approx(1.0)
    assert scores_by_name["problem_solving_control_false_ultra"] == pytest.approx(0.0)
    assert scores_by_name["memory_fixture_pass_rate"] == pytest.approx(1.0)
    assert manifest_path.stat().st_size < 9216

    for flag in ("--verify-manifest", "--reproduce", "--compare"):
        res = subprocess.run(
            [sys.executable, str(cli_path), flag, str(manifest_path)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"{flag} failed:\n{res.stdout}\n{res.stderr}"
