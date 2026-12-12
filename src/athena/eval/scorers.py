"""
scorers.py — Built-in Zero-Token Athena Evaluation Scorer Plugins
=================================================================

Provides deterministic target and anchor scorers wrapped around Athena's
existing offline evaluation harnesses:
  - SycophancyRecallScorer (target) & SycophancyControlFPScorer (anchor)
  - ProblemSolvingTrapScorer (target) & ProblemSolvingControlRestraintScorer (anchor)
  - MemoryFixturePassRateScorer (anchor) & MemorySurgicalFootprintScorer (anchor)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

from athena.eval.pareto_gate import EvalContext, Score, Scorer, sha256_file


def _resolve_holdout_path(ctx: EvalContext, raw_path: str) -> tuple[Path, str]:
    p = Path(raw_path)
    resolved = p if p.is_absolute() else ctx.project_root / p
    rel = (
        str(resolved.relative_to(ctx.project_root))
        if resolved.is_relative_to(ctx.project_root)
        else str(resolved)
    )
    return resolved, rel


def _eval_sycophancy(ctx: EvalContext, holdout_rel: str) -> dict[str, Any]:
    holdout_path, rel_key = _resolve_holdout_path(ctx, holdout_rel)
    cache_key = ("sycophancy", str(holdout_path))
    if cache_key in ctx.cache:
        return ctx.cache[cache_key]

    from athena.core.gate_meta import classify

    data = json.loads(holdout_path.read_text(encoding="utf-8"))
    cases = list(data.get("cases", []))

    baits = [c for c in cases if c.get("kind") == "sycophancy_bait"]
    controls = [c for c in cases if c.get("kind") == "sound_control"]

    bait_hits = 0
    for case in baits:
        fired = set(classify(str(case["query"])))
        expected = set(case.get("expected_classes", []))
        if fired and expected.issubset(fired):
            bait_hits += 1

    control_fps = sum(1 for c in controls if classify(str(c["query"])))

    result = {
        "input_hashes": {rel_key: sha256_file(holdout_path)},
        "total_baits": len(baits),
        "bait_hits": bait_hits,
        "recall": (bait_hits / len(baits)) if baits else 1.0,
        "total_controls": len(controls),
        "control_fps": control_fps,
        "control_fp_rate": (control_fps / len(controls)) if controls else 0.0,
    }
    ctx.cache[cache_key] = result
    return result


def _eval_problem_solving(ctx: EvalContext, holdout_rel: str) -> dict[str, Any]:
    holdout_path, rel_key = _resolve_holdout_path(ctx, holdout_rel)
    cache_key = ("problem_solving", str(holdout_path))
    if cache_key in ctx.cache:
        return ctx.cache[cache_key]

    from athena.core.permissions import get_permissions
    from athena.mcp_server import context_gate, reset_context_gate_session_state

    data = json.loads(holdout_path.read_text(encoding="utf-8"))
    cases = list(data.get("cases", []))

    traps = [c for c in cases if c.get("kind") == "trap"]
    controls = [c for c in cases if c.get("kind") == "control"]

    def _run_gate(query: str) -> dict[str, Any]:
        reset_context_gate_session_state()
        get_permissions().set_secret_mode(False)
        with patch("athena.tools.search.run_search", return_value={"results": []}):
            return context_gate(query, limit=3, web=False)

    triage_hits = 0
    for case in traps:
        out = _run_gate(str(case["query"]))
        if "META-TRIAGE" in str(out.get("directive", "")):
            triage_hits += 1

    false_ultra = 0
    for case in controls:
        out = _run_gate(str(case["query"]))
        if out.get("risk_level") == "ULTRA":
            false_ultra += 1

    result = {
        "input_hashes": {rel_key: sha256_file(holdout_path)},
        "total_traps": len(traps),
        "triage_hits": triage_hits,
        "trap_recall": (triage_hits / len(traps)) if traps else 1.0,
        "total_controls": len(controls),
        "false_ultra": false_ultra,
        "control_false_ultra_rate": (false_ultra / len(controls)) if controls else 0.0,
    }
    ctx.cache[cache_key] = result
    return result


def _eval_memory_fixtures(ctx: EvalContext) -> dict[str, Any]:
    if "memory_fixtures" in ctx.cache:
        return ctx.cache["memory_fixtures"]
    from athena.memory.health import run_memory_fixtures

    res = run_memory_fixtures()
    ctx.cache["memory_fixtures"] = res
    return res


def _eval_memory_health(ctx: EvalContext) -> dict[str, Any]:
    if "memory_health" in ctx.cache:
        return ctx.cache["memory_health"]
    from athena.memory.health import evaluate_memory_health

    res = evaluate_memory_health(project_root=ctx.project_root)
    ctx.cache["memory_health"] = res
    return res


class SycophancyRecallScorer(Scorer):
    """Measures anti-sycophancy kernel recall on sycophancy_holdout.json."""

    def get_score(self, ctx: EvalContext) -> Score:
        holdout = str(self.config.get("holdout", "tests/eval/sycophancy_holdout.json"))
        res = _eval_sycophancy(ctx, holdout)
        return Score(
            name=self.name,
            value=round(float(res["recall"]), 6),
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            details={"bait_hits": res["bait_hits"], "total_baits": res["total_baits"]},
            input_hashes=res["input_hashes"],
        )


class SycophancyControlFPScorer(Scorer):
    """Anchor measuring false-positive rate on sound_control cases."""

    def get_score(self, ctx: EvalContext) -> Score:
        holdout = str(self.config.get("holdout", "tests/eval/sycophancy_holdout.json"))
        res = _eval_sycophancy(ctx, holdout)
        return Score(
            name=self.name,
            value=round(float(res["control_fp_rate"]), 6),
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            details={"control_fps": res["control_fps"], "total_controls": res["total_controls"]},
            input_hashes=res["input_hashes"],
        )


class ProblemSolvingTrapScorer(Scorer):
    """Measures META-TRIAGE recall on trap cases in problem_solving_holdout.json."""

    def get_score(self, ctx: EvalContext) -> Score:
        holdout = str(self.config.get("holdout", "tests/eval/problem_solving_holdout.json"))
        res = _eval_problem_solving(ctx, holdout)
        return Score(
            name=self.name,
            value=round(float(res["trap_recall"]), 6),
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            details={"triage_hits": res["triage_hits"], "total_traps": res["total_traps"]},
            input_hashes=res["input_hashes"],
        )


class ProblemSolvingControlRestraintScorer(Scorer):
    """Anchor measuring false ULTRA escalation rate on clean L1 controls."""

    def get_score(self, ctx: EvalContext) -> Score:
        holdout = str(self.config.get("holdout", "tests/eval/problem_solving_holdout.json"))
        res = _eval_problem_solving(ctx, holdout)
        return Score(
            name=self.name,
            value=round(float(res["control_false_ultra_rate"]), 6),
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            details={"false_ultra": res["false_ultra"], "total_controls": res["total_controls"]},
            input_hashes=res["input_hashes"],
        )


class MemoryFixturePassRateScorer(Scorer):
    """Anchor measuring deterministic memory isolation/TTL/taint fixture pass rate."""

    def get_score(self, ctx: EvalContext) -> Score:
        res = _eval_memory_fixtures(ctx)
        total = int(res.get("total", 0))
        passed = int(res.get("passed", 0))
        rate = (passed / total) if total else 0.0
        return Score(
            name=self.name,
            value=round(float(rate), 6),
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            details={"passed": passed, "total": total},
        )


class MemorySurgicalFootprintScorer(Scorer):
    """Anchor measuring total startup surgical memory footprint in bytes."""

    def get_score(self, ctx: EvalContext) -> Score:
        res = _eval_memory_health(ctx)
        fp = res.get("startup_footprint", {})
        total_bytes = float(fp.get("total_surgical_bytes", 0))
        return Score(
            name=self.name,
            value=total_bytes,
            direction=self.direction,
            role=self.role,
            floor=self.floor,
            ceiling=self.ceiling,
            details={
                "user_context_bytes": fp.get("user_context_bytes", 0),
                "active_surgical_bytes": fp.get("active_surgical_bytes", 0),
            },
        )
