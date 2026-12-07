"""
tests/test_auto_dream.py — Red-Green TDD suite for deterministic auto-/dream consolidation.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))


def _make_workspace(tmp_path: Path, rows: list[str], *, canonical: str = "", agents: str = "") -> dict[str, Path]:
    mem_dir = tmp_path / ".athena" / "memory"
    mem_dir.mkdir(parents=True, exist_ok=True)
    ctx_dir = tmp_path / ".context"
    logs_dir = ctx_dir / "memories" / "session_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    state_dir = tmp_path / ".agent" / "temp"
    state_dir.mkdir(parents=True, exist_ok=True)

    sys_file = mem_dir / "SYSTEM_LEARNINGS.md"
    user_file = mem_dir / "USER_PROFILE.yaml"
    archive_file = mem_dir / "SYSTEM_LEARNINGS_ARCHIVE.md"
    state_file = state_dir / "dream_state.json"
    canon_file = ctx_dir / "CANONICAL.md"
    agents_file = tmp_path / "AGENTS.md"

    user_file.write_text("notes: []\n", encoding="utf-8")
    canon_file.write_text(canonical or "# Canonical\n", encoding="utf-8")
    if agents:
        agents_file.write_text(agents, encoding="utf-8")

    table = [
        "# System Learnings Log",
        "",
        "## Learnings",
        "",
        "| Date | Session | Learning | Integrated |",
        "|------|---------|----------|------------|",
        *rows,
        "",
        "---",
        "",
        "## Tagging",
        "",
        "# system #learnings",
        "",
    ]
    sys_file.write_text("\n".join(table), encoding="utf-8")
    return {
        "root": tmp_path,
        "system": sys_file,
        "user": user_file,
        "archive": archive_file,
        "state": state_file,
        "logs": logs_dir,
        "canonical": canon_file,
        "agents": agents_file,
    }


def _write_log(logs_dir: Path, name: str, body: str = "Session closed cleanly. all passed.\n") -> None:
    (logs_dir / f"{name}.md").write_text(f"# {name}\n\n{body}", encoding="utf-8")


def test_auto_dream_three_gate_trigger(tmp_path):
    from athena.memory.dream_verifier import run_auto_dream

    ws = _make_workspace(
        tmp_path,
        ["| 2026-12-07 | 2026-12-07-session-S1 | Always validate schema migrations locally before deploy | ⏳ Pending |"],
    )
    _write_log(ws["logs"], "2026-12-07-session-S1")
    t0 = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)

    # First gated run with no dream_state.json fires immediately
    res1 = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=True,
        now=t0,
    )
    assert res1["status"] == "applied"
    state = json.loads(ws["state"].read_text(encoding="utf-8"))
    assert state["sessions_since_dream"] == 0
    assert state["lock"] is False

    # 1h later, <5 sessions and <50 pending -> skipped and sessions_since_dream increments
    res2 = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=True,
        now=t0 + timedelta(hours=1),
    )
    assert res2["status"] == "skipped"
    assert res2["reason"] == "gates_not_met"
    assert json.loads(ws["state"].read_text(encoding="utf-8"))["sessions_since_dream"] == 1

    # Bump sessions_since_dream to 4, then 25h later -> 5th session fires
    state2 = json.loads(ws["state"].read_text(encoding="utf-8"))
    state2["sessions_since_dream"] = 4
    ws["state"].write_text(json.dumps(state2), encoding="utf-8")

    res3 = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=True,
        now=t0 + timedelta(hours=25),
    )
    assert res3["status"] == "applied"
    assert json.loads(ws["state"].read_text(encoding="utf-8"))["sessions_since_dream"] == 0

    # Backlog safety valve: 1h after last_dream, pending >= backlog_threshold fires
    ws_valve = _make_workspace(
        tmp_path / "valve",
        [
            f"| 2026-12-07 | 2026-12-07-session-S{i} | Learning item number {i} for backlog threshold | ⏳ Pending |"
            for i in range(6)
        ],
    )
    for i in range(6):
        _write_log(ws_valve["logs"], f"2026-12-07-session-S{i}")
    ws_valve["state"].write_text(
        json.dumps({"last_dream": t0.isoformat(), "sessions_since_dream": 0, "lock": False}),
        encoding="utf-8",
    )
    res4 = run_auto_dream(
        project_root=ws_valve["root"],
        system_path=ws_valve["system"],
        user_path=ws_valve["user"],
        archive_path=ws_valve["archive"],
        state_path=ws_valve["state"],
        session_logs_dir=ws_valve["logs"],
        canonical_path=ws_valve["canonical"],
        gated=True,
        backlog_threshold=5,
        max_active_pending=2,
        now=t0 + timedelta(hours=1),
    )
    assert res4["status"] == "applied"
    assert res4["after_pending"] <= 2


def test_auto_dream_already_codified_canonical_and_agents(tmp_path):
    from athena.memory.dream_verifier import run_auto_dream

    ws = _make_workspace(
        tmp_path,
        [
            "| 2026-12-07 | 2026-12-07-session-S1 | Enforce bitemporal canonical supersession archive instead of silent deletion | ⏳ Pending |",
            "| 2026-12-07 | 2026-12-07-session-S2 | Never emit LaTeX math delimiters in user output or files written | ⏳ Pending |",
        ],
        canonical="# Canonical\n\n- Enforce bitemporal canonical supersession archive policy instead of silent deletion.\n",
        agents="# AGENTS.md\n\n> **ASCII-Only Math & Currency**: Never emit LaTeX math delimiters in user output or files written.\n",
    )
    _write_log(ws["logs"], "2026-12-07-session-S1")
    _write_log(ws["logs"], "2026-12-07-session-S2")

    res = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=False,
        now=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc),
    )
    assert res["codified"] == 2
    text = ws["system"].read_text(encoding="utf-8")
    assert "✅ CANONICAL.md#L" in text
    assert "✅ AGENTS.md#L" in text
    assert "⏳ Pending" not in text
    assert not ws["archive"].exists()


def test_auto_dream_archives_old_and_overflow_preserves_pinned(tmp_path):
    from athena.memory.dream_verifier import run_auto_dream

    rows = [
        "| 2026-12-01 | 2026-12-01-session-S0 | Already integrated baseline rule stays intact | ✅ CANONICAL.md#L10 |",
        "| 2026-11-20 | 2026-11-20-session-S1 | Old ready learning from November should archive cleanly | ⏳ Pending |",
        "| 2026-11-20 | 2026-11-20-session-S2 | Critical negative guardrail stays active forever [pinned] | ⏳ Pending |",
        "| 2026-12-06 | 2026-12-06-session-S3 | Recent ready learning number one overflows cap | ⏳ Pending |",
        "| 2026-12-07 | 2026-12-07-session-S4 | Recent ready learning number two stays active | ⏳ Pending |",
        "| 2026-12-07 | 2026-12-07-session-S5 | Recent ready learning number three stays active | ⏳ Pending |",
    ]
    ws = _make_workspace(tmp_path, rows)
    for sid in ("2026-11-20-session-S1", "2026-11-20-session-S2", "2026-12-06-session-S3", "2026-12-07-session-S4", "2026-12-07-session-S5"):
        _write_log(ws["logs"], sid)

    res = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=False,
        retention_days=7,
        max_active_pending=2,
        now=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc),
    )
    assert res["status"] == "applied"
    assert res["archived_ready"] == 2

    active_txt = ws["system"].read_text(encoding="utf-8")
    arch_txt = ws["archive"].read_text(encoding="utf-8")

    assert "Already integrated baseline rule stays intact" in active_txt
    assert "[pinned]" in active_txt
    assert "Recent ready learning number two stays active" in active_txt
    assert "Recent ready learning number three stays active" in active_txt
    assert "Old ready learning from November should archive cleanly" not in active_txt
    assert "Recent ready learning number one overflows cap" not in active_txt

    assert "Old ready learning from November should archive cleanly" in arch_txt
    assert "Recent ready learning number one overflows cap" in arch_txt
    assert "📦 Archived (auto-dream 2026-12-07)" in arch_txt
    assert active_txt.index("## Tagging") > active_txt.index("Recent ready learning number three stays active")


def test_auto_dream_unverified_claim_never_marked_integrated(tmp_path):
    from athena.memory.dream_verifier import run_auto_dream

    rows = [
        "| 2026-12-05 | 2026-12-05-session-S1 | Fixed deployment issue completely | ⏳ Pending |",
        "| 2026-11-10 | 2026-11-10-session-S2 | Verified pipeline green forever | ⏳ Pending |",
    ]
    ws = _make_workspace(tmp_path, rows)
    _write_log(ws["logs"], "2026-12-05-session-S1", "Run result: FAILED exit code 1\n")
    _write_log(ws["logs"], "2026-11-10-session-S2", "Run result: Traceback AssertionError\n")

    res = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=False,
        unverified_retention_days=14,
        now=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc),
    )
    assert res["archived_unverified"] == 1
    active_txt = ws["system"].read_text(encoding="utf-8")
    arch_txt = ws["archive"].read_text(encoding="utf-8")
    assert "Fixed deployment issue completely | ⏳ Pending |" in active_txt
    assert "✅" not in active_txt
    assert "Verified pipeline green forever | ⚠️ Archived (unverified 2026-12-07)" in arch_txt


def test_auto_dream_idempotent_archive_dedup(tmp_path):
    from athena.memory.dream_verifier import run_auto_dream

    rows = [
        "| 2026-11-15 | 2026-11-15-session-S1 | Old unique learning to archive once | ⏳ Pending |",
    ]
    ws = _make_workspace(tmp_path, rows)
    _write_log(ws["logs"], "2026-11-15-session-S1")
    ws["archive"].write_text(
        "# System Learnings Archive\n\n| Date | Session | Learning | Integrated |\n|------|---------|----------|------------|\n"
        "| 2026-11-15 | 2026-11-15-session-S1 | Old unique learning to archive once | 📦 Archived (manual) |\n",
        encoding="utf-8",
    )

    now = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
    run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=False,
        now=now,
    )
    run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=False,
        now=now,
    )
    arch_lines = [line for line in ws["archive"].read_text(encoding="utf-8").splitlines() if "Old unique learning to archive once" in line]
    assert len(arch_lines) == 1


def test_auto_dream_respects_taint_quarantine(tmp_path, monkeypatch):
    from athena.core.taint import mark_tainted
    from athena.memory.dream_verifier import run_auto_dream

    ws = _make_workspace(
        tmp_path,
        ["| 2026-11-01 | 2026-11-01-session-S1 | Should not mutate when tainted | ⏳ Pending |"],
    )
    _write_log(ws["logs"], "2026-11-01-session-S1")
    monkeypatch.setenv("ATHENA_TAINT_STATE_PATH", str(ws["root"] / ".athena" / "runtime" / "taint_state.json"))
    mark_tainted("untrusted_url", "test_quarantine", project_root=ws["root"])
    before = ws["system"].read_text(encoding="utf-8")

    res = run_auto_dream(
        project_root=ws["root"],
        system_path=ws["system"],
        user_path=ws["user"],
        archive_path=ws["archive"],
        state_path=ws["state"],
        session_logs_dir=ws["logs"],
        canonical_path=ws["canonical"],
        gated=False,
        now=datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc),
    )
    assert res["status"] == "blocked"
    assert res["reason"] == "tainted"
    assert ws["system"].read_text(encoding="utf-8") == before


def test_shutdown_wires_auto_dream_background():
    import subprocess

    cli_res = subprocess.run(
        [sys.executable, str(REPO_ROOT / ".agent" / "scripts" / "auto_dream.py"), "--help"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert cli_res.returncode == 0
    assert "--gated" in cli_res.stdout

    shutdown_path = REPO_ROOT / ".agent" / "scripts" / "shutdown.py"
    if shutdown_path.exists():
        shutdown_src = shutdown_path.read_text(encoding="utf-8")
        assert "def auto_dream_background" in shutdown_src
        assert "auto_dream.py" in shutdown_src
        assert "--gated" in shutdown_src
        assert "auto_dream_background()" in shutdown_src


def test_auto_dream_public_hygiene():
    forbidden = ("Winston", "Koh", "ZenithFX", "1700137097", "winstonkoh87")
    for rel in ("src/athena/memory/dream_verifier.py", ".agent/scripts/auto_dream.py"):
        p = REPO_ROOT / rel
        assert p.exists(), f"Missing {rel}"
        txt = p.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in txt, f"Private token {token!r} leaked into {rel}"
