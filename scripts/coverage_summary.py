"""Turn coverage.json into a short Markdown summary: total and one line per area (top two path parts)."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path


def summarize(json_path: Path) -> str:
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    areas: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for name, info in data.get("files", {}).items():
        parts = name.replace("\\", "/").split("/")
        area = "/".join(parts[:2]) if len(parts) > 2 else parts[0]
        areas[area][0] += int(info["summary"]["num_statements"])
        areas[area][1] += int(info["summary"]["covered_lines"])
    totals = data.get("totals", {})
    total = [int(totals.get("num_statements", 0)), int(totals.get("covered_lines", 0))]

    def pct(pair):
        return f"{100 * pair[1] / pair[0]:.1f} %" if pair[0] else "–"

    rows = [f"| `{name}` | {pair[0]} | {pair[1]} | {pct(pair)} |" for name, pair in sorted(areas.items())]
    return "\n".join(["## 🧪 Testabdeckung", "", f"**Gesamt: {pct(total)}** ({total[1]} von {total[0]} Anweisungen)", "",
                      "| Bereich | Anweisungen | getestet | Abdeckung |", "|---|---:|---:|---:|", *rows, ""])


if __name__ == "__main__":
    print(summarize(Path(sys.argv[1] if len(sys.argv) > 1 else "coverage.json")))
