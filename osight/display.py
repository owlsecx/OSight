from __future__ import annotations

from typing import Any, Dict, List

from .colours import C, color
from .constants import MAX_COL_W, MAX_ROWS_DISPLAY, _HIGHLIGHT_KEYWORDS
from .ui import _err, _info, _ok, _warn

def _truncate(val: Any, width: int) -> str:
    s = str(val) if val is not None else "NULL"
    return s[:width - 1] + "…" if len(s) > width else s


def _print_table(result: Dict[str, Any],
                 limit: int = MAX_ROWS_DISPLAY) -> int:
    if result["error"]:
        _err(f"SQL Error: {result['error']}")
        return 0

    cols = result["cols"]
    rows = result["rows"]

    if not rows:
        _info("Query returned 0 rows.")
        return 0

    display_rows = rows[:limit]

    # Compute column widths
    widths: List[int] = []
    for i, col in enumerate(cols):
        col_vals = [_truncate(r[i], MAX_COL_W) for r in display_rows]
        widths.append(min(
            MAX_COL_W,
            max(len(col), max((len(v) for v in col_vals), default=0))
        ))

    sep_line = color(
        "  +" + "+".join("─" * (w + 2) for w in widths) + "+", C.DIM)
    header = "  |" + "|".join(
        color(f" {col.ljust(widths[i])} ", C.YELLOW + C.BOLD)
        for i, col in enumerate(cols)
    ) + "|"

    print(sep_line)
    print(header)
    print(sep_line)

    for row in display_rows:
        cells: List[str] = []
        for i, val in enumerate(row):
            cell = _truncate(val, MAX_COL_W).ljust(widths[i])
            low  = cell.lower()
            if any(k in low for k in _HIGHLIGHT_KEYWORDS):
                cell = color(cell, C.RED + C.BOLD)
            else:
                cell = color(cell, C.WHITE)
            cells.append(f" {cell} ")
        print("  |" + "|".join(cells) + "|")

    print(sep_line)

    if len(rows) > limit:
        _warn(f"Showing {limit}/{len(rows)} rows. Use LIMIT in your query.")
    else:
        _ok(f"{len(rows)} row(s) returned.")

    return len(rows)
