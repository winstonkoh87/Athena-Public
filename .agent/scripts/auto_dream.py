#!/usr/bin/env python3
"""
auto_dream.py — Deterministic Three-Gate /dream Consolidation Runner
====================================================================

Runs zero-LLM-token learning consolidation over `.athena/memory/`:
1. Deduplicates and prunes expired TTL rows (`compact_learnings_stores`).
2. Marks already-codified rules (`CANONICAL.md#L...`, `AGENTS.md#L...`).
3. Losslessly archives stale or overflow pending rows to `SYSTEM_LEARNINGS_ARCHIVE.md`.
4. Tracks Three-Gate Daemon state in `.agent/temp/dream_state.json`.

Usage:
    .agent/scripts/athena-py .agent/scripts/auto_dream.py --gated
    .agent/scripts/athena-py .agent/scripts/auto_dream.py --force --dry-run
    .agent/scripts/athena-py .agent/scripts/auto_dream.py --force --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from athena.memory.dream_verifier import run_auto_dream  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic zero-LLM-token /dream consolidation runner."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--gated",
        action="store_true",
        help="Enforce Three-Gate Trigger (>=24h & >=5 sessions, or >=backlog threshold)",
    )
    mode.add_argument(
        "--force",
        action="store_true",
        help="Run consolidation immediately regardless of time/session gates (default)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--retention-days", type=int, default=7, help="Max days for active ready rows")
    parser.add_argument("--max-pending", type=int, default=30, help="Cap on active non-pinned ready rows")
    parser.add_argument(
        "--backlog-threshold",
        type=int,
        default=50,
        help="Pending count that overrides time/session gates when --gated is set",
    )
    args = parser.parse_args(argv)

    res = run_auto_dream(
        project_root=PROJECT_ROOT,
        gated=bool(args.gated),
        dry_run=bool(args.dry_run),
        retention_days=args.retention_days,
        max_active_pending=args.max_pending,
        backlog_threshold=args.backlog_threshold,
    )

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = res.get("status")
        if status == "skipped":
            print(
                f"Auto-dream skipped ({res.get('reason')}): "
                f"sessions={res.get('sessions_since_dream')}, pending={res.get('pending')}"
            )
        elif status == "blocked":
            print(f"Auto-dream blocked ({res.get('reason')}).")
        else:
            tag = "[DRY-RUN] " if res.get("status") == "dry_run" else ""
            print(
                f"{tag}Auto-dream {status}: pending {res.get('before_pending')} -> {res.get('after_pending')} "
                f"(codified={res.get('codified')}, archived_ready={res.get('archived_ready')}, "
                f"archived_unverified={res.get('archived_unverified')}, dupes={res.get('dupes_removed')})"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
