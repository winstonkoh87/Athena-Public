#!/usr/bin/env python3
"""
check_html_contrast.py — Executable WCAG 2.2 AA Contrast Gate for HTML/CSS Dashboards.

Adapted from roycehoe/hansard (app/scripts/contrast.ts). Extracts CSS custom properties
(--token) from <style> blocks (or raw CSS), resolves var(--alias) chains, and verifies
WCAG 2.2 contrast ratios (>= 4.5:1 normal text, >= 3.0:1 UI/borders). Fails closed
(exit 2) when no checkable color token pairs are found.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TEXT_MINIMUM = 4.5
UI_MINIMUM = 3.0

_HEX3_RE = re.compile(r"^#([0-9a-fA-F]{3})$")
_HEX6_RE = re.compile(r"^#([0-9a-fA-F]{6})$")
_RGB_RE = re.compile(r"^rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)$", re.IGNORECASE)
_STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.IGNORECASE | re.DOTALL)
_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_TOKEN_RE = re.compile(r"--([a-zA-Z0-9_-]+)\s*:\s*([^;{}]+)")
_VAR_RE = re.compile(r"^var\(\s*--([a-zA-Z0-9_-]+)\s*\)$")

SURFACES = ["bg", "background", "surface", "card", "popover"]
TEXT_SURFACES = ["bg", "background", "surface", "card"]
SEMANTIC_TOKENS = ["primary", "secondary", "accent", "success", "warning", "danger", "destructive", "info"]
SEMANTIC_TEXT_FALLBACKS = {"success", "warning", "danger", "destructive"}


def parse_color(raw: str) -> tuple[int, int, int] | None:
    """Parse #RGB, #RRGGBB, or rgb(r, g, b) into an (r, g, b) 0-255 tuple."""
    val = raw.strip()
    if m := _HEX6_RE.match(val):
        h = m.group(1)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    if m := _HEX3_RE.match(val):
        h = m.group(1)
        return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
    if m := _RGB_RE.match(val):
        rgb = tuple(int(g) for g in m.groups())
        if all(0 <= c <= 255 for c in rgb):
            return rgb  # type: ignore[return-value]
    return None


