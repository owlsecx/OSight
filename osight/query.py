from __future__ import annotations

import sqlite3
from typing import Any, Dict, Optional

from .database import _get_conn

_ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, 33}     # 33: WITH RECURSIVE


def _reader(action: int, arg1: Optional[str], arg2: Optional[str], *_rest: Any) -> int:
    """SQLite asks this for every step of a statement. Whatever changes data,
    opens or writes a file (ATTACH, VACUUM INTO …) is refused, however it is
    written; a word such as "update" inside a text is no reason to refuse."""
    if action == sqlite3.SQLITE_PRAGMA:
        return sqlite3.SQLITE_OK if (arg1 or "").lower() in ("table_info", "table_list") else sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in ("load_extension", "writefile"):
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK if action in _ALLOWED else sqlite3.SQLITE_DENY


def _run_query(sql: str) -> Dict[str, Any]:
    failed: Dict[str, Any] = {"cols": [], "rows": []}
    if not sql.strip(" ;\t\n"):
        return {**failed, "error": "Empty query."}
    conn = _get_conn()
    conn.set_authorizer(_reader)
    try:
        cur  = conn.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        return {"cols": cols, "rows": [list(r) for r in cur.fetchall()], "error": None}
    except (sqlite3.Error, sqlite3.Warning, ValueError) as exc:
        text = str(exc)
        if "not authorized" in text or "prohibited" in text:
            text = "Only reading is permitted in OSight."
        return {**failed, "error": text}
    finally:
        conn.set_authorizer(None)
