"""
athena.tools.mcp_budget
=======================

Wire-exact MCP response budgeting (adapted from RAGFlow v1.1.0
``internal/handler/mcp_retrieval_budget.go``).

Measures the actual compact JSON serialization length (including escaped
quotes, newlines, multi-byte Unicode, hoisted shared metadata, and the
``budget`` summary itself) so responses never silently overflow caller
context budgets.
"""

from __future__ import annotations

import json
from typing import Any


def _wire_chars(obj: Any) -> int:
    return len(
        json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)
    )


def _truncate_chars(text: str, cap: int) -> tuple[str, bool]:
    if cap <= 0:
        return "", bool(text)
    if len(text) <= cap:
        return text, False
    if cap == 1:
        return "…", True
    return text[: cap - 1] + "…", True


def hoist_shared_source(
    results: list[dict[str, Any]],
    keys: tuple[str, ...] = ("source", "path"),
) -> tuple[list[dict[str, Any]], dict[str, str] | None]:
    """Hoist identical non-empty string keys shared across all items.

    Returns shallow-copied item dicts so callers' original objects are never
    mutated. Only hoists when ``len(results) >= 2``.
    """
    copied = [dict(item) for item in results]
    if len(copied) < 2:
        return copied, None

    shared: dict[str, str] = {}
    for key in keys:
        first = copied[0].get(key)
        if not isinstance(first, str) or not first:
            continue
        if all(item.get(key) == first for item in copied[1:]):
            shared[key] = first

    if not shared:
        return copied, None

    for item in copied:
        for key in shared:
            item.pop(key, None)
    return copied, shared


def _clone_path(
    payload: dict[str, Any],
    results_path: tuple[str, ...],
) -> tuple[dict[str, Any], dict[str, Any], str, list[dict[str, Any]]] | None:
    if not results_path:
        return None
    root = dict(payload)
    curr = root
    for segment in results_path[:-1]:
        child = curr.get(segment)
        if not isinstance(child, dict):
            return None
        cloned_child = dict(child)
        curr[segment] = cloned_child
        curr = cloned_child

    list_key = results_path[-1]
    target = curr.get(list_key)
    if not isinstance(target, list) or not all(isinstance(x, dict) for x in target):
        return None
    return root, curr, list_key, target


def apply_mcp_budget(
    payload: dict[str, Any],
    *,
    results_path: tuple[str, ...] = ("results",),
    max_chars: int = 0,
    compact: bool = False,
    compact_preview_chars: int = 500,
    leading_preview_chars: int = 80,
    leading_preview_count: int = 3,
) -> dict[str, Any]:
    """Enforce wire-exact character budgeting on an MCP response payload.

    When ``max_chars <= 0`` and ``not compact``, returns ``payload`` unchanged.
    """
    if not compact and max_chars <= 0:
        return payload

    resolved = _clone_path(payload, results_path)
    if resolved is None:
        return payload
    out, container, list_key, orig_items = resolved

    items, shared_source = hoist_shared_source(orig_items)
    if shared_source:
        container["shared_source"] = shared_source

    orig_texts = [
        item["content"] if isinstance(item.get("content"), str) else ""
        for item in items
    ]
    total = len(items)
    # Reserve worst-case digit width for wire_chars during fits() checks so
    # writing the final exact integer never pushes serialized length over cap.
    wire_placeholder = max_chars if max_chars > 0 else 0

    def apply_slice(
        used: int,
        prev_shortened: bool,
        end: int,
        cap: int,
        *,
        wire_chars_value: int | None = None,
    ) -> bool:
        cut = prev_shortened
        for i in range(used, end):
            if orig_texts[i]:
                truncated_text, was_cut = _truncate_chars(orig_texts[i], cap)
                items[i]["content"] = truncated_text
                cut = cut or was_cut
        container[list_key] = items[:end]
        out["budget"] = {
            "returned_count": end,
            "omitted_chunks": total - end,
            "truncated": bool(cut or end < total),
            "max_chars": max_chars,
            "compact": compact,
            "wire_chars": wire_placeholder if wire_chars_value is None else wire_chars_value,
        }
        return cut

    def fits() -> bool:
        return _wire_chars(out) <= max_chars

    if max_chars <= 0:
        apply_slice(0, False, total, compact_preview_chars, wire_chars_value=0)
        out["budget"]["wire_chars"] = _wire_chars(out)
        # Re-evaluate once if digit width changed length (rare: e.g. 999 -> 1000).
        out["budget"]["wire_chars"] = _wire_chars(out)
        return out

    if total == 0:
        apply_slice(0, False, 0, 0)
        if not fits():
            out["budget"]["envelope_exceeds_max_chars"] = True
        out["budget"]["wire_chars"] = _wire_chars(out)
        return out

    cap_ceiling = compact_preview_chars if compact else max_chars
    used = 0
    shortened = False
    start_end = 1

    if compact and total > 1:
        # Keep the largest leading set of up to 3 compact ~80-char previews.
        for candidate_end in range(min(leading_preview_count, total), 1, -1):
            apply_slice(0, False, candidate_end, leading_preview_chars)
            if fits():
                start_end = candidate_end
                break

    for end in range(start_end, total + 1):
        # Fast path: try full ceiling before binary searching.
        apply_slice(used, shortened, end, cap_ceiling)
        if fits():
            best = cap_ceiling
        else:
            apply_slice(used, shortened, end, 0)
            if not fits():
                if used == 0:
                    container[list_key] = []
                    out["budget"] = {
                        "returned_count": 0,
                        "omitted_chunks": total,
                        "truncated": True,
                        "max_chars": max_chars,
                        "compact": compact,
                        "wire_chars": wire_placeholder,
                    }
                    if not fits():
                        out["budget"]["envelope_exceeds_max_chars"] = True
                    break
                container[list_key] = items[:used]
                out["budget"] = {
                    "returned_count": used,
                    "omitted_chunks": total - used,
                    "truncated": bool(shortened or used < total),
                    "max_chars": max_chars,
                    "compact": compact,
                    "wire_chars": wire_placeholder,
                }
                break

            low, high = 0, cap_ceiling - 1
            while low < high:
                mid = (low + high + 1) // 2
                apply_slice(used, shortened, end, mid)
                if fits():
                    low = mid
                else:
                    high = mid - 1
            best = low

        shortened = apply_slice(used, shortened, end, best)
        used = end
        if best < cap_ceiling:
            break

    final_wire = _wire_chars(out)
    out["budget"]["wire_chars"] = final_wire
    recalc = _wire_chars(out)
    if recalc != final_wire:
        out["budget"]["wire_chars"] = recalc
    return out
