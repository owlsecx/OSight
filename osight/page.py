from __future__ import annotations

import platform
from datetime import datetime
from typing import Any, Dict, List

from .constants import DEV, SITE, TOOL, VERSION
from .htmlkit import html_page, html_search, html_table, html_tiles


def _finish(title: str, meta: List[Any], body: str, notes: List[str]) -> str:
    if notes:
        body += "<h2>Not readable as this user</h2>" + html_table(["What"], [[n] for n in notes])
    return html_page(TOOL, VERSION, f"{DEV} · {SITE}", title,
                     [("Host", platform.node()), ("Time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")), *meta], body)


def query_page(result: Dict[str, Any], query: str, notes: List[str]) -> str:
    """One result as a self-contained page; every text is escaped."""
    rows = [["NULL" if v is None else v for v in r] for r in result["rows"]]
    body = html_tiles([("Rows", str(len(rows)), ""), ("Columns", str(len(result["cols"])), "")])
    return _finish("Query result", [("Query", query.strip())],
                   body + "<h2>Result</h2>" + html_search("Filter the rows…") + html_table(result["cols"], rows, True), notes)


def snapshot_page(tables: Dict[str, Dict[str, Any]], notes: List[str]) -> str:
    """Every table of a snapshot on one page."""
    body = html_tiles([(name, str(len(t["rows"])), "rows") for name, t in tables.items()]) + html_search("Filter every table…")
    for name, t in tables.items():
        body += f"<h2>{name}</h2>" + (html_table(t["cols"], [["NULL" if v is None else v for v in r] for r in t["rows"]], True)
                                      if t["rows"] else "<p>no rows</p>")
    return _finish("Endpoint snapshot", [], body, notes)
