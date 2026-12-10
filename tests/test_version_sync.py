"""
Test version consistency across project configuration and Python package.
"""

import importlib.util
import re
from pathlib import Path

import athena


def _load_sync_version_module(root: Path):
    spec = importlib.util.spec_from_file_location("sync_version_under_test", root / "scripts" / "sync_version.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_version_alignment():
    root = Path(__file__).resolve().parent.parent
    pyproject = root / "pyproject.toml"
    assert pyproject.exists()

    content = pyproject.read_text(encoding="utf-8")
    match = re.search(r'version\s*=\s*"([^"]+)"', content)
    assert match is not None
    ssot_version = match.group(1)

    assert athena.__version__ == ssot_version


def test_sync_version_exempts_third_party_upstream_provenance():
    """Upstream owner/repo provenance citations must be exempted without masking Athena claims."""
    root = Path(__file__).resolve().parent.parent
    mod = _load_sync_version_module(root)

    assert mod._is_exempt(
        ".agent/skills/sample/SKILL.md",
        "> Shield *(ported from `blader/humanizer` v4.0.0)*",
    ) is not None
    assert mod._is_exempt(
        ".agent/skills/sample/SKILL.md",
        "*v4.2 — Selective `blader/humanizer` v4.0.0 port: added rules.*",
    ) is not None
    assert mod._is_exempt(
        ".agent/skills/sample/audit.py",
        "# structural tells (ported from blader/humanizer v4.0.0)",
    ) is not None


def test_sync_version_does_not_exempt_athena_version_claims():
    """Negative mutation guard: Athena-owned and bare version claims remain unexempted."""
    root = Path(__file__).resolve().parent.parent
    mod = _load_sync_version_module(root)

    assert mod._is_exempt("docs/GUIDE.md", "Requires Athena v9.9.9") is None
    assert mod._is_exempt("docs/GUIDE.md", "ported from org/Athena v9.9.9") is None
    assert mod._is_exempt("docs/GUIDE.md", "ported from org/Athena-Public v9.9.9") is None
    assert mod._is_exempt("docs/GUIDE.md", "adapted from athena/core v9.9.9") is None


def test_sync_version_exempts_context_plans():
    """Dated remediation plans under .context/plans/ are exempt without shielding docs/."""
    root = Path(__file__).resolve().parent.parent
    mod = _load_sync_version_module(root)

    assert mod._is_exempt(
        ".context/plans/2026-12-08-bilateral-calibration-remediation-plan.md",
        "  - `META_LEARNING.md` was last updated `2026-06-28` (`v1.2.1`, 1,751 logs)",
    ) is not None
    assert mod._is_exempt("docs/plans/roadmap.md", "Ships Athena v9.9.9") is None
