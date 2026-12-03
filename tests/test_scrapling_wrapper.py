"""Unit tests for SSRF-hardened examples/scripts/scrapling_wrapper.py."""

from __future__ import annotations

import socket
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

EXAMPLES_SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "examples" / "scripts"
sys.path.insert(0, str(EXAMPLES_SCRIPTS_DIR))

import scrapling_wrapper as sw  # noqa: E402


class TestValidateUrlSSRF:
    """Block loopback, private, link-local, metadata, and non-HTTP schemes."""

    def test_blocks_non_http_schemes_and_empty_host(self) -> None:
        for bad in (
            "file:///etc/passwd",
            "ftp://example.com/a",
            "javascript:alert(1)",
            "https://",
        ):
            ok, reason = sw.validate_url(bad)
            assert ok is False, f"Expected reject for {bad}, got ok=True"
            assert reason

    def test_blocks_literal_private_loopback_and_metadata_ips(self) -> None:
        targets = (
            "http://127.0.0.1:9999/admin",
            "http://localhost/api",
            "http://mybox.local/status",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.1/internal",
            "http://172.16.0.5/metrics",
            "http://192.168.1.1/",
            "http://[::1]:8080/",
            "http://0.0.0.0:8000/",
        )
        for url in targets:
            ok, reason = sw.validate_url(url)
            assert ok is False, f"SSRF guard failed to block {url}"
            assert reason

    def test_blocks_dns_rebinding_to_private_ip(self) -> None:
        fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.20.30.40", 443))]
        with patch.object(sw.socket, "getaddrinfo", return_value=fake_addr):
            ok, reason = sw.validate_url("https://internal.corp.example/secret")
        assert ok is False
        assert "blocked" in reason.lower() or "private" in reason.lower()

    def test_allows_public_ip_resolution(self) -> None:
        fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        with patch.object(sw.socket, "getaddrinfo", return_value=fake_addr):
            ok, reason = sw.validate_url("https://example.com/page")
        assert ok is True, f"Expected allow for public URL, got reason={reason}"
        assert reason == ""


class TestFetchUrlContract:
    """Verify tiered fetching, RAG Markdown, selector extraction, and safety boundaries."""

    def test_ssrf_url_aborts_before_any_network_call(self) -> None:
        with patch.object(sw, "_fetch_with_scrapling") as mock_fetch:
            res = sw.fetch_url("http://169.254.169.254/latest/meta-data/")
        assert res["status"] == "error"
        mock_fetch.assert_not_called()

    def test_http_mode_markdown_with_mocked_scrapling(self) -> None:
        fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        fake_page = SimpleNamespace(
            markdown=lambda: "# Example Domain\n\nHello world.",
            html_content="<html><body><h1>Example Domain</h1></body></html>",
            text="Example Domain",
        )
        fake_fetcher_cls = MagicMock()
        fake_fetcher_cls.get.return_value = fake_page
        fake_stealth_cls = MagicMock()

        with (
            patch.object(sw.socket, "getaddrinfo", return_value=fake_addr),
            patch.object(
                sw,
                "_load_scrapling_fetchers",
                return_value=(fake_fetcher_cls, fake_stealth_cls, "0.5.2"),
            ),
        ):
            res = sw.fetch_url("https://example.com", mode="http", markdown=True, max_chars=5000)

        assert res["status"] == "success"
        assert res["mode"] == "http"
        assert res["format"] == "markdown"
        assert res["engine"] == "scrapling/0.5.2"
        assert "# Example Domain" in res["content"]
        fake_fetcher_cls.get.assert_called_once()
        fake_stealth_cls.fetch.assert_not_called()

    def test_dynamic_mode_never_enables_captcha_bypass_or_custom_exec_paths(self) -> None:
        fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        fake_el = SimpleNamespace(text="Price: $42", html_content="<span>Price: $42</span>")
        fake_page = SimpleNamespace(
            css=MagicMock(return_value=[fake_el]),
            html_content="<div><span>Price: $42</span></div>",
        )
        fake_fetcher_cls = MagicMock()
        fake_stealth_cls = MagicMock()
        fake_stealth_cls.fetch.return_value = fake_page

        with (
            patch.object(sw.socket, "getaddrinfo", return_value=fake_addr),
            patch.object(
                sw,
                "_load_scrapling_fetchers",
                return_value=(fake_fetcher_cls, fake_stealth_cls, "0.5.2"),
            ),
        ):
            res = sw.fetch_url(
                "https://example.com",
                mode="dynamic",
                selector="span.price",
                adaptive=True,
                max_chars=2000,
            )

        assert res["status"] == "success"
        assert res["mode"] == "dynamic"
        assert res["format"] == "selector"
        assert "Price: $42" in res["content"]

        _, kwargs = fake_stealth_cls.fetch.call_args
        assert kwargs.get("solve_cloudflare") is not True
        assert "executable_path" not in kwargs
        assert "cdp_url" not in kwargs

    def test_max_chars_clamped_and_truncates_output(self) -> None:
        fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        long_md = "A" * 5000
        fake_page = SimpleNamespace(markdown=lambda: long_md, html_content=long_md)
        fake_fetcher_cls = MagicMock()
        fake_fetcher_cls.get.return_value = fake_page

        with (
            patch.object(sw.socket, "getaddrinfo", return_value=fake_addr),
            patch.object(
                sw,
                "_load_scrapling_fetchers",
                return_value=(fake_fetcher_cls, MagicMock(), "0.5.2"),
            ),
        ):
            res = sw.fetch_url("https://example.com", mode="http", markdown=True, max_chars=50)

        assert res["status"] == "success"
        assert len(res["content"]) == 1000
        assert res["length"] == 5000
