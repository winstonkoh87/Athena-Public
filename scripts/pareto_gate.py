#!/usr/bin/env python3
"""
scripts/pareto_gate.py — Multi-Objective Pareto Evaluation Gate & Reproducibility CLI
=====================================================================================

Usage:
    python3 scripts/pareto_gate.py
    python3 scripts/pareto_gate.py --json
    python3 scripts/pareto_gate.py --emit-manifest /tmp/reproduce.json
    python3 scripts/pareto_gate.py --compare /tmp/reproduce.json
    python3 scripts/pareto_gate.py --verify-manifest /tmp/reproduce.json
    python3 scripts/pareto_gate.py --reproduce /tmp/reproduce.json
    python3 scripts/pareto_gate.py --shell
"""

from __future__ import annotations

import argparse
import code
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from athena.eval import (  # noqa: E402
    build_reproduce_manifest,
    evaluate_pareto,
    load_profile,
    reproduce_from_manifest,
    run_profile,
    verify_manifest,
)

DEFAULT_PROFILE = REPO_ROOT / ".agent" / "config" / "pareto_default.toml"


def _format_bound(floor: float | None, ceiling: float | None) -> str:
    parts: list[str] = []
    if floor is not None:
        parts.append(f">= {floor:g}")
    if ceiling is not None:
        parts.append(f"<= {ceiling:g}")
    return ", ".join(parts) if parts else "-"


def _print_pareto_table(scores: list[Any], verdict: Any, profile_name: str) -> None:
    print("=" * 94)
    print(f" ATHENA PARETO EVALUATION GATE — {profile_name}")
    print("=" * 94)
    print(
        f"{'ROLE':<7} {'SCORER':<36} {'DIR':<9} {'VALUE':>10} {'BOUND':>12} {'DELTA':>9} {'STATUS':<6}"
    )
    print("-" * 94)
    for s in scores:
        bound_str = _format_bound(s.floor, s.ceiling)
        delta_val = verdict.deltas.get(s.name)
        delta_str = f"{delta_val:+9.4g}" if delta_val is not None else "        -"
        status_str = "PASS" if s.passed else "FAIL"
        print(
            f"{s.role:<7} {s.name[:35]:<36} {s.direction:<9} "
            f"{s.value:>10.4g} {bound_str:>12} {delta_str} {status_str:<6}"
        )
    print("-" * 94)
    print(
        f" VERDICT: {verdict.status} (passed={verdict.passed}, "
        f"improved={len(verdict.improved)}, regressed={len(verdict.regressed)})"
    )
    if verdict.anchor_failures:
        print(f" ANCHOR FAILURES: {', '.join(verdict.anchor_failures)}")
    if verdict.target_failures:
        print(f" TARGET FAILURES: {', '.join(verdict.target_failures)}")
    print("=" * 94)


def _print_verification(ver: Any) -> None:
    print("=" * 72)
    print(" ATHENA MANIFEST VERIFICATION")
    print("=" * 72)
    print(f" Integrity SHA-256 : {'PASS' if ver.integrity_ok else 'FAIL'}")
    print(f" Input Drift Count : {len(ver.input_drift)}")
    for drift in ver.input_drift:
        print(f"   DRIFT [{drift['reason']}]: {drift['path']}")
    print(f" Env Warnings      : {len(ver.env_warnings)}")
    for w in ver.env_warnings:
        print(f"   WARN: {w}")
    print(f" OVERALL           : {'OK' if ver.ok else 'FAILED'}")
    print("=" * 72)


def _print_reproduce(res: Any) -> None:
    _print_verification(res.verification)
    print(f" REPRODUCE STATUS  : {res.status} (diffs={len(res.score_diffs)})")
    for name, diff in res.score_diffs.items():
        print(
            f"   DIFF {name}: recorded={diff['recorded']} actual={diff['actual']} "
            f"delta={diff['delta']:+g}"
        )


def _launch_shell(local_ns: dict[str, Any]) -> None:
    banner = (
        "Athena Pareto Gate REPL — available objects: "
        + ", ".join(sorted(local_ns.keys()))
    )
    code.interact(banner=banner, local=local_ns)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Athena Multi-Objective Pareto Gate & Reproducibility Manifest CLI"
    )
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--emit-manifest", type=Path, default=None, help="Write reproduce.json")
    parser.add_argument("--compare", type=Path, default=None, help="Baseline manifest to compare")
    parser.add_argument(
        "--strict-pareto",
        action="store_true",
        help="Exit 2 on PARETO_TRADEOFF as well as regressions",
    )
    parser.add_argument("--verify-manifest", type=Path, default=None, help="Verify manifest only")
    parser.add_argument("--reproduce", type=Path, default=None, help="Verify and re-run manifest")
    parser.add_argument("--shell", action="store_true", help="Open interactive REPL after run")
    args = parser.parse_args(argv)

    if args.verify_manifest is not None:
        ver = verify_manifest(args.verify_manifest, project_root=REPO_ROOT)
        if args.json:
            print(json.dumps(asdict(ver), indent=2))
        else:
            _print_verification(ver)
        if args.shell:
            _launch_shell({"verification": ver, "project_root": REPO_ROOT})
        return 0 if ver.ok else 2

    if args.reproduce is not None:
        res = reproduce_from_manifest(args.reproduce, project_root=REPO_ROOT)
        if args.json:
            print(json.dumps(asdict(res), indent=2))
        else:
            _print_reproduce(res)
        if args.shell:
            _launch_shell({"reproduce": res, "project_root": REPO_ROOT})
        return res.exit_code

    profile_data = load_profile(args.profile, project_root=REPO_ROOT)
    tolerance = float(profile_data["profile"].get("tolerance", 1e-9))
    ctx, scores = run_profile(profile_data, project_root=REPO_ROOT)

    baseline_data = None
    if args.compare is not None:
        baseline_data = json.loads(args.compare.read_text(encoding="utf-8"))

    verdict = evaluate_pareto(
        scores,
        baseline=baseline_data,
        tolerance=tolerance,
        strict_pareto=args.strict_pareto,
    )

    manifest = build_reproduce_manifest(
        profile_name=profile_data["profile"]["name"],
        scores=scores,
        verdict=verdict,
        project_root=REPO_ROOT,
        profile_path=profile_data["path"],
        tolerance=tolerance,
    )

    if args.emit_manifest is not None:
        args.emit_manifest.parent.mkdir(parents=True, exist_ok=True)
        args.emit_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(
            json.dumps(
                {
                    "profile": profile_data["profile"],
                    "scores": [asdict(s) for s in scores],
                    "verdict": asdict(verdict),
                    "manifest_sha256": manifest["manifest_sha256"],
                },
                indent=2,
            )
        )
    else:
        _print_pareto_table(scores, verdict, profile_data["profile"]["name"])
        if args.emit_manifest is not None:
            size_bytes = args.emit_manifest.stat().st_size
            print(f"Manifest written: {args.emit_manifest} ({size_bytes} bytes)")

    if args.shell:
        _launch_shell(
            {
                "ctx": ctx,
                "scores": scores,
                "verdict": verdict,
                "manifest": manifest,
                "project_root": REPO_ROOT,
            }
        )

    return verdict.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
