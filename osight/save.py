from __future__ import annotations

import json
import os
import platform
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .constants import DEV, REPORT_DIR, SITE, TOOL, VERSION
from .display import _truncate

def _build_txt_lines(result: Dict[str, Any], query: str) -> List[str]:
    cols   = result["cols"]
    rrows  = result["rows"]
    widths = [
        min(50, max(len(c), max((len(str(r[i])) for r in rrows), default=0)))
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
            _truncate(v, 50).ljust(widths[i]) for i, v in enumerate(row))
        lines.append(f"  {cells}")
    lines += ["", "─" * 62, f"{TOOL}  ·  {DEV}  ·  {SITE}"]
    return lines


def _save_result(result: Dict[str, Any],
                 query: str,
                 fmt: str = "txt",
                 output_dir: Optional[Path] = None) -> str:
    d = output_dir or REPORT_DIR
    d.mkdir(parents=True, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = str(d / f"osight_{ts}.{fmt}")

    if fmt == "json":
        payload = {
            "tool":      TOOL,
            "version":   VERSION,
            "author":    DEV,
            "site":      SITE,
            "generated": datetime.now().isoformat(),
            "hostname":  platform.node(),
            "query":     query,
            "rows":      len(result["rows"]),
            "results":   [dict(zip(result["cols"], r))
                          for r in result["rows"]],
        }
        # Atomic write
        d2, tmp = str(d), ""
        try:
            fd, tmp = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=d2)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2, ensure_ascii=False)
            os.replace(tmp, path)
        except OSError:
            if tmp and os.path.exists(tmp):
                os.remove(tmp)
            raise
    else:
        lines = _build_txt_lines(result, query)
        Path(path).write_text("\n".join(lines), encoding="utf-8")

    return path
