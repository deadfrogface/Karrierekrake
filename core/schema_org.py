"""Find schema.org ``JobPosting`` nodes in a parsed JSON-LD document (no I/O, no parsing of HTML).

Lives in ``core`` so contact extraction can use it without importing ``search``.
``search.jsonld`` re-exports ``iter_job_postings`` (old import path stays valid).
"""

from __future__ import annotations

from typing import Any


def schema_types(node: Any) -> set[str]:
    """The ``@type`` names of a JSON-LD node, without a vocabulary prefix."""
    value = node.get("@type") if isinstance(node, dict) else None
    values = value if isinstance(value, list) else [value]
    return {str(v).rsplit("/", 1)[-1] for v in values if v}


def iter_job_postings(payload: Any) -> list[dict]:
    """Every JobPosting inside a JSON-LD document: top level, ``@graph``, ``ItemList`` entries, nested lists."""
    found: list[dict] = []

    def walk(node: Any) -> None:
        if isinstance(node, list):
            for child in node:
                walk(child)
        elif isinstance(node, dict):
            if "JobPosting" in schema_types(node):
                found.append(node)
                return
            for key in ("@graph", "itemListElement", "item", "mainEntity", "mainEntityOfPage"):
                if key in node:
                    walk(node[key])

    walk(payload)
    return found
