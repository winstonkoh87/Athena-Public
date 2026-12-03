#!/usr/bin/env python3
"""
Scrapling Wrapper for Project Athena (Sovereign Acquisition)

Security hardening:
- Strict SSRF guard: blocks non-HTTP(S) schemes, localhost/.local/.internal,
  loopback, private, link-local (169.254.169.254), multicast, reserved, and
  unspecified IPs both literally and after DNS resolution.
- CLI-only execution: never exposes unauthenticated ScraplingMCPServer and never
  passes solve_cloudflare=True, executable_path, or cdp_url.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import logging
import socket
from urllib.parse import urlparse

logging.basicConfig(level=logging.ERROR)

_ALLOWED_SCHEMES = {"http", "https"}
_BLOCKED_HOST_SUFFIXES = (".local", ".internal", ".localhost")
_MIN_CHARS = 1000
_MAX_CHARS = 500000


def _is_blocked_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Return True if the IP address is non-public or unsafe for outbound fetch."""
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_url(url: str) -> tuple[bool, str]:
    """Validate URL scheme and verify resolved IPs are public (SSRF guard)."""
    try:
        parsed = urlparse(url.strip())
    except ValueError as exc:
        return False, f"Invalid URL: {exc}"

    if parsed.scheme.lower() not in _ALLOWED_SCHEMES:
        return False, f"Blocked scheme: {parsed.scheme or '<empty>'}"

    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Missing hostname"

    if host == "localhost" or host.endswith(_BLOCKED_HOST_SUFFIXES):
        return False, f"Blocked internal host: {host}"

    try:
        lit_ip = ipaddress.ip_address(host)
    except ValueError:
        lit_ip = None

    if lit_ip is not None:
        if _is_blocked_ip(lit_ip):
            return False, f"Blocked non-public IP: {lit_ip}"
        return True, ""

    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        return False, f"DNS resolution failed for {host}: {exc}"

    resolved_ips = []
    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        raw_ip = sockaddr[0].split("%", 1)[0]
        try:
            ip_obj = ipaddress.ip_address(raw_ip)
        except ValueError:
            continue
        resolved_ips.append(ip_obj)
        if _is_blocked_ip(ip_obj):
            return False, f"Blocked resolved private/internal IP {ip_obj} for {host}"

    if not resolved_ips:
        return False, f"No routable IP resolved for {host}"
    return True, ""


def _load_scrapling_fetchers():
    """Import Scrapling fetchers lazily so SSRF guard and tests work standalone."""
    import scrapling
    from scrapling.fetchers import Fetcher, StealthyFetcher

    version = getattr(scrapling, "__version__", "unknown")
    return Fetcher, StealthyFetcher, version


def _extract_page_content(
    page,
    *,
    markdown: bool = False,
    selector: str | None = None,
    adaptive: bool = False,
) -> tuple[str, str]:
    """Extract selector text, RAG Markdown, or raw HTML from a Scrapling/HTTP page."""
    if selector:
        try:
            nodes = page.css(selector, adaptive=adaptive) if adaptive else page.css(selector)
        except TypeError:
            nodes = page.css(selector)
        chunks = []
        for node in nodes:
            txt = getattr(node, "text", None)
            if txt:
                chunks.append(str(txt).strip())
            elif hasattr(node, "html_content") and node.html_content:
                chunks.append(str(node.html_content).strip())
            else:
                chunks.append(str(node).strip())
        return "\n\n".join(c for c in chunks if c), "selector"

    if markdown and hasattr(page, "markdown") and callable(page.markdown):
        md_val = page.markdown()
        if md_val:
            return str(md_val), "markdown"

    if hasattr(page, "html_content") and page.html_content:
        return str(page.html_content), "html"
    if hasattr(page, "text") and page.text:
        return str(page.text), "html"
    if hasattr(page, "content") and page.content:
        raw = page.content
        return (raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)), "html"
    return str(page), "html"


