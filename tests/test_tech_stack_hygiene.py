"""Tests enforcing modern 2026 tech-stack hygiene across Athena."""

from __future__ import annotations

import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parent.parent

RETIRED_GEMINI_IDS = (
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-2.0-flash",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-3-flash-preview",
)


def test_no_retired_gemini_defaults_in_active_code() -> None:
    """Active SDK, scripts, and CI scripts must not hardcode retired Gemini model IDs."""
    hits: list[str] = []
    scan_roots = (
        REPO_ROOT / "src",
        REPO_ROOT / "scripts",
        REPO_ROOT / ".github" / "scripts",
    )
    for root in scan_roots:
        for py_file in sorted(root.rglob("*.py")):
            if "__pycache__" in py_file.parts:
                continue
            text = py_file.read_text(encoding="utf-8", errors="ignore")
            for model_id in RETIRED_GEMINI_IDS:
                if f'"{model_id}"' in text or f"'{model_id}'" in text:
                    hits.append(f"{py_file.relative_to(REPO_ROOT)}: {model_id}")
    assert hits == [], f"Found retired Gemini model defaults: {hits}"


def test_no_deprecated_google_generativeai_in_scripts_readme() -> None:
    """Script guides must reference google-genai, not deprecated google-generativeai."""
    examples_readme = REPO_ROOT / "examples" / "scripts" / "README.md"
    if examples_readme.exists():
        readme = examples_readme.read_text(encoding="utf-8")
        assert "google-generativeai" not in readme
        assert "google-genai" in readme
    else:
        scripts_readme = (REPO_ROOT / "scripts" / "README.md").read_text(encoding="utf-8")
        assert "google-generativeai" not in scripts_readme


def test_mcp_tool_count_synced_across_docs() -> None:
    """MCP tool count in ARCHITECTURE.md, docs/ARCHITECTURE.md, and docs/SPEC_SHEET.md must match mcp_server.py."""
    mcp_src = (REPO_ROOT / "src" / "athena" / "mcp_server.py").read_text(encoding="utf-8")
    tool_count = len(re.findall(r"^\s*@mcp\.tool\b", mcp_src, flags=re.MULTILINE))
    assert tool_count == 20, f"Expected 20 @mcp.tool definitions, found {tool_count}"

    for rel in ("ARCHITECTURE.md", "docs/ARCHITECTURE.md", "docs/SPEC_SHEET.md"):
        doc = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "19 Athena" not in doc, f"Stale '19 Athena' in {rel}"
        assert "19 tools" not in doc, f"Stale '19 tools' in {rel}"
        assert "20" in doc, f"Missing updated 20 tool count in {rel}"
        assert "calibration_status" in doc, f"Missing calibration_status in {rel}"


def test_spec_sheet_reflects_ci_and_fast_boot() -> None:
    """docs/SPEC_SHEET.md must accurately reflect live GitHub Actions CI and MinMax <1.0s boot."""
    spec = (REPO_ROOT / "docs" / "SPEC_SHEET.md").read_text(encoding="utf-8")
    assert "None (single-user local tool)" not in spec
    assert "~1m 45s" not in spec


def test_pyproject_supports_py314_and_optional_web_ingest() -> None:
    """pyproject.toml must list Python 3.14 classifier and optional web/ingest dependency groups."""
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    if tomllib is not None:
        data = tomllib.loads(pyproject_text)
        classifiers = data["project"]["classifiers"]
        extras = data["project"]["optional-dependencies"]
        assert "Programming Language :: Python :: 3.14" in classifiers
        assert "web" in extras
        assert "ingest" in extras
    else:
        assert "Programming Language :: Python :: 3.14" in pyproject_text
        assert "\nweb = [" in pyproject_text
        assert "\ningest = [" in pyproject_text
