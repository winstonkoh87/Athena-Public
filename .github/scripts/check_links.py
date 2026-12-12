#!/usr/bin/env python3
"""Internal Markdown link and heading-anchor integrity checker.

Resolves every relative Markdown link and ``#anchor`` reference across the repo.
Fails (exit 1) if any internal link or heading anchor is broken.

Intentionally skips:
  - External links (http/https/mailto/tel/conversation/data)
  - Fenced code blocks and inline backtick spans
  - ``file://`` links (covered by the private-path-leak step)
  - Wiki-style links inside ``docs/wiki/`` (no extension, no slash)
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent.parent
LINK_RE = re.compile(r'!?\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "conversation://", "data:", "file://")

_HEADING_CACHE: dict[Path, set[str]] = {}


def is_wiki_style(src: Path, target: str) -> bool:
    """Return True for extensionless GitHub Wiki page links inside docs/wiki/."""
    if "wiki" not in src.parts:
        return False
    base = target.split("#", 1)[0]
    return "." not in base and "/" not in base


def github_slug(heading: str) -> str:
    """Compute GitHub-compatible heading anchor slug."""
    h = heading.strip()
    h = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = re.sub(r"[`*_~]", "", h)
    h = h.lower()
    out = [ch for ch in h if ch.isalnum() or ch in (" ", "-", "_")]
    return "".join(out).replace(" ", "-")


def get_anchors(path: Path) -> set[str]:
    """Return all heading anchor slugs defined in a Markdown file."""
    resolved = path.resolve()
    if resolved in _HEADING_CACHE:
        return _HEADING_CACHE[resolved]
    anchors: set[str] = set()
    try:
        text = resolved.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        _HEADING_CACHE[resolved] = anchors
        return anchors

    in_fence_len = 0
    fence_char = ""
    counts: dict[str, int] = {}
    for line in text.splitlines():
        fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", line.lstrip())
        if fence_match:
            marker = fence_match.group(1)
            rest = fence_match.group(2).strip()
            if in_fence_len == 0:
                in_fence_len = len(marker)
                fence_char = marker[0]
                continue
            if marker[0] == fence_char and len(marker) >= in_fence_len and not rest:
                in_fence_len = 0
                fence_char = ""
                continue
        if in_fence_len:
            continue
        m = re.match(r"^#{1,6}\s+(.*)$", line)
        if not m:
            continue
        slug = github_slug(m.group(1))
        if slug in counts:
            counts[slug] += 1
            anchors.add(f"{slug}-{counts[slug]}")
        else:
            counts[slug] = 0
            anchors.add(slug)

    _HEADING_CACHE[resolved] = anchors
    return anchors


def main() -> int:
    broken: list[tuple[str, int, str, str]] = []
    checked = 0

    for dp, dn, fn in os.walk(ROOT):
        if os.sep + ".git" in dp or dp.endswith(os.sep + ".git"):
            continue
        dn[:] = [d for d in dn if d != ".git"]
        for fname in sorted(fn):
            if not fname.endswith(".md"):
                continue
            src = Path(dp) / fname
            try:
                lines = src.read_text(encoding="utf-8", errors="ignore").splitlines()
            except (OSError, UnicodeDecodeError):
                continue

            in_fence_len = 0
            fence_char = ""
            for lineno, line in enumerate(lines, 1):
                fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", line.lstrip())
                if fence_match:
                    marker = fence_match.group(1)
                    rest = fence_match.group(2).strip()
                    if in_fence_len == 0:
                        in_fence_len = len(marker)
                        fence_char = marker[0]
                        continue
                    if marker[0] == fence_char and len(marker) >= in_fence_len and not rest:
                        in_fence_len = 0
                        fence_char = ""
                        continue
                if in_fence_len:
                    continue

                clean = re.sub(r"`[^`]+`", "", line)
                for match in LINK_RE.finditer(clean):
                    target = match.group(2).strip()
                    if not target or target.lower().startswith(SKIP_PREFIXES):
                        continue
                    if is_wiki_style(src, target):
                        continue

                    checked += 1
                    rel_src = src.relative_to(ROOT).as_posix()

                    if target.startswith("#"):
                        anchor = unquote(target[1:])
                        if anchor and anchor not in get_anchors(src):
                            broken.append((rel_src, lineno, target, "missing self-anchor"))
                        continue

                    path_part, _, anchor_part = target.partition("#")
                    path_dec = unquote(path_part.split("?", 1)[0])
                    anchor_dec = unquote(anchor_part)
                    if not path_dec:
                        continue

                    cand = (
                        (ROOT / path_dec.lstrip("/")).resolve()
                        if path_dec.startswith("/")
                        else (src.parent / path_dec).resolve()
                    )
                    if not cand.exists():
                        broken.append((rel_src, lineno, target, "missing target"))
                    elif anchor_dec and cand.is_file() and cand.suffix.lower() == ".md":
                        if anchor_dec not in get_anchors(cand):
                            broken.append((rel_src, lineno, target, "missing target anchor"))

    print(f"Checked {checked} internal Markdown links.")
    if broken:
        print(f"\nFound {len(broken)} dead internal link(s) / anchor(s):\n")
        for src_rel, lineno, tgt, reason in sorted(broken):
            print(f"  {src_rel}:{lineno}  ->  {tgt}  ({reason})")
        print("\nFix: update the path/anchor to the renamed/moved target, or remove the link.")
        return 1
    print("No dead internal links or broken anchors found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