def _linearize(channel: int) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    """Compute WCAG 2.2 relative luminance for an sRGB 0-255 tuple."""
    r, g, b = (_linearize(ch) for ch in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    """Compute WCAG 2.2 contrast ratio between two sRGB tuples (1.0 to 21.0)."""
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def extract_css_tokens(text: str) -> dict[str, tuple[int, int, int]]:
    """Extract CSS custom properties from <style> blocks (or raw CSS) and resolve var()."""
    if "<style" in text.lower():
        css = "\n".join(_STYLE_RE.findall(text))
    else:
        css = text
    css = _COMMENT_RE.sub("", css)

    raw_tokens: dict[str, str] = {}
    for name, value in _TOKEN_RE.findall(css):
        raw_tokens[name] = value.strip()

    resolved: dict[str, tuple[int, int, int]] = {}
    for name, raw_val in raw_tokens.items():
        cur = raw_val
        for _ in range(5):
            m = _VAR_RE.match(cur)
            if not m:
                break
            ref = m.group(1)
            if ref not in raw_tokens:
                cur = ""
                break
            cur = raw_tokens[ref]
        if cur:
            parsed = parse_color(cur)
            if parsed is not None:
                resolved[name] = parsed
    return resolved


def build_default_pairs(
    tokens: dict[str, tuple[int, int, int]],
    include_borders: bool = False,
) -> list[tuple[str, str, float]]:
    """Build standard foreground/background pairs to audit from extracted tokens."""
    present_surfaces = [s for s in SURFACES if s in tokens]
    present_text_surfaces = [s for s in TEXT_SURFACES if s in tokens]
    candidates: list[tuple[str, str, float]] = []

    for fg in ("text", "foreground", "text-muted", "muted-foreground", "link"):
        if fg in tokens:
            for bg in present_surfaces:
                if fg != bg:
                    candidates.append((fg, bg, TEXT_MINIMUM))

    if "card-foreground" in tokens:
        for bg in ("card", "surface"):
            if bg in tokens:
                candidates.append(("card-foreground", bg, TEXT_MINIMUM))

    if "popover-foreground" in tokens and "popover" in tokens:
        candidates.append(("popover-foreground", "popover", TEXT_MINIMUM))

    for tok in SEMANTIC_TOKENS:
        if tok not in tokens:
            continue
        fg_tok = f"{tok}-foreground"
        if fg_tok in tokens:
            candidates.append((fg_tok, tok, TEXT_MINIMUM))
        elif tok in SEMANTIC_TEXT_FALLBACKS:
            for bg in present_text_surfaces:
                if tok != bg:
                    candidates.append((tok, bg, TEXT_MINIMUM))

    if include_borders and "border" in tokens:
        for bg in present_surfaces:
            if bg != "border":
                candidates.append(("border", bg, UI_MINIMUM))

    seen: set[tuple[str, str, float]] = set()
    deduped: list[tuple[str, str, float]] = []
    for pair in candidates:
        if pair not in seen:
            seen.add(pair)
            deduped.append(pair)
    return deduped


def _parse_explicit_pair(spec: str) -> tuple[str, str, float]:
    parts = spec.split(":")
    if len(parts) not in (2, 3) or not parts[0] or not parts[1]:
        raise ValueError(f"Invalid --pair specification '{spec}'; expected FG:BG[:MIN]")
    fg, bg = parts[0].lstrip("-"), parts[1].lstrip("-")
    minimum = float(parts[2]) if len(parts) == 3 else TEXT_MINIMUM
    return (fg, bg, minimum)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check WCAG 2.2 AA contrast of CSS color tokens.")
    parser.add_argument("path", type=Path, help="Path to HTML or CSS file")
    parser.add_argument(
        "--pair",
        action="append",
        default=[],
        help="Explicit token pair FG:BG[:MIN] (repeatable; overrides auto-discovery)",
    )
    parser.add_argument("--include-borders", action="store_true", help="Also check --border at >= 3.0:1")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args(argv)

    if not args.path.is_file():
        sys.stderr.write(f"FATAL: File not found: {args.path}\n")
        return 2

    content = args.path.read_text(encoding="utf-8")
    tokens = extract_css_tokens(content)

    if args.pair:
        pairs: list[tuple[str, str, float]] = []
        for spec in args.pair:
            try:
                fg, bg, minimum = _parse_explicit_pair(spec)
            except ValueError as exc:
                sys.stderr.write(f"FATAL: {exc}\n")
                return 2
            missing = [t for t in (fg, bg) if t not in tokens]
            if missing:
                sys.stderr.write(f"FATAL: Referenced token(s) not found in {args.path}: {', '.join(missing)}\n")
                return 2
            pairs.append((fg, bg, minimum))
    else:
        pairs = build_default_pairs(tokens, include_borders=args.include_borders)

    if not pairs:
        sys.stderr.write("FATAL: No checkable CSS color token pairs found.\n")
        return 2

    results: list[dict[str, object]] = []
    passed = 0
    failed = 0
    for fg, bg, minimum in pairs:
        ratio = contrast_ratio(tokens[fg], tokens[bg])
        ok = ratio >= minimum
        if ok:
            passed += 1
        else:
            failed += 1
        results.append(
            {
                "fg": fg,
                "bg": bg,
                "ratio": round(ratio, 2),
                "minimum": minimum,
                "status": "PASS" if ok else "FAIL",
            }
        )

    if args.as_json:
        print(
            json.dumps(
                {
                    "file": str(args.path),
                    "checked": len(results),
                    "passed": passed,
                    "failed": failed,
                    "results": results,
                },
                indent=2,
            )
        )
    else:
        print(f"WCAG Contrast Gate: {args.path} ({passed}/{len(results)} passed, {failed} failed)")
        print(f"{'PAIR':<34} {'RATIO':>7} {'MIN':>6}  STATUS")
        print("-" * 58)
        for row in results:
            pair_name = f"--{row['fg']} on --{row['bg']}"
            print(f"{pair_name:<34} {row['ratio']:>6.2f}:1 {row['minimum']:>5.1f}  {row['status']}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
