"""Best-effort JSON object extraction from local-model text (the result is still untrusted).

Lives in ``core`` so the CV import can use it without importing ``guenther``.
``guenther.validation`` re-exports ``extract_json_object`` (old import path stays valid).
"""

from __future__ import annotations

import json
import re
from typing import Any

_JSON_FENCE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)
_THINK_BLOCK = re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE)


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Best-effort JSON object extraction from model text (still untrusted)."""
    raw = (text or "").strip()
    if not raw:
        return None
    # Qwen3 and similar models may emit chain-of-thought before JSON.
    raw = _THINK_BLOCK.sub("", raw).strip()
    m = _JSON_FENCE.search(raw)
    if m:
        raw = m.group(1).strip()
    # Find outermost object
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        return None
    chunk = raw[start : end + 1]
    try:
        data = json.loads(chunk)
    except json.JSONDecodeError:
        # Trailing commas / minor repair for live small models
        repaired = re.sub(r",\s*}", "}", chunk)
        repaired = re.sub(r",\s*]", "]", repaired)
        try:
            data = json.loads(repaired)
        except json.JSONDecodeError:
            return None
    return data if isinstance(data, dict) else None
