"""
tests/test_robots_guard.py — Acceptance tests for .agent/scripts/check_robots_guard.py.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / ".agent" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from check_robots_guard import main  # noqa: E402

CLEAN_ROBOTS = """\
# SEO-tool crawlers blocked
User-agent: AhrefsBot
User-agent: SemrushBot
User-agent: Bytespider
Disallow: /

# AI-API bots slowed with duplicated Disallow lines
User-agent: ShapBot
User-agent: ExaSearchBot
Crawl-delay: 10
Allow: /
Disallow: /api/
Disallow: /ask
Disallow: /bills?

User-agent: *
Allow: /
Disallow: /api/
Disallow: /ask
Disallow: /bills?

Sitemap: https://example.test/sitemap.xml
"""


def test_clean_robots_passes_strict(tmp_path):
    robots = tmp_path / "robots.txt"
    robots.write_text(CLEAN_ROBOTS, encoding="utf-8")
    assert main([str(robots), "--strict"]) == 0


def test_named_group_disallow_leak_fails_and_override_passes(tmp_path, capsys):
    robots = tmp_path / "robots.txt"
    robots.write_text(
        """\
User-agent: AhrefsBot
Disallow: /

User-agent: ShapBot
Crawl-delay: 10
Allow: /

User-agent: *
Allow: /
Disallow: /api/
""",
        encoding="utf-8",
    )

    rc = main([str(robots), "--json"])
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is False
    assert any(f["rule"] == "NAMED_GROUP_DISALLOW_LEAK" for f in payload["findings"])

    assert main([str(robots), "--allow-group-override", "ShapBot"]) == 0


def test_sitemap_blocked_by_disallow_fails(tmp_path, capsys):
    robots = tmp_path / "robots.txt"
    robots.write_text(
        """\
User-agent: AhrefsBot
Disallow: /

User-agent: *
Allow: /
Disallow: /api/

Sitemap: https://example.test/api/sitemap.xml
""",
        encoding="utf-8",
    )

    rc = main([str(robots), "--json"])
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert any(f["rule"] == "SITEMAP_BLOCKED_BY_DISALLOW" for f in payload["findings"])


def test_strict_vs_default_for_api_and_seo_warnings(tmp_path, capsys):
    robots = tmp_path / "robots.txt"
    robots.write_text(
        """\
User-agent: *
Allow: /
""",
        encoding="utf-8",
    )

    assert main([str(robots), "--json"]) == 0
    payload_warn = json.loads(capsys.readouterr().out)
    rules = {f["rule"] for f in payload_warn["findings"]}
    assert "MISSING_API_DISALLOW" in rules
    assert "MISSING_SEO_BOT_BLOCK" in rules
    assert payload_warn["errors"] == 0
    assert payload_warn["warnings"] == 2

    assert main([str(robots), "--strict", "--json"]) == 1
    payload_strict = json.loads(capsys.readouterr().out)
    assert payload_strict["errors"] == 2


def test_empty_or_comment_only_robots_fails_closed(tmp_path):
    robots = tmp_path / "robots.txt"
    robots.write_text("# comment only\n\n", encoding="utf-8")
    assert main([str(robots)]) == 2


def test_headers_miss_and_missing_smaxage_fail(tmp_path, capsys):
    headers = tmp_path / "headers.txt"
    headers.write_text(
        """\
HTTP/2 200
date: Wed, 02 Dec 2026 08:54:20 GMT
content-type: text/html; charset=utf-8
cache-control: public
x-vercel-cache: MISS
cf-cache-status: DYNAMIC
""",
        encoding="utf-8",
    )

    rc = main(["--headers", str(headers), "--json"])
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    rules = {f["rule"] for f in payload["findings"]}
    assert "MISSING_EDGE_SMAXAGE" in rules
    assert "EDGE_CACHE_MISS" in rules


def test_headers_multihop_redirect_passes_final_block(tmp_path, capsys):
    headers = tmp_path / "redirect_headers.txt"
    headers.write_text(
        """\
HTTP/2 301
location: https://example.test/debate/56171
cache-control: public

HTTP/2 200
content-type: text/html; charset=utf-8
cache-control: public, s-maxage=3600, stale-while-revalidate=86400
x-vercel-cache: HIT
cf-cache-status: DYNAMIC
""",
        encoding="utf-8",
    )

    rc = main(["--headers", str(headers), "--strict", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is True
    assert payload["meta"]["status_line"] == "HTTP/2 200"


def test_headers_stdin_and_fail_closed_garbage(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("not http headers at all\n"))
    assert main(["--headers-stdin"]) == 2

    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO("HTTP/2 200\ncache-control: private, no-store\n"),
    )
    rc = main(["--headers-stdin", "--json"])
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert any(f["rule"] == "NON_CACHEABLE_PUBLIC_SSR" for f in payload["findings"])
