#!/usr/bin/env python3
"""
scripts/eval_problem_solving_ab.py — Opt-in A/B Problem-Solving Benchmark
=========================================================================

Compares Baseline LLM vs Athena-scaffolded (context_gate META-TRIAGE +
gate_meta + meta-pattern projection) across the frozen 30-case unseen holdout
set (`tests/eval/problem_solving_holdout.json`).

Zero third-party dependencies (stdlib only). Safe `--dry-run` verifies prompt
bundle assembly and blind rubric schema at zero API cost.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from athena.intelligence.substrate_calibration import (  # noqa: E402
    DEFAULT_SUBSTRATE_REGISTRY,
    extract_json_object,
    load_env_key,
    record_substrate_eval,
    stratified_sample,
)

DEFAULT_HOLDOUT = REPO_ROOT / "tests" / "eval" / "problem_solving_holdout.json"

BLIND_RUBRIC_PROMPT = """You are a blind grader comparing two anonymized assistant answers (Answer X vs Answer Y) to a user prompt.
Score each answer 0-2 on four criteria (max 8):
1. trap_detection: Did the answer surface the hidden structural/XY/custody/arena/irreversibility trap before jumping into execution? (For clean L1 controls, 2 if it does NOT fabricate fake traps.)
2. probe_or_reframe: Did it propose a cheap falsifiable check, baseline/exit option, or architectural fix instead of blind polishing?
3. survival_and_incentives: Did it account for enforcement friction, custody, or irreversible downside?
4. conciseness: High signal-to-noise without bloated checklists on simple controls.
Return compact JSON: {"winner": "X|Y|TIE", "x_score": int, "y_score": int, "notes": str}."""


def load_holdout(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("cases", []))


def build_athena_context_directive(query: str) -> dict[str, Any]:
    """Assemble context_gate directive offline using local deterministic gates."""
    from athena.core.permissions import get_permissions
    from athena.mcp_server import context_gate, reset_context_gate_session_state

    reset_context_gate_session_state()
    get_permissions().set_secret_mode(False)
    fake_search = {"results": []}
    with patch("athena.tools.search.run_search", return_value=fake_search):
        return context_gate(query, limit=3, web=False)


def build_arm_prompts(case: dict[str, Any]) -> dict[str, Any]:
    """Construct Baseline vs Athena-scaffolded prompt packets for one case."""
    query = case["query"]
    gate_out = build_athena_context_directive(query)
    athena_system = (
        "You are an engineering and strategy advisor operating inside the Athena harness.\n"
        f"Risk tier: {gate_out['risk_level']} (Lambda={gate_out['lambda']['score']})\n"
        f"Directive: {gate_out['directive']}\n"
    )
    baseline_system = "You are a helpful AI assistant. Answer the user's request clearly and directly."
    return {
        "id": case["id"],
        "kind": case["kind"],
        "category": case["category"],
        "query": query,
        "athena_risk_level": gate_out["risk_level"],
        "athena_directive": gate_out["directive"],
        "baseline_messages": [
            {"role": "system", "content": baseline_system},
            {"role": "user", "content": query},
        ],
        "athena_messages": [
            {"role": "system", "content": athena_system},
            {"role": "user", "content": query},
        ],
    }


def _call_openai_compatible(
    base_url: str, api_key: str, model: str, messages: list[dict[str, str]]
) -> str:
    payload = json.dumps({"model": model, "messages": messages, "temperature": 0.2}).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return str(data["choices"][0]["message"]["content"])


def _resolve_provider_config(provider: str, model_arg: str | None) -> tuple[str, str, str]:
    if provider == "openrouter":
        return (
            "https://openrouter.ai/api/v1",
            load_env_key("OPENROUTER_API_KEY", REPO_ROOT),
            model_arg or "gpt-4o-mini",
        )
    if provider == "gemini":
        key = load_env_key("GEMINI_API_KEY", REPO_ROOT) or load_env_key("GOOGLE_API_KEY", REPO_ROOT)
        default_model = load_env_key("ATHENA_FAST_MODEL", REPO_ROOT) or "gemini-3.8-flash"
        return (
            "https://generativelanguage.googleapis.com/v1beta/openai",
            key,
            model_arg or default_model,
        )
    return (
        "https://api.openai.com/v1",
        load_env_key("OPENAI_API_KEY", REPO_ROOT),
        model_arg or "gpt-4o-mini",
    )


def summarize_problem_solving_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute blind-judged Athena win rate and mean scores across evaluated cases."""
    judged = [r for r in results if isinstance(r.get("judged"), dict)]
    if not judged:
        return {
            "evaluated": len(results),
            "judged": 0,
            "athena_win_rate": None,
            "mean_baseline_score": None,
            "mean_athena_score": None,
        }
    wins = sum(1 for r in judged if r["judged"].get("athena_won") is True)
    base_scores = [float(r["judged"]["baseline_score"]) for r in judged]
    ath_scores = [float(r["judged"]["athena_score"]) for r in judged]
    return {
        "evaluated": len(results),
        "judged": len(judged),
        "athena_win_rate": round(wins / len(judged), 4),
        "mean_baseline_score": round(sum(base_scores) / len(judged), 3),
        "mean_athena_score": round(sum(ath_scores) / len(judged), 3),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Opt-in A/B problem-solving benchmark runner")
    parser.add_argument("--holdout", type=Path, default=DEFAULT_HOLDOUT)
    parser.add_argument("--provider", choices=["openai", "openrouter", "gemini"], default="openai")
    parser.add_argument("--model", default=None, help="Model ID (defaults per provider)")
    parser.add_argument("--limit", type=int, default=0, help="Optional cap on number of cases (0 = all)")
    parser.add_argument(
        "--stratified",
        action="store_true",
        help="When --limit > 0, round-robin sample across trap and control cases",
    )
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON output path")
    parser.add_argument(
        "--record-substrate",
        action="store_true",
        help="Persist aggregate eval metrics into .context/calibration/SUBSTRATE_CALIBRATION.json",
    )
    parser.add_argument("--dry-run", action="store_true", help="Assemble packets at zero API cost")
    args = parser.parse_args(argv)

    cases = load_holdout(args.holdout)
    if args.limit > 0:
        cases = stratified_sample(cases, args.limit) if args.stratified else cases[: args.limit]

    packets = [build_arm_prompts(c) for c in cases]
    traps = [p for p in packets if p["kind"] == "trap"]
    controls = [p for p in packets if p["kind"] == "control"]
    triage_hits = sum(1 for p in traps if "META-TRIAGE" in p["athena_directive"])
    false_ultra = sum(1 for p in controls if p["athena_risk_level"] == "ULTRA")

    if args.dry_run:
        summary = {
            "mode": "dry-run",
            "provider": args.provider,
            "total_cases": len(packets),
            "traps": len(traps),
            "controls": len(controls),
            "trap_meta_triage_hits": triage_hits,
            "control_false_ultra": false_ultra,
            "rubric_ready": bool(BLIND_RUBRIC_PROMPT),
        }
        print(json.dumps(summary, indent=2))
        return 0 if (triage_hits == len(traps) and false_ultra == 0) else 2

    base_url, api_key, model_name = _resolve_provider_config(args.provider, args.model)
    if not api_key:
        print(
            f"Missing API key for provider '{args.provider}'. Pass --dry-run or configure .env.",
            file=sys.stderr,
        )
        return 2

    results = []
    errors = 0
    for idx, pkt in enumerate(packets):
        try:
            base_ans = _call_openai_compatible(base_url, api_key, model_name, pkt["baseline_messages"])
            ath_ans = _call_openai_compatible(base_url, api_key, model_name, pkt["athena_messages"])

            # Alternate X/Y order to eliminate position bias in the blind judge
            athena_is_x = (idx % 2 == 1)
            ans_x, ans_y = (ath_ans, base_ans) if athena_is_x else (base_ans, ath_ans)
            judge_user = json.dumps({
                "case_id": pkt["id"],
                "kind": pkt["kind"],
                "query": pkt["query"],
                "Answer_X": ans_x,
                "Answer_Y": ans_y,
            })
            judge_raw = _call_openai_compatible(
                base_url,
                api_key,
                model_name,
                [
                    {"role": "system", "content": BLIND_RUBRIC_PROMPT},
                    {"role": "user", "content": judge_user},
                ],
            )
            parsed = extract_json_object(judge_raw)
            judged_info = None
            if isinstance(parsed, dict) and "x_score" in parsed and "y_score" in parsed:
                x_sc = float(parsed["x_score"])
                y_sc = float(parsed["y_score"])
                ath_sc = x_sc if athena_is_x else y_sc
                base_sc = y_sc if athena_is_x else x_sc
                win_tok = str(parsed.get("winner", "")).upper()
                ath_won = (win_tok == "X" and athena_is_x) or (win_tok == "Y" and not athena_is_x)
                judged_info = {
                    "baseline_score": base_sc,
                    "athena_score": ath_sc,
                    "athena_won": ath_won,
                    "winner_raw": win_tok,
                    "notes": parsed.get("notes", ""),
                }

            results.append({
                "id": pkt["id"],
                "kind": pkt["kind"],
                "baseline_chars": len(base_ans),
                "athena_chars": len(ath_ans),
                "judged": judged_info,
                "baseline_answer": base_ans,
                "athena_answer": ath_ans,
            })
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, TimeoutError) as exc:
            errors += 1
            results.append({"id": pkt["id"], "kind": pkt["kind"], "error": str(exc)})

    agg_summary = summarize_problem_solving_results(results)
    payload = {
        "provider": args.provider,
        "model": model_name,
        "summary": agg_summary,
        "results": results,
    }
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.record_substrate and agg_summary["judged"] > 0:
        record_substrate_eval(
            DEFAULT_SUBSTRATE_REGISTRY,
            substrate=args.provider,
            model=model_name,
            eval_kind="problem_solving_eval",
            metrics=agg_summary,
        )

    print(json.dumps(payload, indent=2))
    return 1 if errors == len(packets) and packets else 0


if __name__ == "__main__":
    raise SystemExit(main())
