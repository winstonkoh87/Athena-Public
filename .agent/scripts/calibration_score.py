#!/usr/bin/env python3
"""
calibration_score.py — Weekly Calibration Scorer (CLI wrapper)
==============================================================

Thin CLI wrapper around athena.intelligence.calibration.

Usage:
    python3 .agent/scripts/calibration_score.py
    python3 .agent/scripts/calibration_score.py --update
    python3 .agent/scripts/calibration_score.py --json
    python3 .agent/scripts/calibration_score.py --calibrate 0.85 [--domain trading]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from athena.intelligence.calibration import (  # noqa: E402
    apply_shrinkage,
    calibrate_probability,
    compute_bilateral_scores,
    compute_scores,
    domain_breakdown,
    format_calibration_report,
    get_calibration_status,
    parse_ledger,
    validate_pre_registration,
)

LEDGER_PATH = PROJECT_ROOT / ".context" / "calibration" / "CALIBRATION_LEDGER.md"

__all__ = [
    "parse_ledger",
    "validate_pre_registration",
    "compute_scores",
    "compute_bilateral_scores",
    "domain_breakdown",
    "apply_shrinkage",
    "calibrate_probability",
    "main",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Athena calibration scorer and shrinkage utility")
    parser.add_argument("--update", action="store_true", help="Print weekly markdown table row")
    parser.add_argument("--json", action="store_true", help="Emit full JSON telemetry")
    parser.add_argument("--calibrate", type=float, default=None, help="Apply empirical shrinkage to a raw probability")
    parser.add_argument("--domain", type=str, default=None, help="Optional domain for --calibrate")
    args = parser.parse_args(argv)

    if not LEDGER_PATH.exists():
        print(f"Ledger not found at {LEDGER_PATH}")
        return 1

    status = get_calibration_status(ledger_path=LEDGER_PATH)

    if args.calibrate is not None:
        res = calibrate_probability(args.calibrate, domain=args.domain, status=status)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            dom_tag = f" domain={res['domain']}" if res.get("domain") else ""
            print(
                f"Calibrated{dom_tag}: raw={res['raw_prob']:.3f} -> shrunk={res['calibrated_prob']:.3f} "
                f"(k={res['k']:.3f} [{res['shrinkage_source']}], n={res['n']}, "
                f"reliable={res['sample_reliable']}, alert={res['overconfidence_alert']})"
            )
        return 0

    if args.json:
        print(json.dumps(status, indent=2, default=str))
        return 0

    print(format_calibration_report(status))

    if args.update and status.get("brier") is not None:
        week = datetime.now().strftime("%Y-W%V")
        badge = "PASS" if status["brier"] < 0.2 else "WARN"
        row = (
            f"| {week} | {status['total']} | {status['resolved']} "
            f"| {status['brier']:.4f} | {status['log_loss']:.4f} "
            f"| {badge} |"
        )
        print("\nAppend this row to the Weekly Calibration Score table:")
        print(f"   {row}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
