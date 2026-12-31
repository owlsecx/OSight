from __future__ import annotations

import json
import platform
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from .banner import banner
from .colours import C, color
from .constants import REPORT_DIR, TABLES, TOOL, VERSION
from .database import NOTES, _get_conn
from .deps import HAVE_PSUTIL
from .display import _print_table
from .examples import EXAMPLES
from .history import _add_hist, _load_hist
from .query import _run_query
from .page import snapshot_page
from .save import _save_result, _write_private, _write_result
from .ui import SEP, _err, _info, _ok, _prompt, _warn, clear, pause

def _ask_save(result: Dict[str, Any], sql: str,
              output_dir: Optional[Path] = None) -> None:
    """Prompt user to save the result."""
    if not result["rows"] or result["error"]:
        return
    print()
    fmt = _prompt("Save result? (txt / json / html / n): ", C.YELLOW).lower()
    if fmt in ("txt", "json", "html"):
        try:
            path = _save_result(result, sql, fmt, output_dir)
            _ok(f"Saved → {path}")
            _add_hist(sql, len(result["rows"]), path)
        except OSError as exc:
            _err(f"Could not save: {exc}")
    else:
        _add_hist(sql, len(result["rows"]))


def _load_db_with_spinner(output_dir: Optional[Path] = None) -> None:
    """Load endpoint data into memory, show elapsed time."""
    _info("Loading endpoint data into memory …")
    t0 = time.time()
    _get_conn()
    _ok(f"Database ready in {time.time() - t0:.2f}s  —  "
        f"{color(str(len(TABLES)), C.WHITE)} tables available.")
    for note in NOTES:
        _warn(f"Not readable as this user: {note}")
    print()


