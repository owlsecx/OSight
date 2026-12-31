from __future__ import annotations

import json
import os
import platform
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .constants import DEV, REPORT_DIR, SITE, TOOL, VERSION
from .database import NOTES
from .display import _clean
from .page import query_page

def _build_txt_lines(result: Dict[str, Any], query: str) -> List[str]:
    cols   = result["cols"]
    rrows  = result["rows"]
    widths = [
        min(200, max(len(c), max((len(_clean(r[i])) for r in rrows), default=0)))
        for i, c in enumerate(cols)
    ]
    lines = [
        f"{TOOL} {VERSION}  ·  {DEV}  ·  {SITE}",
        "=" * 62,
        f"Generated : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Host      : {platform.node()}",
        f"Rows      : {len(rrows)}",
        f"Query     : {query.strip()}",
        "=" * 62,
        "",
    ]
    hdr = "  " + "  ".join(c.ljust(widths[i]) for i, c in enumerate(cols))
    lines.append(hdr)
    lines.append("  " + "─" * (sum(widths) + len(widths) * 2))
    for row in rrows:
        cells = "  ".join(
            _clean(v).ljust(widths[i]) for i, v in enumerate(row))
        lines.append(f"  {cells}".rstrip())
    if NOTES:
        lines += ["", "Not readable as this user:"] + [f"  - {n}" for n in NOTES]
    lines += ["", "─" * 62, f"{TOOL}  ·  {DEV}  ·  {SITE}"]
    return lines


def _save_result(result: Dict[str, Any],
                 query: str,
                 fmt: str = "txt",
                 output_dir: Optional[Path] = None) -> str:
    d = output_dir or REPORT_DIR
    d.mkdir(parents=True, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = d / f"osight_{ts}.{fmt}"
    n = 1
    while path.exists():                        # two in one second
        n += 1
        path = d / f"osight_{ts}_{n}.{fmt}"
    _write_result(path, result, query)
    return str(path)


def _write_result(path: Path, result: Dict[str, Any], query: str) -> None:
    """The ending of the name decides the format: .json, .html or text."""
    if path.suffix == ".json":
        text = json.dumps({
            "tool":      TOOL,
            "version":   VERSION,
            "author":    DEV,
            "site":      SITE,
            "generated": datetime.now().isoformat(),
            "hostname":  platform.node(),
            "query":     query,
            "rows":      len(result["rows"]),
            "not_readable": NOTES,
            "results":   [dict(zip(result["cols"], r))
                          for r in result["rows"]],
        }, indent=2, ensure_ascii=False)
    elif path.suffix in (".html", ".htm"):
        text = query_page(result, query, NOTES)
    else:
        text = "\n".join(_build_txt_lines(result, query)) + "\n"
    _write_private(path, text)


def _write_private(path: Path, text: str) -> None:
    """The data holds environment variables and command lines: only for the owner."""
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="backslashreplace") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