def _fetch_with_scrapling(url: str, mode: str, headless: bool) -> tuple[object, str]:
    """Fetch URL using Scrapling Fetcher (http) or StealthyFetcher (dynamic)."""
    fetcher_cls, stealth_cls, version = _load_scrapling_fetchers()
    if mode == "dynamic":
        # Security boundary: never enable solve_cloudflare, executable_path, or cdp_url.
        page = stealth_cls.fetch(url, headless=headless, disable_resources=True)
    else:
        page = fetcher_cls.get(url, stealthy_headers=True)
    return page, f"scrapling/{version}"


def _fetch_with_httpx(url: str) -> tuple[object, str]:
    """Minimal fallback when Scrapling is absent in the caller's Python env."""
    import httpx

    resp = httpx.get(url, follow_redirects=False, timeout=15.0)
    resp.raise_for_status()
    return resp, f"httpx/{getattr(httpx, '__version__', 'unknown')}"


def fetch_url(
    url: str,
    *,
    mode: str = "http",
    markdown: bool = False,
    selector: str | None = None,
    adaptive: bool = False,
    headless: bool = True,
    max_chars: int = 100000,
) -> dict:
    """Safely fetch and extract a public URL with SSRF protection."""
    ok, reason = validate_url(url)
    if not ok:
        return {"status": "error", "url": url, "error": reason}

    if mode not in {"http", "dynamic"}:
        return {"status": "error", "url": url, "error": f"Invalid mode: {mode}"}

    limit = max(_MIN_CHARS, min(int(max_chars), _MAX_CHARS))

    try:
        try:
            page, engine = _fetch_with_scrapling(url, mode=mode, headless=headless)
        except ImportError:
            if mode == "dynamic":
                return {
                    "status": "error",
                    "url": url,
                    "error": "Scrapling is not installed in this Python environment for dynamic mode.",
                }
            page, engine = _fetch_with_httpx(url)

        content, fmt = _extract_page_content(
            page, markdown=markdown, selector=selector, adaptive=adaptive
        )
        return {
            "status": "success",
            "url": url,
            "mode": mode,
            "format": fmt,
            "engine": engine,
            "length": len(content),
            "content": content[:limit],
        }
    except Exception as exc:
        return {"status": "error", "url": url, "mode": mode, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SSRF-hardened Scrapling Acquisition Wrapper"
    )
    parser.add_argument("--url", type=str, help="Public HTTP(S) URL to fetch")
    parser.add_argument(
        "--mode",
        choices=["http", "dynamic"],
        default="http",
        help="Fetcher tier: fast TLS-impersonating http (default) or headless dynamic",
    )
    parser.add_argument(
        "--markdown",
        action="store_true",
        help="Return RAG-ready Markdown via Scrapling page.markdown()",
    )
    parser.add_argument(
        "--selector",
        type=str,
        default=None,
        help="Optional CSS selector to extract specific elements",
    )
    parser.add_argument(
        "--adaptive",
        action="store_true",
        help="Enable Scrapling adaptive element tracking for --selector",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=100000,
        help="Max characters returned (clamped 1000..500000)",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run dynamic mode with visible browser instead of headless",
    )
    parser.add_argument("--test", action="store_true", help="Run self-test against example.com")
    args = parser.parse_args()

    if args.test:
        print("Running Scrapling acquisition + SSRF self-test...")
        ssrf_res = fetch_url("http://169.254.169.254/latest/meta-data/")
        if ssrf_res["status"] != "error":
            print("FAIL: SSRF guard did not block metadata IP")
            return 1
        res = fetch_url("https://example.com", mode="http", markdown=True)
        if res["status"] == "success":
            print(f"PASS: {res['engine']} ({res['length']} chars, format={res['format']})")
            return 0
        print(f"FAIL: {res['error']}")
        return 1

    if args.url:
        out = fetch_url(
            args.url,
            mode=args.mode,
            markdown=args.markdown,
            selector=args.selector,
            adaptive=args.adaptive,
            headless=not args.headed,
            max_chars=args.max_chars,
        )
        print(json.dumps(out))
        return 0 if out["status"] == "success" else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
