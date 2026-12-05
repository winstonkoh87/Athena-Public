#!/usr/bin/env python3
"""
check_robots_guard.py — Executable Crawler Cost-Defense & Edge-Cache Gate.

Audits:
  1. robots.txt (RFC 9309):
     - NAMED_GROUP_DISALLOW_LEAK (ERROR): Named User-agent groups must duplicate
       User-agent: * Disallow rules (unless full Disallow: / or --allow-group-override).
     - SITEMAP_BLOCKED_BY_DISALLOW (ERROR): Sitemap URLs must not be blocked by
       User-agent: * Disallow rules.
     - MISSING_API_DISALLOW (WARN, ERROR with --strict): User-agent: * should
       disallow /api/ to stop serverless edge-cache bypasses.
     - MISSING_SEO_BOT_BLOCK (WARN, ERROR with --strict): Block zero-referral
       SEO scrapers (AhrefsBot, SemrushBot, Bytespider, etc.) when * allows crawl.
  2. Public SSR HTTP response headers (--headers / --headers-stdin):
     - NON_CACHEABLE_PUBLIC_SSR (ERROR): Cache-Control contains private or no-store.
     - MISSING_EDGE_SMAXAGE (ERROR): Cache-Control lacks s-maxage=<N> with N > 0.
     - EDGE_CACHE_MISS (ERROR): CDN cache headers report MISS/DYNAMIC/BYPASS/EXPIRED
       with no CDN layer reporting HIT/STALE/REVALIDATED.
     - MISSING_SWR (WARN, ERROR with --strict): Cache-Control lacks stale-while-revalidate.

Exit codes:
  0 = pass
  1 = audit finding failure
  2 = fail-closed (missing file, empty/unparseable input, invalid args)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

SEO_SCRAPER_BOTS = frozenset(
    {
        "ahrefsbot",
        "semrushbot",
        "bytespider",
        "mj12bot",
        "dataforseobot",
        "dotbot",
        "blexbot",
        "siteauditbot",
        "serpstatbot",
    }
)

BAD_CACHE_STATUSES = frozenset({"MISS", "DYNAMIC", "BYPASS", "EXPIRED"})
GOOD_CACHE_STATUSES = frozenset({"HIT", "STALE", "REVALIDATED"})
CDN_CACHE_HEADERS = ("x-vercel-cache", "cf-cache-status", "x-cache")


@dataclass
class Finding:
    rule: str
    severity: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
        }


@dataclass
class RobotGroup:
    agents: list[str] = field(default_factory=list)
    disallows: list[str] = field(default_factory=list)
    allows: list[str] = field(default_factory=list)


def parse_robots_txt(content: str) -> tuple[list[RobotGroup], list[str]]:
    """Parse RFC 9309 robots.txt into rule groups and Sitemap URLs."""
    groups: list[RobotGroup] = []
    sitemaps: list[str] = []
    current_group: RobotGroup | None = None
    in_rule_section = False

    for raw_line in content.splitlines():
        clean = raw_line.split("#", 1)[0].strip()
        if not clean or ":" not in clean:
            continue

        key, _, val = clean.partition(":")
        directive = key.strip().lower()
        value = val.strip()

        if directive == "sitemap":
            if value:
                sitemaps.append(value)
            continue

        if directive == "user-agent":
            if not value:
                continue
            if current_group is None or in_rule_section:
                current_group = RobotGroup()
                groups.append(current_group)
                in_rule_section = False
            current_group.agents.append(value)
            continue

        if current_group is None:
            continue

        in_rule_section = True
        if directive == "disallow" and value:
            current_group.disallows.append(value)
        elif directive == "allow" and value:
            current_group.allows.append(value)

    return groups, sitemaps


def _robots_pattern_matches(pattern: str, path: str) -> bool:
    """Match an RFC 9309 Allow/Disallow pattern against a URL path."""
    if not pattern:
        return False
    anchored_end = pattern.endswith("$")
    body = pattern[:-1] if anchored_end else pattern
    regex = "^" + ".*".join(re.escape(part) for part in body.split("*"))
    if anchored_end:
        regex += "$"
    return re.match(regex, path) is not None


def _is_path_blocked(path: str, disallows: list[str], allows: list[str]) -> str | None:
    """Return blocking disallow rule if path is blocked under RFC 9309 longest-match."""
    best_disallow_len = -1
    best_disallow_rule: str | None = None
    for rule in disallows:
        if _robots_pattern_matches(rule, path) and len(rule) > best_disallow_len:
            best_disallow_len = len(rule)
            best_disallow_rule = rule

    if best_disallow_rule is None:
        return None

    best_allow_len = -1
    for rule in allows:
        if _robots_pattern_matches(rule, path) and len(rule) > best_allow_len:
            best_allow_len = len(rule)

    if best_allow_len >= best_disallow_len:
        return None
    return best_disallow_rule


def audit_robots_txt(
    content: str,
    *,
    strict: bool = False,
    allow_group_override: set[str] | None = None,
) -> tuple[list[Finding], dict[str, object]]:
    """Audit parsed robots.txt rules; raises ValueError if fail-closed empty."""
    groups, sitemaps = parse_robots_txt(content)
    if not groups:
        raise ValueError("No User-agent groups found in robots.txt.")

    overrides = {a.lower() for a in (allow_group_override or set())}
    wildcard_disallows: list[str] = []
    wildcard_allows: list[str] = []
    for grp in groups:
        if any(agent == "*" for agent in grp.agents):
            for rule in grp.disallows:
                if rule not in wildcard_disallows:
                    wildcard_disallows.append(rule)
            for rule in grp.allows:
                if rule not in wildcard_allows:
                    wildcard_allows.append(rule)

    findings: list[Finding] = []
    warn_severity = "ERROR" if strict else "WARN"

    # 1. Named group override leak check (RFC 9309: named group ignores *)
    for grp in groups:
        named_agents = [
            agent for agent in grp.agents if agent != "*" and agent.lower() not in overrides
        ]
        if not named_agents:
            continue
        if "/" in grp.disallows:
            continue
        missing_rules = [rule for rule in wildcard_disallows if rule not in grp.disallows]
        if missing_rules:
            findings.append(
                Finding(
                    rule="NAMED_GROUP_DISALLOW_LEAK",
                    severity="ERROR",
                    message=(
                        f"Named group ({', '.join(named_agents)}) omits wildcard Disallow "
                        f"rule(s): {', '.join(missing_rules)} (RFC 9309 ignores User-agent: *)."
                    ),
                )
            )

    # 2. Sitemap accessibility check against User-agent: *
    for sitemap_url in sitemaps:
        parsed_path = urlparse(sitemap_url).path or "/"
        blocking_rule = _is_path_blocked(parsed_path, wildcard_disallows, wildcard_allows)
        if blocking_rule is not None:
            findings.append(
                Finding(
                    rule="SITEMAP_BLOCKED_BY_DISALLOW",
                    severity="ERROR",
                    message=(
                        f"Sitemap '{sitemap_url}' (path '{parsed_path}') is blocked by "
                        f"User-agent: * Disallow: {blocking_rule}."
                    ),
                )
            )

    # 3. Serverless /api/ disallow check
    wildcard_blocks_all = "/" in wildcard_disallows
    has_api_disallow = any(
        rule in ("/api", "/api/", "/api*", "/api/*") for rule in wildcard_disallows
    )
    if not wildcard_blocks_all and not has_api_disallow:
        findings.append(
            Finding(
                rule="MISSING_API_DISALLOW",
                severity=warn_severity,
                message="User-agent: * does not disallow /api/ (serverless edge-cache bypass risk).",
            )
        )

    # 4. Zero-referral SEO scraper block check
    seo_bot_blocked = any(
        "/" in grp.disallows and any(agent.lower() in SEO_SCRAPER_BOTS for agent in grp.agents)
        for grp in groups
    )
    if not wildcard_blocks_all and not seo_bot_blocked:
        findings.append(
            Finding(
                rule="MISSING_SEO_BOT_BLOCK",
                severity=warn_severity,
                message=(
                    "No zero-referral SEO scraper bot (e.g., AhrefsBot, SemrushBot, Bytespider) "
                    "is blocked with Disallow: /."
                ),
            )
        )

    meta: dict[str, object] = {
        "groups": len(groups),
        "sitemaps": len(sitemaps),
        "wildcard_disallows": len(wildcard_disallows),
    }
    return findings, meta


def parse_final_http_headers(raw_headers: str) -> tuple[str, dict[str, str]]:
    """Parse raw curl -sI output and return (status_line, lowercase_header_map) for final block."""
    blocks: list[tuple[str, dict[str, str]]] = []
    current_status: str | None = None
    current_headers: dict[str, str] = {}

    for raw_line in raw_headers.splitlines():
        line = raw_line.rstrip("\r\n")
        if not line.strip():
            if current_status is not None:
                blocks.append((current_status, current_headers))
                current_status = None
                current_headers = {}
            continue

        if line.upper().startswith("HTTP/"):
            if current_status is not None:
                blocks.append((current_status, current_headers))
            current_status = line.strip()
            current_headers = {}
            continue

        if current_status is not None and ":" in line:
            key, _, val = line.partition(":")
            hkey = key.strip().lower()
            hval = val.strip()
            if hkey in current_headers:
                current_headers[hkey] = f"{current_headers[hkey]}, {hval}"
            else:
                current_headers[hkey] = hval

    if current_status is not None:
        blocks.append((current_status, current_headers))

    if not blocks:
        raise ValueError("No HTTP status line found in header input.")

    final_status, final_headers = blocks[-1]
    if not final_headers:
        raise ValueError("Final HTTP response block contains no headers.")

    return final_status, final_headers


def _parse_cache_control(header_val: str) -> dict[str, str | None]:
    directives: dict[str, str | None] = {}
    for part in header_val.split(","):
        token = part.strip()
        if not token:
            continue
        if "=" in token:
            k, _, v = token.partition("=")
            directives[k.strip().lower()] = v.strip().strip('"')
        else:
            directives[token.lower()] = None
    return directives


def audit_http_headers(raw_headers: str, *, strict: bool = False) -> tuple[list[Finding], dict[str, object]]:
    """Audit public SSR edge-cache headers on the final HTTP response block."""
    status_line, headers = parse_final_http_headers(raw_headers)
    findings: list[Finding] = []
    warn_severity = "ERROR" if strict else "WARN"

    cc_raw = headers.get("cache-control", "")
    directives = _parse_cache_control(cc_raw)

    if "private" in directives or "no-store" in directives:
        findings.append(
            Finding(
                rule="NON_CACHEABLE_PUBLIC_SSR",
                severity="ERROR",
                message=f"Cache-Control '{cc_raw}' marks public SSR response as private/no-store.",
            )
        )
    else:
        smax_raw = directives.get("s-maxage")
        smax_ok = False
        if smax_raw is not None:
            try:
                smax_ok = int(smax_raw) > 0
            except ValueError:
                smax_ok = False
        if not smax_ok:
            findings.append(
                Finding(
                    rule="MISSING_EDGE_SMAXAGE",
                    severity="ERROR",
                    message=(
                        f"Cache-Control '{cc_raw or '<missing>'}' lacks s-maxage=<N> (N > 0) "
                        "required for CDN/edge caching."
                    ),
                )
            )

        if "stale-while-revalidate" not in directives:
            findings.append(
                Finding(
                    rule="MISSING_SWR",
                    severity=warn_severity,
                    message="Cache-Control omits stale-while-revalidate directive.",
                )
            )

    observed_cdn: dict[str, str] = {}
    has_good_cdn = False
    bad_cdn_layers: list[str] = []

    for hname in CDN_CACHE_HEADERS:
        if hname in headers:
            val = headers[hname]
            observed_cdn[hname] = val
            tokens = {tok for tok in re.split(r"[\s,;]+", val.upper()) if tok}
            if tokens & GOOD_CACHE_STATUSES:
                has_good_cdn = True
            elif tokens & BAD_CACHE_STATUSES:
                bad_cdn_layers.append(f"{hname}={val}")

    if bad_cdn_layers and not has_good_cdn:
        findings.append(
            Finding(
                rule="EDGE_CACHE_MISS",
                severity="ERROR",
                message=(
                    f"Edge cache missed ({', '.join(bad_cdn_layers)}) with no CDN layer "
                    "reporting HIT/STALE/REVALIDATED."
                ),
            )
        )

    meta: dict[str, object] = {
        "status_line": status_line,
        "cache_control": cc_raw,
        "cdn_headers": observed_cdn,
    }
    return findings, meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit robots.txt crawler cost-defense and public SSR edge-cache headers."
    )
    parser.add_argument("path", nargs="?", type=Path, help="Path to robots.txt")
    parser.add_argument("--stdin", action="store_true", help="Read robots.txt from stdin")
    parser.add_argument("--headers", type=Path, help="Path to raw curl -sI HTTP headers")
    parser.add_argument(
        "--headers-stdin", action="store_true", help="Read raw curl -sI HTTP headers from stdin"
    )
    parser.add_argument(
        "--strict", action="store_true", help="Treat WARN findings as blocking ERROR failures"
    )
    parser.add_argument(
        "--allow-group-override",
        action="append",
        default=[],
        help="Named User-agent permitted to omit User-agent: * Disallow rules (repeatable)",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args(argv)

    header_mode = bool(args.headers or args.headers_stdin)
    robots_mode = bool(args.path or args.stdin)
    if header_mode == robots_mode:
        sys.stderr.write(
            "FATAL: Specify exactly one mode: <robots_path> | --stdin OR --headers <path> | --headers-stdin.\n"
        )
        return 2

    try:
        if header_mode:
            if args.headers is not None:
                if not args.headers.is_file():
                    sys.stderr.write(f"FATAL: File not found: {args.headers}\n")
                    return 2
                raw = args.headers.read_text(encoding="utf-8")
                target = str(args.headers)
            else:
                raw = sys.stdin.read()
                target = "<stdin:headers>"
            findings, meta = audit_http_headers(raw, strict=args.strict)
            mode_name = "headers"
        else:
            if args.path is not None:
                if not args.path.is_file():
                    sys.stderr.write(f"FATAL: File not found: {args.path}\n")
                    return 2
                raw = args.path.read_text(encoding="utf-8")
                target = str(args.path)
            else:
                raw = sys.stdin.read()
                target = "<stdin:robots>"
            findings, meta = audit_robots_txt(
                raw,
                strict=args.strict,
                allow_group_override=set(args.allow_group_override),
            )
            mode_name = "robots"
    except ValueError as exc:
        sys.stderr.write(f"FATAL: {exc}\n")
        return 2

    errors = sum(1 for f in findings if f.severity == "ERROR")
    warnings = sum(1 for f in findings if f.severity == "WARN")
    exit_code = 1 if errors > 0 else 0

    if args.as_json:
        print(
            json.dumps(
                {
                    "mode": mode_name,
                    "target": target,
                    "strict": args.strict,
                    "passed": exit_code == 0,
                    "errors": errors,
                    "warnings": warnings,
                    "meta": meta,
                    "findings": [f.to_dict() for f in findings],
                },
                indent=2,
            )
        )
    else:
        status_label = "PASS" if exit_code == 0 else "FAIL"
        print(f"Crawler & Edge-Cache Guard [{mode_name}] {target}: {status_label} ({errors} error, {warnings} warn)")
        for f in findings:
            print(f"  [{f.severity}] {f.rule}: {f.message}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
