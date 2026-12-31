"""
athena.tools.latent_diversity
=============================

Zero-API-cost Maximal Marginal Relevance (MMR) and Orthogonal Anti-Overton
Anchor selection for Athena's retrieval pipeline.

Why this exists (CRE-242 v2.0):
- ``weighted_rrf`` caps chunks per document prefix (``MAX_PER_DOC_PREFIX = 3``),
  which stops one file from dominating, but cannot stop 5 *different* files
  repeating the same semantic centroid from crowding out cross-domain evidence.
- Cross-encoder reranking scores candidates independently by query relevance,
  so greedy ``reranked[:top_k]`` amplifies echo chambers.
- ``select_mmr_diverse`` preserves Precision@1 unconditionally, removes
  cross-file near-duplicates via MMR, and optionally reserves the final slot
  for the highest-utility orthogonal contrarian candidate above a strict
  relevance floor (never injecting irrelevant noise).

Geometry operates natively on dense embedding vectors when attached to
``doc.metadata["embedding"]``, and falls back seamlessly to fast L2-normalized
TF-IDF (unigram + bigram) cosine similarity (<2ms on 50 docs, stdlib-only).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from typing import Any

from athena.core.models import SearchResult

__all__ = [
    "cosine_similarity",
    "compute_centroid",
    "select_mmr_diverse",
]

_TOKEN_RE = re.compile(r"[a-z0-9_]{2,}")
_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "are", "was",
        "were", "not", "but", "have", "has", "had", "into", "onto", "your",
        "our", "its", "can", "will", "about", "when", "what", "which", "how",
        "all", "any", "been", "being", "than", "then", "they", "them", "their",
        "there", "these", "those", "also", "just", "only", "very", "more",
    }
)
_LOGIT_TEMPERATURE = 3.0


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two dense float vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for a, b in zip(vec_a, vec_b, strict=False):
        fa = float(a)
        fb = float(b)
        dot += fa * fb
        norm_a += fa * fa
        norm_b += fb * fb
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / math.sqrt(norm_a * norm_b)


def compute_centroid(vectors: Sequence[Sequence[float]]) -> list[float]:
    """Compute the L2-normalized arithmetic centroid of dense vectors."""
    valid = [v for v in vectors if v]
    if not valid:
        return []
    dim = len(valid[0])
    if dim == 0 or any(len(v) != dim for v in valid):
        return []
    acc = [0.0] * dim
    for v in valid:
        for idx, val in enumerate(v):
            acc[idx] += float(val)
    norm = math.sqrt(sum(x * x for x in acc))
    if norm <= 0.0:
        return []
    return [x / norm for x in acc]


def _extract_dense_embeddings(results: list[SearchResult]) -> list[list[float]] | None:
    """Return dense vectors if every candidate carries a valid matching-dim embedding."""
    vectors: list[list[float]] = []
    expected_dim: int | None = None
    for doc in results:
        meta = getattr(doc, "metadata", None)
        emb = meta.get("embedding") if isinstance(meta, dict) else None
        if not isinstance(emb, (list, tuple)) or not emb:
            return None
        if expected_dim is None:
            expected_dim = len(emb)
        elif len(emb) != expected_dim:
            return None
        vectors.append([float(x) for x in emb])
    return vectors


def _tokenize_terms(text: str) -> list[str]:
    words = [w for w in _TOKEN_RE.findall(text.lower()) if w not in _STOPWORDS]
    if not words:
        return []
    terms = list(words)
    for i in range(len(words) - 1):
        terms.append(f"{words[i]} {words[i + 1]}")
    return terms


def _build_sparse_tfidf_vectors(results: list[SearchResult]) -> list[dict[str, float]]:
    """Build L2-normalized TF-IDF (unigram + bigram) vectors across the candidate pool."""
    n = len(results)
    term_counts: list[Counter[str]] = []
    df: Counter[str] = Counter()

    for doc in results:
        raw_text = (doc.content or "").strip() or (doc.id or "")
        counts = Counter(_tokenize_terms(raw_text))
        term_counts.append(counts)
        for term in counts:
            df[term] += 1

    vectors: list[dict[str, float]] = []
    for counts in term_counts:
        if not counts:
            vectors.append({})
            continue
        vec: dict[str, float] = {}
        sq_sum = 0.0
        for term, cnt in counts.items():
            tf = 1.0 + math.log(cnt)
            idf = math.log((n + 1.0) / (df[term] + 1.0)) + 1.0
            weight = tf * idf
            vec[term] = weight
            sq_sum += weight * weight
        norm = math.sqrt(sq_sum)
        if norm > 0.0:
            inv = 1.0 / norm
            vectors.append({k: v * inv for k, v in vec.items()})
        else:
            vectors.append({})
    return vectors


def _sparse_cosine(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    return sum(val * vec_b[k] for k, val in vec_a.items() if k in vec_b)


def _sparse_centroid(vectors: Sequence[dict[str, float]]) -> dict[str, float]:
    acc: dict[str, float] = {}
    for vec in vectors:
        for k, v in vec.items():
            acc[k] = acc.get(k, 0.0) + v
    sq_sum = sum(v * v for v in acc.values())
    if sq_sum <= 0.0:
        return {}
    inv = 1.0 / math.sqrt(sq_sum)
    return {k: v * inv for k, v in acc.items()}


def _extract_relevance(results: list[SearchResult]) -> tuple[list[float], list[float], bool]:
    """Extract raw relevance scores and normalized [0, 1] scores.

    Returns ``(raw_scores, norm_scores, has_reranker_logits)``.
    """
    rerank_scores: list[float | None] = []
    for doc in results:
        sig = getattr(doc, "signals", None) or {}
        rr = sig.get("reranker") if isinstance(sig, dict) else None
        if isinstance(rr, dict) and isinstance(rr.get("score"), (int, float)):
            rerank_scores.append(float(rr["score"]))
        else:
            rerank_scores.append(None)

    has_logits = all(s is not None for s in rerank_scores)
    if has_logits:
        raw = [float(s) for s in rerank_scores]  # type: ignore[arg-type]
        # Temperature-scaled sigmoid keeps absolute relevance semantics intact
        norm = [1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, s / _LOGIT_TEMPERATURE)))) for s in raw]
        return raw, norm, True

    raw = []
    for doc in results:
        val = float(getattr(doc, "rrf_score", 0.0) or 0.0)
        if val <= 0.0:
            val = float(getattr(doc, "score", 0.0) or 0.0)
        raw.append(val)

    s_max = max(raw) if raw else 0.0
    if s_max > 0.0:
        norm = [max(0.0, min(1.0, s / s_max)) for s in raw]
    else:
        # Equal fallback scores preserve input rank cleanly
        n = max(1, len(raw))
        norm = [1.0 - (idx / (n + 1.0)) for idx in range(len(raw))]
    return raw, norm, False


def _annotate(doc: SearchResult, payload: dict[str, Any]) -> None:
    if not isinstance(getattr(doc, "signals", None), dict):
        doc.signals = {}
    doc.signals["latent_diversity"] = payload


def select_mmr_diverse(
    results: list[SearchResult],
    top_k: int,
    *,
    lambda_rel: float = 0.72,
    reserve_orthogonal: int = 1,
    min_relevance_ratio: float = 0.35,
    min_orthogonal_logit: float = -2.0,
) -> list[SearchResult]:
    """Select ``top_k`` results via MMR + optional Orthogonal Anti-Overton anchor.

    Args:
        results: Candidate SearchResult pool (typically top 25-50 from RRF/reranker).
        top_k: Number of results to return.
        lambda_rel: MMR trade-off in [0, 1] (higher favors relevance, lower favors novelty).
        reserve_orthogonal: When >= 1 and ``top_k >= 4``, reserve the final slot for the
            highest-utility orthogonal contrarian candidate passing the relevance floor.
        min_relevance_ratio: Minimum normalized relevance relative to top-1 required to
            qualify for the orthogonal anchor slot.
        min_orthogonal_logit: Absolute cross-encoder logit floor for orthogonal anchor
            eligibility when reranker logits are present.

    Returns:
        List of up to ``top_k`` SearchResult objects with ``signals["latent_diversity"]``
        metadata attached when selection ran.
    """
    if top_k <= 0 or not results:
        return []
    if len(results) <= top_k:
        return list(results)

    lam = max(0.0, min(1.0, float(lambda_rel)))
    raw_scores, norm_scores, has_logits = _extract_relevance(results)

    dense_vecs = _extract_dense_embeddings(results)
    sparse_vecs = None if dense_vecs is not None else _build_sparse_tfidf_vectors(results)
    sim_cache: dict[tuple[int, int], float] = {}

    def pair_sim(i: int, j: int) -> float:
        if i == j:
            return 1.0
        key = (i, j) if i < j else (j, i)
        cached = sim_cache.get(key)
        if cached is not None:
            return cached
        if dense_vecs is not None:
            val = cosine_similarity(dense_vecs[i], dense_vecs[j])
        else:
            assert sparse_vecs is not None
            val = _sparse_cosine(sparse_vecs[i], sparse_vecs[j])
        sim_cache[key] = val
        return val

    # 1. Precision@1 Anchor: unconditionally lock highest-relevance result at rank 0
    first_idx = max(range(len(results)), key=lambda i: (raw_scores[i], -i))
    selected_indices: list[int] = [first_idx]
    remaining: list[int] = [i for i in range(len(results)) if i != first_idx]
    top_norm = max(norm_scores[first_idx], 1e-6)

    _annotate(
        results[first_idx],
        {
            "role": "primary_anchor",
            "rel_norm": round(norm_scores[first_idx], 4),
            "space": "dense" if dense_vecs is not None else "tfidf_sparse",
        },
    )

    use_orthogonal = reserve_orthogonal >= 1 and top_k >= 4
    mmr_target = (top_k - 1) if use_orthogonal else top_k

    # 2. Greedy MMR Selection
    while len(selected_indices) < mmr_target and remaining:
        best_idx = remaining[0]
        best_mmr = -1e9
        best_max_sim = 0.0
        for idx in remaining:
            max_sim = max(pair_sim(idx, s) for s in selected_indices)
            mmr_score = lam * norm_scores[idx] - (1.0 - lam) * max(0.0, max_sim)
            if (mmr_score > best_mmr + 1e-12) or (
                abs(mmr_score - best_mmr) <= 1e-12 and norm_scores[idx] > norm_scores[best_idx]
            ):
                best_mmr = mmr_score
                best_idx = idx
                best_max_sim = max_sim

        selected_indices.append(best_idx)
        remaining.remove(best_idx)
        _annotate(
            results[best_idx],
            {
                "role": "mmr",
                "mmr_score": round(best_mmr, 4),
                "max_sim": round(best_max_sim, 4),
                "rel_norm": round(norm_scores[best_idx], 4),
            },
        )

    # 3. Orthogonal Anti-Overton Anchor (final slot, strictly relevance-gated)
    if len(selected_indices) < top_k and remaining:
        if dense_vecs is not None:
            centroid_dense = compute_centroid([dense_vecs[i] for i in selected_indices])
            centroid_sparse = None
        else:
            assert sparse_vecs is not None
            centroid_dense = None
            centroid_sparse = _sparse_centroid([sparse_vecs[i] for i in selected_indices])

        min_norm_floor = min_relevance_ratio * top_norm
        eligible: list[tuple[int, float, float]] = []
        for idx in remaining:
            if norm_scores[idx] < min_norm_floor:
                continue
            if has_logits and raw_scores[idx] < min_orthogonal_logit:
                continue
            if centroid_dense is not None and dense_vecs is not None:
                c_sim = cosine_similarity(dense_vecs[idx], centroid_dense)
            elif centroid_sparse is not None and sparse_vecs is not None:
                c_sim = _sparse_cosine(sparse_vecs[idx], centroid_sparse)
            else:
                c_sim = 0.0
            orth_utility = norm_scores[idx] * (1.0 - max(0.0, c_sim))
            eligible.append((idx, orth_utility, c_sim))

        if eligible:
            best_idx, best_util, best_csim = max(
                eligible, key=lambda item: (item[1], norm_scores[item[0]], -item[0])
            )
            selected_indices.append(best_idx)
            remaining.remove(best_idx)
            _annotate(
                results[best_idx],
                {
                    "role": "orthogonal_anchor",
                    "centroid_sim": round(best_csim, 4),
                    "orth_utility": round(best_util, 4),
                    "rel_norm": round(norm_scores[best_idx], 4),
                },
            )
        else:
            # No candidate cleared the orthogonal relevance floor -> safe MMR fallback
            best_idx = max(
                remaining,
                key=lambda idx: (
                    lam * norm_scores[idx]
                    - (1.0 - lam) * max(0.0, max(pair_sim(idx, s) for s in selected_indices)),
                    norm_scores[idx],
                    -idx,
                ),
            )
            max_sim = max(pair_sim(best_idx, s) for s in selected_indices)
            selected_indices.append(best_idx)
            _annotate(
                results[best_idx],
                {
                    "role": "mmr_fallback",
                    "max_sim": round(max_sim, 4),
                    "rel_norm": round(norm_scores[best_idx], 4),
                },
            )

    return [results[i] for i in selected_indices]
