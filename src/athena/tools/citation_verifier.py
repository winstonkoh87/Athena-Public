"""
athena.tools.citation_verifier
==============================

Automated Crossref API citation and DOI verification engine.
Enforces the academic verification mandate: never trust AI-generated citations;
verify DOI, container-title (journal), volume, issue, pages, and authors
directly against the authoritative Crossref scholarly registry.

Zero-delimiters: strictly ASCII output.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import requests

logger = logging.getLogger("athena.tools.citation_verifier")

CROSSREF_API_URL, ARXIV_API_URL, _ARXIV_BATCH_SIZE = "https://api.crossref.org/works", "https://export.arxiv.org/api/query", 50
USER_AGENT = "Athena-Academic-Verifier/10.0.6 (https://github.com/winstonkoh87/Athena-Public)"
_ARXIV_CORE = r"(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Za-z]{2})?/\d{7})(?:v\d+)?"
ARXIV_REGEX = re.compile(rf"(?:(?:https?://)?(?:www\.)?arxiv\.org/(?:abs|pdf|html)/|10\.48550/arxiv\.|\barxiv\s*[:/]\s*)({_ARXIV_CORE})(?:\.pdf)?", re.I)
_ARXIV_ID_RE, _ARXIV_DOI_RE = re.compile(rf"^{_ARXIV_CORE}$", re.I), re.compile(r"^10\.48550/arxiv\.(.+)$", re.I)
_ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
_WITHDRAWN_COMMENT_RE = re.compile(r"\bwithdrawn\b", re.I)
_WITHDRAWN_SUMMARY_RE = re.compile(r"\b(?:this\s+(?:paper|article|preprint|submission|manuscript)\s+has\s+been\s+withdrawn|withdrawn\s+by\s+(?:the\s+)?author)\b", re.I)

# Standard DOI pattern matching 10.NNNN/... (including percent-encoded & ANSI SICI <...:...> segments)
DOI_REGEX = re.compile(
    r"(?:10\.\d{4,9}/(?:[-._;()/:A-Za-z0-9]|%[0-9A-Fa-f]{2}|<[A-Za-z0-9._:;()-]+:[A-Za-z0-9._:;()-]+>)+)",
    re.IGNORECASE,
)
_OOXML_TEXT_RE = re.compile(r"^(?:word/(?:document|footnotes|endnotes|header\d*|footer\d*)|ppt/(?:slides/slide|notesSlides/notesSlide)\d+)\.xml$")


@dataclass
class CitationVerificationResult:
    doi: str
    valid: bool
    title: str | None = None
    journal: str | None = None
    volume: str | None = None
    issue: str | None = None
    page: str | None = None
    year: int | str | None = None
    authors: list[str] = field(default_factory=list)
    title_similarity: float | None = None
    title_match: bool | None = None
    error: str | None = None
    retracted: bool = False
    expression_of_concern: bool = False
    retraction_notices: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_ascii_summary(self) -> str:
        status_icon = "[RETRACTED]" if self.retracted else ("[PASS]" if self.valid else "[FAIL]")
        lines = [
            f"{status_icon} {'arXiv' if self.doi.lower().startswith('arxiv:') else 'DOI'}: {self.doi}",
            f"  Title   : {self.title or 'N/A'}",
            f"  Journal : {self.journal or 'N/A'}",
            f"  Citation: Vol {self.volume or '?'}, Issue {self.issue or '?'}, Pages {self.page or '?'}, Year {self.year or '?'}",
            f"  Authors : {', '.join(self.authors[:3]) + ('...' if len(self.authors) > 3 else '') or 'N/A'}",
        ]
        if self.retracted or self.expression_of_concern:
            label = "RETRACTED" if self.retracted else "EXPRESSION OF CONCERN"
            notices = ", ".join(self.retraction_notices) or "notice"
            lines.append(f"  Status  : {label} ({notices})")
        if self.title_match is not None:
            match_str = "MATCH" if self.title_match else "MISMATCH"
            sim_str = f" ({self.title_similarity:.1%})" if self.title_similarity is not None else ""
            lines.append(f"  Title Match: {match_str}{sim_str}")
        if self.error:
            lines.append(f"  Error   : {self.error}")
        return "\n".join(lines)


def normalize_doi(raw_doi: str) -> str:
    """Clean and normalize a DOI string, stripping URLs, prefixes, and trailing punctuation."""
    clean = raw_doi.strip().rstrip(".,;")
    while clean and (
        (clean[0] == "(" and clean[-1] == ")")
        or (clean[0] == "[" and clean[-1] == "]")
        or (clean[0] == "<" and clean[-1] == ">")
    ):
        clean = clean[1:-1].strip().rstrip(".,;")
    clean = re.sub(r"^https?://(dx\.)?doi\.org/", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"^doi:\s*", "", clean, flags=re.IGNORECASE)
    while clean and (
        clean[-1] in ".,;>]" or (clean[-1] == ")" and clean.count(")") > clean.count("("))
    ):
        clean = clean[:-1]
    return clean.strip()


def extract_dois(text: str) -> list[str]:
    """Extract all unique normalized DOIs from an arbitrary text block."""
    matches = DOI_REGEX.findall(text)
    seen = set()
    cleaned = []
    for m in matches:
        norm = normalize_doi(m)
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            cleaned.append(norm)
    return cleaned


def normalize_arxiv_id(raw_id: str) -> str:
    """Normalize an arXiv ID, URL, or 10.48550 DataCite DOI; return '' if invalid."""
    clean = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/)?(?:10\.48550/arxiv\.|https?://(?:www\.)?arxiv\.org/(?:abs|pdf|html)/|arxiv\s*[:/]\s*)?", "", raw_id.strip("()[]<>.,; "), flags=re.I)
    clean = re.sub(r"\.pdf$", "", clean.rstrip(".,;>]"), flags=re.I).strip()
    return clean if _ARXIV_ID_RE.match(clean) else ""


def extract_arxiv_ids(text: str) -> list[str]:
    """Extract unique normalized arXiv IDs from explicit prefixes or URLs."""
    return list({aid.lower(): aid for m in ARXIV_REGEX.finditer(text) if (aid := normalize_arxiv_id(m.group(1)))}.values())


def _parse_arxiv_entry(entry: ET.Element, identifier: str) -> CitationVerificationResult:
    txt = lambda tag: " ".join((entry.findtext(tag, "", _ATOM_NS) or "").split())  # noqa: E731
    pub, comment, summary, jref, pub_doi = txt("atom:published"), txt("arxiv:comment"), txt("atom:summary"), txt("arxiv:journal_ref"), txt("arxiv:doi")
    authors = [n.strip() for a in entry.findall("atom:author", _ATOM_NS) if (n := a.findtext("atom:name", "", _ATOM_NS)) and n.strip()]
    withdrawn = bool(_WITHDRAWN_COMMENT_RE.search(comment) or _WITHDRAWN_SUMMARY_RE.search(summary))
    notice = comment or "withdrawn"
    return CitationVerificationResult(doi=identifier, valid=not withdrawn, title=txt("atom:title") or None, journal=jref or (f"arXiv (DOI: {pub_doi})" if pub_doi else "arXiv"), year=int(pub[:4]) if pub[:4].isdigit() else None, authors=authors, error=f"Withdrawn arXiv preprint ({notice})" if withdrawn else None, retracted=withdrawn, retraction_notices=[notice] if withdrawn else [])


def verify_arxiv_batch(items: list[tuple[str, str]], timeout: float = 8.0, session: requests.Session | None = None) -> list[CitationVerificationResult]:
    """Batch-verify (norm_id, display_id) pairs via the arXiv Atom API."""
    http_client = session or requests
    results: list[CitationVerificationResult] = []
    for idx in range(0, len(items), _ARXIV_BATCH_SIZE):
        if idx > 0:
            time.sleep(3.0)
        chunk = items[idx : idx + _ARXIV_BATCH_SIZE]
        ids = [aid for aid, _ in chunk]
        try:
            resp = http_client.get(ARXIV_API_URL, params={"id_list": ",".join(ids), "max_results": len(ids)}, headers={"User-Agent": USER_AGENT}, timeout=timeout)
            if resp.status_code != 200:
                raise RuntimeError(f"arXiv API returned HTTP {resp.status_code}")
            root = ET.fromstring(resp.text)
        except Exception as exc:
            err = f"arXiv API timed out after {timeout}s" if isinstance(exc, requests.exceptions.Timeout) else f"arXiv request error: {exc}"
            results.extend(CitationVerificationResult(doi=disp, valid=False, error=err) for _, disp in chunk)
            continue
        entries: dict[str, ET.Element] = {}
        for entry in root.findall("atom:entry", _ATOM_NS):
            eid = (entry.findtext("atom:id", "", _ATOM_NS) or "").strip()
            if eid and "/api/errors" not in eid:
                raw_id = eid.split("/abs/", 1)[-1].strip()
                entries[raw_id.lower()] = entries[re.sub(r"v\d+$", "", raw_id, flags=re.I).lower()] = entry
        results.extend(_parse_arxiv_entry(hit, disp) if (hit := entries.get(aid.lower())) is not None else CitationVerificationResult(doi=disp, valid=False, error="arXiv ID not found in arXiv registry") for aid, disp in chunk)
    return results


def verify_arxiv(raw_id: str, expected_title: str | None = None, timeout: float = 8.0, session: requests.Session | None = None, identifier: str | None = None) -> CitationVerificationResult:
    """Verify a single arXiv preprint via the arXiv Atom API."""
    aid = normalize_arxiv_id(raw_id)
    disp = identifier or (f"arXiv:{aid}" if aid else raw_id)
    if not aid:
        return CitationVerificationResult(doi=disp, valid=False, error=f"Invalid arXiv ID syntax: '{raw_id}'")
    res = verify_arxiv_batch([(aid, disp)], timeout=timeout, session=session)[0]
    if expected_title and res.title:
        res.title_similarity = _compute_token_similarity(expected_title, res.title)
        res.title_match = res.title_similarity >= 0.45
    return res


def _extract_retraction_status(message: dict[str, Any]) -> tuple[bool, bool, list[str]]:
    """Inspect Crossref updated-by and relation metadata for retractions or concerns."""
    events = [(u.get("type", ""), u.get("DOI")) for u in (message.get("updated-by") or []) if isinstance(u, dict)]
    events += [("retraction", r.get("id")) for r in ((message.get("relation") or {}).get("is-retracted-by") or []) if isinstance(r, dict)]
    retracted = concern = False
    notices: list[str] = []
    seen: set[str] = set()
    for raw_type, raw_id in events:
        utype = str(raw_type).lower().replace("_", "-").strip()
        if utype in {"retraction", "withdrawal", "removal"}:
            retracted = True
        elif utype == "expression-of-concern":
            concern = True
        else:
            continue
        nid = str(raw_id or "").strip()
        if nid and nid.lower() not in seen:
            seen.add(nid.lower())
            notices.append(nid)
    return retracted, concern, notices


def _read_document_text(filepath: Path) -> str:
    """Read UTF-8 text, or extract paragraphs and hyperlink targets from DOCX/PPTX."""
    if filepath.suffix.lower() not in {".docx", ".pptx"}:
        return filepath.read_text(encoding="utf-8", errors="ignore")
    lines: list[str] = []
    with zipfile.ZipFile(filepath) as zf:
        for name in sorted(zf.namelist()):
            if name.endswith(".rels") and name.startswith(("word/", "ppt/")):
                root = ET.fromstring(zf.read(name))
                lines.extend(t for el in root.iter() if (t := el.attrib.get("Target")))
            elif _OOXML_TEXT_RE.match(name):
                root = ET.fromstring(zf.read(name))
                for para in (el for el in root.iter() if el.tag.endswith("}p")):
                    joined = "".join(t.text for t in para.iter() if t.tag.endswith("}t") and t.text)
                    if joined.strip():
                        lines.append(joined)
    return "\n".join(lines)


def _compute_token_similarity(a: str, b: str) -> float:
    """Compute Jaccard similarity over alphanumeric tokens."""
    tokens_a = set(re.findall(r"\w+", a.lower()))
    tokens_b = set(re.findall(r"\w+", b.lower()))
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a & tokens_b
    union = tokens_a | tokens_b
    return len(intersection) / len(union)


def verify_doi(
    raw_doi: str,
    expected_title: str | None = None,
    timeout: float = 8.0,
    session: requests.Session | None = None,
) -> CitationVerificationResult:
    """
    Query Crossref API to verify a single DOI and extract authoritative publication metadata.
    Optionally compares against an expected title.
    """
    doi = normalize_doi(raw_doi)
    if (arxiv_match := _ARXIV_DOI_RE.match(doi)):
        return verify_arxiv(arxiv_match.group(1), expected_title=expected_title, timeout=timeout, session=session, identifier=doi)
    if not doi or not doi.startswith("10."):
        return CitationVerificationResult(
            doi=doi,
            valid=False,
            error=f"Invalid DOI syntax: '{raw_doi}' does not conform to '10.NNNN/...'",
        )

    encoded_doi = quote(unquote(doi), safe="/:().,;-_~!*'+")
    url = f"{CROSSREF_API_URL}/{encoded_doi}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    http_client = session or requests

    try:
        resp = http_client.get(url, headers=headers, timeout=timeout)
        if resp.status_code == 404:
            return CitationVerificationResult(
                doi=doi,
                valid=False,
                error="DOI not found in Crossref registry (HTTP 404)",
            )
        if resp.status_code != 200:
            return CitationVerificationResult(
                doi=doi,
                valid=False,
                error=f"Crossref API returned HTTP {resp.status_code}",
            )

        data = resp.json()
        message = data.get("message", {})

        titles = message.get("title", [])
        title = titles[0] if titles else None

        containers = message.get("container-title", [])
        journal = containers[0] if containers else None

        volume = message.get("volume")
        issue = message.get("issue")
        page = message.get("page")

        year = None
        published = message.get("published-print") or message.get("published-online") or message.get("created")
        if published and "date-parts" in published and published["date-parts"]:
            parts = published["date-parts"][0]
            if parts and len(parts) > 0:
                year = parts[0]

        authors = []
        for author in message.get("author", []):
            given = author.get("given", "").strip()
            family = author.get("family", "").strip()
            if family:
                name = f"{family}, {given}" if given else family
                authors.append(name)
            elif "name" in author:
                authors.append(author["name"])

        title_similarity = None
        title_match = None
        if expected_title and title:
            sim = _compute_token_similarity(expected_title, title)
            title_similarity = sim
            title_match = sim >= 0.45

        retracted, concern, notices = _extract_retraction_status(message)
        return CitationVerificationResult(
            doi=doi,
            valid=not retracted,
            title=title,
            journal=journal,
            volume=str(volume) if volume is not None else None,
            issue=str(issue) if issue is not None else None,
            page=str(page) if page is not None else None,
            year=year,
            authors=authors,
            title_similarity=title_similarity,
            title_match=title_match,
            error=f"Retracted work (notice: {', '.join(notices) or 'unspecified'})" if retracted else None,
            retracted=retracted,
            expression_of_concern=concern,
            retraction_notices=notices,
        )

    except requests.exceptions.Timeout:
        return CitationVerificationResult(
            doi=doi,
            valid=False,
            error=f"Crossref API timed out after {timeout}s",
        )
    except Exception as exc:
        return CitationVerificationResult(
            doi=doi,
            valid=False,
            error=f"Crossref request error: {exc}",
        )


def search_crossref(
    query: str,
    author: str | None = None,
    limit: int = 3,
    timeout: float = 8.0,
    session: requests.Session | None = None,
) -> list[CitationVerificationResult]:
    """
    Search Crossref for matching works by title/bibliographic keywords.
    """
    params: dict[str, Any] = {
        "query.bibliographic": query,
        "rows": limit,
    }
    if author:
        params["query.author"] = author

    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    http_client = session or requests

    results = []
    try:
        resp = http_client.get(CROSSREF_API_URL, params=params, headers=headers, timeout=timeout)
        if resp.status_code != 200:
            return []
        data = resp.json()
        items = data.get("message", {}).get("items", [])
        for item in items:
            doi = item.get("DOI", "")
            titles = item.get("title", [])
            title = titles[0] if titles else None
            containers = item.get("container-title", [])
            journal = containers[0] if containers else None
            volume = item.get("volume")
            issue = item.get("issue")
            page = item.get("page")

            year = None
            published = item.get("published-print") or item.get("published-online") or item.get("created")
            if published and "date-parts" in published and published["date-parts"]:
                parts = published["date-parts"][0]
                if parts:
                    year = parts[0]

            authors = []
            for a in item.get("author", []):
                family = a.get("family", "").strip()
                given = a.get("given", "").strip()
                if family:
                    authors.append(f"{family}, {given}" if given else family)

            results.append(
                CitationVerificationResult(
                    doi=doi,
                    valid=True,
                    title=title,
                    journal=journal,
                    volume=str(volume) if volume is not None else None,
                    issue=str(issue) if issue is not None else None,
                    page=str(page) if page is not None else None,
                    year=year,
                    authors=authors,
                )
            )
    except Exception as e:
        logger.warning(f"Failed to query Crossref search: {e}")

    return results


def verify_file(filepath: Path, timeout: float = 8.0) -> list[CitationVerificationResult]:
    """Scan a document file for DOIs and verify each one."""
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    text = _read_document_text(filepath)
    crossref_dois: list[str] = []
    arxiv_map: dict[str, tuple[str, str]] = {}
    for doi in extract_dois(text):
        if (m := _ARXIV_DOI_RE.match(doi)) and (aid := normalize_arxiv_id(m.group(1))):
            arxiv_map.setdefault(re.sub(r"v\d+$", "", aid, flags=re.I).lower(), (aid, doi))
        else:
            crossref_dois.append(doi)
    for aid in extract_arxiv_ids(text):
        arxiv_map.setdefault(re.sub(r"v\d+$", "", aid, flags=re.I).lower(), (aid, f"arXiv:{aid}"))
    with requests.Session() as session:
        results = [verify_doi(doi, timeout=timeout, session=session) for doi in crossref_dois]
        results += verify_arxiv_batch(list(arxiv_map.values()), timeout=timeout, session=session) if arxiv_map else []
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify academic citations and DOIs via the authoritative Crossref API."
    )
    parser.add_argument("doi", nargs="?", help="DOI to verify (e.g. 10.1038/s41586-020-2649-2)")
    parser.add_argument("--file", "-f", type=Path, help="Scan a markdown, text, .docx, or .pptx file for DOIs")
    parser.add_argument("--require-dois", action="store_true", help="Exit non-zero if --file contains zero DOIs")
    parser.add_argument("--title", "-t", help="Verify that the paper title matches this expected title")
    parser.add_argument("--search", "-s", help="Search Crossref by title/keywords to locate a DOI")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--timeout", type=float, default=8.0, help="Request timeout in seconds")

    args = parser.parse_args()

    if args.search:
        results = search_crossref(args.search, timeout=args.timeout)
        if args.json:
            print(json.dumps([r.to_dict() for r in results], indent=2))
        else:
            print(f"Found {len(results)} works matching: '{args.search}'\n")
            for r in results:
                print(r.to_ascii_summary())
                print("-" * 50)
        return 0

    if args.file:
        try:
            results = verify_file(args.file, timeout=args.timeout)
        except Exception as e:
            print(f"Error reading file: {e}", file=sys.stderr)
            return 2

        all_valid = all(r.valid and r.title_match is not False for r in results)
        missing_required = args.require_dois and not results
        if args.json:
            print(json.dumps([r.to_dict() for r in results], indent=2))
            return 1 if (not all_valid or missing_required) else 0
        print(f"Scanned: {args.file} (Found {len(results)} DOIs)\n")
        if not results:
            print("[VERDICT] WARNING: No DOIs found in file.")
            return 1 if args.require_dois else 0
        for r in results:
            print(r.to_ascii_summary())
            print("-" * 50)
        if not all_valid:
            print("\n[VERDICT] WARNING: One or more citations failed Crossref verification.")
            return 1
        print("\n[VERDICT] SUCCESS: All citations verified via Crossref.")
        return 0

    if args.doi:
        verifier = verify_arxiv if (not normalize_doi(args.doi).startswith("10.") and normalize_arxiv_id(args.doi)) else verify_doi
        res = verifier(args.doi, expected_title=args.title, timeout=args.timeout)
        if args.json:
            print(json.dumps(res.to_dict(), indent=2))
        else:
            print(res.to_ascii_summary())
        return 0 if (res.valid and res.title_match is not False) else 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
