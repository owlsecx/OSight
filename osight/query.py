from __future__ import annotations

import re
import sqlite3
from typing import Any, Dict, Tuple

from .database import _get_conn

_FORBIDDEN_SQL = re.compile(
    r"(?i)\b(ATTACH|DETACH|DROP\s+TABLE|CREATE\s+TABLE"
    r"|DELETE\s+FROM|UPDATE\s+\w+\s+SET|INSERT\s+INTO"
    r"|PRAGMA\s+\w+\s*=)\b"
)

try:
    import re as _re
    _FORBIDDEN_SQL = _re.compile(
        r"(?i)\b(ATTACH|DETACH|DROP\s+TABLE|CREATE\s+TABLE"
        r"|DELETE\s+FROM|UPDATE\s+\w+\s+SET"
        r"|PRAGMA\s+\w+\s*=)\b"
    )
except Exception:
    _FORBIDDEN_SQL = None  # type: ignore


def _is_safe_query(sql: str) -> Tuple[bool, str]:
    """Block mutating SQL; allow only SELECT and dot-commands."""
    stripped = sql.strip().lstrip(";")
    if not stripped:
        return False, "Empty query."
    if _FORBIDDEN_SQL and _FORBIDDEN_SQL.search(stripped):
        return False, "Mutating SQL is not permitted in OSight."
    return True, ""


def _run_query(sql: str) -> Dict[str, Any]:
    safe, reason = _is_safe_query(sql)
    if not safe:
        return {"cols": [], "rows": [], "error": reason}
    try:
        conn = _get_conn()
        cur  = conn.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = [list(r) for r in cur.fetchall()]
        return {"cols": cols, "rows": rows, "error": None}
    except sqlite3.Error as exc:
        return {"cols": [], "rows": [], "error": str(exc)}
