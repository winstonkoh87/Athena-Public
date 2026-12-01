"""
tests/test_html_contrast.py — Acceptance tests for .agent/scripts/check_html_contrast.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / ".agent" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from check_html_contrast import (  # noqa: E402
    contrast_ratio,
    extract_css_tokens,
    main,
    parse_color,
)


def test_wcag_contrast_ratio_known_values():
    white = parse_color("#ffffff")
    black = parse_color("#000000")
    assert white is not None and black is not None
    assert contrast_ratio(white, black) == pytest.approx(21.0, abs=0.01)

    grey_fail = parse_color("#777777")
    grey_pass = parse_color("#767676")
    assert grey_fail is not None and grey_pass is not None
    assert contrast_ratio(grey_fail, white) < 4.5
    assert contrast_ratio(grey_pass, white) >= 4.5

    assert parse_color("#fff") == (255, 255, 255)
    assert parse_color("#000") == (0, 0, 0)
    assert parse_color("rgb(255, 255, 255)") == (255, 255, 255)


def test_extract_css_tokens_resolves_var_aliases():
    css = ":root { --bg: #0f1117; --surface: var(--bg); --text: #e4e4e7; }"
    tokens = extract_css_tokens(css)
    assert tokens["bg"] == (15, 17, 23)
    assert tokens["surface"] == (15, 17, 23)
    assert tokens["text"] == (228, 228, 231)


def test_html_passing_palette_exits_0(tmp_path):
    html = tmp_path / "pass.html"
    html.write_text(
        """<!DOCTYPE html>
<html><head><style>
:root {
  --bg: #0f1117; --surface: #1a1d2e; --text: #e4e4e7;
  --text-muted: #a1a1aa; --success: #22c55e; --danger: #f87171;
}
</style></head><body></body></html>
""",
        encoding="utf-8",
    )
    assert main([str(html)]) == 0


def test_html_failing_palette_exits_1(tmp_path, capsys):
    html = tmp_path / "fail.html"
    html.write_text(
        """<!DOCTYPE html>
<html><head><style>
:root {
  --bg: #0f1117; --surface: #1a1d2e; --text: #e4e4e7;
  --text-muted: #71717a;
}
</style></head><body></body></html>
""",
        encoding="utf-8",
    )
    rc = main([str(html)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "FAIL" in out
    assert "text-muted" in out


def test_zero_checkable_pairs_fails_closed_exit_2(tmp_path):
    html = tmp_path / "empty.html"
    html.write_text("<html><body><p>No tokens</p></body></html>", encoding="utf-8")
    assert main([str(html)]) == 2


def test_explicit_pair_override_and_json_output(tmp_path, capsys):
    html = tmp_path / "pair.html"
    html.write_text(
        """<html><head><style>
:root { --surface: #1a1d2e; --fg: #71717a; }
</style></head><body></body></html>
""",
        encoding="utf-8",
    )
    rc = main([str(html), "--pair", "fg:surface:3.0", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] == 1
    assert payload["failed"] == 0
    assert len(payload["results"]) == 1