# ── 1  INTERACTIVE SQL SHELL ──────────────────────────────────
def action_shell(output_dir: Optional[Path] = None) -> None:
    banner()
    print(color("  ┌─ INTERACTIVE SQL SHELL", C.YELLOW + C.BOLD))
    print()

    if not HAVE_PSUTIL:
        _warn("psutil not installed — pip install psutil")
        _warn("Some tables will be empty.")
        print()

    _load_db_with_spinner(output_dir)
    conn = _get_conn()

    print(color("  Type SQL queries. Shell commands:", C.DIM))
    cmds = [
        (".tables",          "list all tables"),
        (".schema <table>",  "show columns & types"),
        (".save [txt|json|html]", "save last result"),
        (".hist",            "show recent queries"),
        (".clear",           "clear screen"),
        (".exit / .quit",    "return to menu"),
    ]
    for cmd, desc in cmds:
        print("  " + color(cmd.ljust(24), C.CYAN) +
              color(desc, C.DIM))
    print()
    print(SEP)

    last_result: Optional[Dict[str, Any]] = None
    last_query  = ""

    while True:
        try:
            raw = input(color("\n  osight> ", C.CYAN + C.BOLD)).strip()
        except EOFError:
            print()
            break

        if not raw:
            continue

        low = raw.lower()

        if low in (".exit", ".quit", "exit", "quit"):
            break

        if low == ".clear":
            clear(); banner()
            continue

        if low == ".tables":
            cur  = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tbls = [r[0] for r in cur.fetchall()]
            print()
            for t in tbls:
                n = 0
                try:
                    n = conn.execute(
                        f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                except Exception:
                    pass
                print(f"  {color('·', C.CYAN)} {color(t.ljust(28), C.WHITE)}"
                      f"{color(f'({n} rows)', C.DIM)}")
            continue

        if low.startswith(".schema"):
            parts = raw.split()
            tbl   = parts[1].strip(";\"'") if len(parts) > 1 else ""
            if not tbl:
                _warn("Usage: .schema <table>")
                continue
            try:
                rows = conn.execute(
                    "SELECT * FROM pragma_table_info(?)", (tbl,)).fetchall()
                if rows:
                    print()
                    print(color(f"  Schema: {tbl}", C.YELLOW + C.BOLD))
                    for r in rows:
                        nn = color("NOT NULL", C.ORANGE) if r[3] else ""
                        pk = color("PK", C.CYAN)         if r[5] else ""
                        print(f"  {color(r[1].ljust(22), C.CYAN)}"
                              f"{color(r[2].ljust(10), C.DIM)}"
                              f" {nn} {pk}")
                else:
                    _warn(f"Table '{tbl}' not found.")
            except sqlite3.Error as exc:
                _err(str(exc))
            continue

        if low.startswith(".save"):
            parts = raw.split()
            fmt   = parts[1].lower() if len(parts) > 1 else "txt"
            if fmt not in ("txt", "json", "html"):
                _warn("Usage: .save [txt|json|html]")
                continue
            if not last_result or last_result["error"]:
                _warn("No successful result to save.")
                continue
            try:
                path = _save_result(last_result, last_query, fmt, output_dir)
                _ok(f"Saved → {path}")
                _add_hist(last_query, len(last_result["rows"]), path)
            except OSError as exc:
                _err(f"Save failed: {exc}")
            continue

        if low == ".hist":
            hist = _load_hist()
            if not hist:
                _info("No history yet.")
                continue
            print()
            for i, h in enumerate(hist[-20:], 1):
                print(f"  {color(str(i).rjust(3), C.DIM)}  "
                      f"{color(h['ts'], C.DIM)}  "
                      f"{color(h['query'][:55], C.WHITE)}"
                      f"  {color(str(h['rows']) + ' rows', C.CYAN)}")
            continue

        # Regular SQL
        print()
        last_result = _run_query(raw)
        last_query  = raw
        n = _print_table(last_result)
        if last_result and not last_result["error"]:
            _add_hist(raw, n)

    print()
    _info("Shell closed.")
    pause()


# ── 2  QUICK QUERY ────────────────────────────────────────────
def action_quick(output_dir: Optional[Path] = None) -> None:
    banner()
    print(color("  ┌─ QUICK QUERY", C.YELLOW + C.BOLD))
    print()

    if not HAVE_PSUTIL:
        _warn("psutil not installed — some tables may be empty.")
        print()

    _load_db_with_spinner(output_dir)

    sql = _prompt("SQL query: ")
    if not sql:
        _warn("No query entered.")
        pause()
        return

    print()
    result = _run_query(sql)
    _print_table(result)
    _ask_save(result, sql, output_dir)
    pause()


# ── 3  EXAMPLE QUERIES ────────────────────────────────────────
def action_examples(output_dir: Optional[Path] = None) -> None:
    banner()
    print(color("  ┌─ EXAMPLE QUERIES", C.YELLOW + C.BOLD))
    print()

    for i, (name, _) in enumerate(EXAMPLES, 1):
        print(f"  {color(f'[{i:02}]', C.GREEN)}  {color(name, C.WHITE)}")

    print()
    raw = _prompt(f"Select example (1–{len(EXAMPLES)}, or Enter to skip): ")
    if not raw or not raw.isdigit():
        pause()
        return

    idx = int(raw) - 1
    if not (0 <= idx < len(EXAMPLES)):
        _warn("Invalid selection.")
        pause()
        return

    name, sql = EXAMPLES[idx]
    banner()
    print(color(f"  ┌─ {name}", C.YELLOW + C.BOLD))
    print()
    _info(f"Query: {color(sql, C.DIM)}")
    print()
    _load_db_with_spinner(output_dir)

    result = _run_query(sql)
    _print_table(result)
    _ask_save(result, sql, output_dir)
    pause()


# ── 4  TABLE BROWSER ──────────────────────────────────────────
def action_browser(output_dir: Optional[Path] = None) -> None:
    banner()
    print(color("  ┌─ TABLE BROWSER", C.YELLOW + C.BOLD))
    print()
    _load_db_with_spinner(output_dir)
    conn = _get_conn()

    print(color("  Available tables:", C.DIM))
    print()
    for i, tbl in enumerate(TABLES, 1):
        try:
            n = conn.execute(
                f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        except Exception:
            n = 0
        print(f"  {color(f'[{i:02}]', C.GREEN)}"
              f"  {color(tbl.ljust(26), C.WHITE)}"
              f"{color(f'({n} rows)', C.DIM)}")

    print()
    raw = _prompt(f"Select table (1–{len(TABLES)}): ")
    if not raw or not raw.isdigit():
        pause()
        return

    idx = int(raw) - 1
    if not (0 <= idx < len(TABLES)):
        _warn("Invalid selection.")
        pause()
        return

    tbl = TABLES[idx]
    banner()
    print(color(f"  ┌─ TABLE: {tbl.upper()}", C.YELLOW + C.BOLD))
    print()

    # Schema
    print(color("  Columns:", C.DIM))
    try:
        for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall():
            nn = color(" NOT NULL", C.ORANGE) if r[3] else ""
            pk = color(" PK",       C.CYAN)   if r[5] else ""
            print(f"  {color(r[1].ljust(22), C.CYAN)}"
                  f"{color(r[2].ljust(10), C.DIM)}{nn}{pk}")
    except sqlite3.Error as exc:
        _err(str(exc))
    print()

    sql    = f"SELECT * FROM {tbl} LIMIT 100;"
    result = _run_query(sql)
    _print_table(result)
    _ask_save(result, sql, output_dir)
    pause()


# ── 5  QUERY HISTORY ──────────────────────────────────────────
def action_history(output_dir: Optional[Path] = None) -> None:
    banner()
    print(color("  ┌─ QUERY HISTORY", C.YELLOW + C.BOLD))
    print()

    hist = _load_hist()
    if not hist:
        _info("No history yet.")
        pause()
        return

    for i, h in enumerate(reversed(hist), 1):
        sv_c = color(f"  → {h['saved']}", C.DIM) if h.get("saved") else ""
        print(f"  {color(f'[{i:02}]', C.GREEN)}"
              f"  {color(h['ts'], C.DIM)}"
              f"  {color(h['query'][:52], C.WHITE)}"
              f"  {color(str(h['rows']) + ' rows', C.CYAN)}"
              f"{sv_c}")

    print()
    raw = _prompt("Re-run query number (or Enter to skip): ")
    if not raw or not raw.isdigit():
        pause()
        return

    idx   = int(raw) - 1
    rhist = list(reversed(hist))
    if not (0 <= idx < len(rhist)):
        _warn("Invalid selection.")
        pause()
        return

    sql = rhist[idx]["query"]
    print()
    _info(f"Re-running: {color(sql, C.DIM)}")
    print()

    _load_db_with_spinner(output_dir)
    result = _run_query(sql)
    _print_table(result)
    _ask_save(result, sql, output_dir)
    pause()


# ── 6  FULL ENDPOINT SNAPSHOT ─────────────────────────────────
def action_snapshot(output_dir: Optional[Path] = None, ask: bool = True) -> bool:
    """Write every table; False when something could not be written."""
    good = True
    found: Dict[str, Dict[str, Any]] = {}
    banner()
    print(color("  ┌─ FULL ENDPOINT SNAPSHOT", C.YELLOW + C.BOLD))
    print()
    _warn("This queries ALL tables and saves results to disk.")
    print()

    if ask and _prompt("Continue? (y/n): ").lower() != "y":
        pause()
        return True

    _load_db_with_spinner(output_dir)

    snap_dir = (output_dir or REPORT_DIR) / f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        snap_dir.mkdir(parents=True, mode=0o700)
    except OSError as exc:
        _err(f"Cannot create {snap_dir}: {exc.strerror or exc}")
        if ask:
            pause()
        return False

    for tbl in TABLES:
        sql    = f"SELECT * FROM {tbl};"
        result = _run_query(sql)
        found[tbl] = result
        if result["error"] or not result["rows"]:
            _info(f"  {tbl:<26} {color('(empty)', C.DIM)}")
            continue
        path = str(snap_dir / f"{tbl}.txt")
        try:
            _write_result(Path(path), result, sql)
            _ok(f"  {tbl:<26} "
                f"{color(str(len(result['rows'])) + ' rows', C.CYAN)}"
                f"  → {path}")
        except OSError as exc:
            _err(f"  {tbl}: could not write — {exc}")
            good = False

    # JSON index
    idx_path = snap_dir / "_index.json"
    try:
        _write_private(
            idx_path, json.dumps({
                "tool":      TOOL,
                "version":   VERSION,
                "generated": datetime.now().isoformat(),
                "hostname":  platform.node(),
                "os":        platform.system(),
                "tables":    {n: len(t["rows"]) for n, t in found.items()},
                "not_readable": NOTES,
            }, indent=2, ensure_ascii=False),
        )
        _write_private(snap_dir / "_snapshot.html", snapshot_page(found, NOTES))
    except OSError as exc:
        _err(f"Index write failed: {exc}")
        good = False

    print()
    (_ok if good else _err)(f"Snapshot {'saved' if good else 'not complete'} → {snap_dir}/")
    if ask:
        pause()
    return good
