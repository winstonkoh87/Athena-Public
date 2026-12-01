"""
tests/test_sync_to_public_clean_guard.py — Isolated acceptance tests for scripts/sync_to_public.py.

Tests manifest directory rejection, Protocol 413 scoped dirty-sync-set checks,
--apply refusal on uncommitted sync-set changes, and --allow-dirty override using
isolated tmp_path git repositories.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import scripts.sync_to_public as sync_to_public  # noqa: E402
from scripts.sync_to_public import (  # noqa: E402
    check_dirty_sync_set,
    main,
    validate_and_resolve,
)


def _init_git_repo(tmp_path: Path) -> tuple[Path, Path, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "test-local"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.name", "Test"],
        check=True,
        capture_output=True,
    )

    (repo / "allowed.md").write_text("# Clean public doc\n", encoding="utf-8")
    (repo / "private_wip.md").write_text("# Private WIP\n", encoding="utf-8")

    patterns = tmp_path / "patterns.txt"
    patterns.write_text("zz-canary-private-term\n", encoding="utf-8")

    manifest = tmp_path / "manifest.yaml"
    manifest.write_text("root_files:\n  - allowed.md\n", encoding="utf-8")

    subprocess.run(
        ["git", "-C", str(repo), "add", "allowed.md", "private_wip.md"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-m", "init"],
        check=True,
        capture_output=True,
    )
    return repo, manifest, patterns


def test_directory_entry_under_context_is_rejected(tmp_path):
    bad_manifest = {"context": [".context/"]}
    _, errors = validate_and_resolve(bad_manifest, tmp_path)
    assert any("Wholesale directory allowlist for '.context/' found" in e for e in errors)


def test_clean_sync_set_ignores_dirty_files_outside_sync_set(tmp_path):
    repo, _, _ = _init_git_repo(tmp_path)
    (repo / "private_wip.md").write_text("# Modified private WIP\n", encoding="utf-8")
    (repo / "unrelated.tmp").write_text("scratch\n", encoding="utf-8")

    assert check_dirty_sync_set({repo / "allowed.md"}, repo) == []


def test_dirty_sync_set_detects_modified_and_untracked_files(tmp_path):
    repo, _, _ = _init_git_repo(tmp_path)
    (repo / "allowed.md").write_text("# Modified public doc\n", encoding="utf-8")
    (repo / "new_allowed.md").write_text("# Untracked public doc\n", encoding="utf-8")

    dirty = check_dirty_sync_set(
        {repo / "allowed.md", repo / "new_allowed.md"},
        repo,
    )
    assert dirty == ["allowed.md", "new_allowed.md"]


def test_apply_refuses_dirty_sync_set_and_allows_override(tmp_path, monkeypatch, capsys):
    repo, manifest, patterns = _init_git_repo(tmp_path)
    scanner_dir = repo / ".github" / "scripts"
    scanner_dir.mkdir(parents=True)
    shutil.copy2(
        REPO_ROOT / ".github" / "scripts" / "privacy_scan.py",
        scanner_dir / "privacy_scan.py",
    )

    (repo / "allowed.md").write_text("# Modified without commit\n", encoding="utf-8")
    dest = tmp_path / "public"
    dest.mkdir()

    monkeypatch.setattr(sync_to_public, "REPO_ROOT", repo)

    # Dry-run warns but exits 0
    monkeypatch.setattr(
        sys,
        "argv",
        ["sync_to_public.py", "--manifest", str(manifest), "--blocklist", str(patterns)],
    )
    assert main() == 0
    assert "uncommitted changes" in capsys.readouterr().out

    # --apply refuses dirty sync set and copies nothing
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sync_to_public.py",
            "--manifest",
            str(manifest),
            "--blocklist",
            str(patterns),
            "--dest",
            str(dest),
            "--apply",
        ],
    )
    assert main() == 2
    assert list(dest.rglob("*")) == []
    assert "uncommitted changes" in capsys.readouterr().err

    # --apply --allow-dirty succeeds
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sync_to_public.py",
            "--manifest",
            str(manifest),
            "--blocklist",
            str(patterns),
            "--dest",
            str(dest),
            "--apply",
            "--allow-dirty",
        ],
    )
    assert main() == 0
    assert (dest / "allowed.md").exists()
