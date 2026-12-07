#!/usr/bin/env python3
"""
harvest_calibration.py — Offline Bilateral Calibration Harvester
================================================================

Aggregates longitudinal behavioral telemetry, calibration metrics, frame
ledger state, decision receipts, and retrieval health across the Athena corpus.

Usage:
    python3 .agent/scripts/harvest_calibration.py [--json] [--write-meta-learning] [--window-days 90] [--quiet]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from athena.intelligence.bilateral_harvester import (  # noqa: E402
    harvest_bilateral_snapshot,
    update_meta_learning_file,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Harvest bilateral calibration snapshot across Athena")
    parser.add_argument("--json", action="store_true", help="Print JSON snapshot to stdout")
    parser.add_argument(
        "--write-snapshot",
        action="store_true",
        default=True,
        help="Write .context/telemetry/bilateral_calibration_snapshot.json (default: True)",
    )
    parser.add_argument("--no-write-snapshot", action="store_false", dest="write_snapshot")
    parser.add_argument(
        "--write-meta-learning",
        action="store_true",
        help="Idempotently update .context/META_LEARNING.md auto-snapshot block",
    )
    parser.add_argument("--window-days", type=int, default=90, help="Lookback window in days")
    parser.add_argument("--quiet", action="store_true", help="Suppress human-readable stdout")
    args = parser.parse_args(argv)

    snapshot = harvest_bilateral_snapshot(PROJECT_ROOT, window_days=args.window_days)

    if args.write_snapshot:
        out_path = PROJECT_ROOT / ".context" / "telemetry" / "bilateral_calibration_snapshot.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(snapshot, indent=2, default=str) + "\n", encoding="utf-8")

    meta_changed = False
    if args.write_meta_learning:
        meta_path = PROJECT_ROOT / ".context" / "META_LEARNING.md"
        meta_changed = update_meta_learning_file(meta_path, snapshot)

    if args.json:
        print(json.dumps(snapshot, indent=2, default=str))
    elif not args.quiet:
        cal = snapshot["calibration"]
        corpus = snapshot["session_corpus"]
        inv = snapshot["invocations"]
        print(
            f"Harvested snapshot ({snapshot['as_of']}): "
            f"sessions={corpus['total_sessions']}, "
            f"cal_brier={cal['brier']} (n={cal['resolved']}, fail={cal['pre_reg_fail_count']}), "
            f"inventory_active={inv['active_in_window']}/{inv['inventory_total']}, "
            f"meta_learning_updated={meta_changed}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
