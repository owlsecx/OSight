from __future__ import annotations

from . import database as database
from .banner import banner
from .colours import C, color
from .database import _get_conn
from .query import _run_query
from .ui import _err, _ok

def action_self_test() -> int:
    """Offline sandboxed check — in-memory SQLite only, no network I/O."""
    banner()
    print(color("  ┌─ OFFLINE SANDBOX SELF-TEST", C.YELLOW + C.BOLD))
    print()
    n = 0
    # Isolate from any prior session DB
    prev_conn, prev_built = database._DB_CONN, database._DB_BUILT
    database._DB_CONN, database._DB_BUILT = None, False
    try:
        conn = _get_conn()  # builds schema + local collectors
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        assert "system_info" in tables and "processes" in tables
        _ok(f"Schema OK — {len(tables)} tables"); n += 1
        rows = list(conn.execute("SELECT hostname, current_user FROM system_info"))
        assert rows
        _ok(f"system_info readable (host={rows[0][0]!r})"); n += 1
        result = _run_query("SELECT name FROM processes LIMIT 3")
        assert not result.get("error")
        _ok(f"SELECT path OK — cols={result['cols']} rows={len(result['rows'])}"); n += 1
        bad = _run_query("DROP TABLE processes")
        assert bad.get("error"), "mutating SQL should be blocked"
        _ok(f"Mutating SQL blocked: {bad['error']}"); n += 1
        listed = _run_query(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        assert not listed.get("error") and len(listed["rows"]) >= 5
        _ok(f"sqlite_master list OK — {len(listed['rows'])} tables"); n += 1
        print()
        _ok(f"Sandbox passed ({n}/5). Local collectors only; no network used.")
        return 0
    except Exception as exc:
        _err(f"Self-test failed: {exc}")
        return 1
    finally:
        try:
            if database._DB_CONN is not None:
                database._DB_CONN.close()
        except Exception:
            pass
        database._DB_CONN, database._DB_BUILT = prev_conn, prev_built
