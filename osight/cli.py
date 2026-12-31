from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from .actions import _ask_save, _load_db_with_spinner, action_snapshot
from .banner import banner
from .constants import SITE, VERSION
from .display import _print_table
from .menu import main_menu
from .query import _run_query
from .save import _write_result
from .self_test import action_self_test
from .ui import _err, _ok

def _parse_args() -> Any:
    import argparse
    p = argparse.ArgumentParser(
        prog="OSight",
        description="Endpoint Visibility & SQL Query Engine — owlsec.org",
        add_help=True,
    )
    p.add_argument("-q", "--query",      metavar="SQL",
                   help="Run a single SQL query and exit")
    p.add_argument("--save",             metavar="FILE",
                   help="With -q: write the result; .json, .html or text by the ending")
    p.add_argument("--snapshot",         action="store_true",
                   help="Run a full snapshot to disk and exit")
    p.add_argument("--output-dir",       metavar="DIR",
                   help="Directory for report output (default: osight_reports/)")
    p.add_argument("--no-color",         action="store_true",
                   help="Disable ANSI color output")
    p.add_argument("--list-tables",      action="store_true",
                   help="List collected SQLite tables and exit")
    p.add_argument("--self-test",        action="store_true",
                   help="Offline sandboxed self-test (temp DB, no network)")
    p.add_argument("-v", "--version",    action="version",
                   version=f"OSight {VERSION} — {SITE}")
    return p.parse_args()


def cli_main() -> int:
    if len(sys.argv) > 1:
        args = _parse_args()

        output_dir = Path(args.output_dir) if args.output_dir else None

        if args.snapshot:
            banner()
            return 0 if action_snapshot(output_dir, ask=False) else 1

        if args.save and args.query is None:
            _err("--save belongs to -q")
            return 2

        if args.query is not None:
            banner()
            _load_db_with_spinner(output_dir)
            result = _run_query(args.query)
            _print_table(result)
            if result["error"]:
                return 1
            if args.save:
                try:
                    _write_result(Path(args.save), result, args.query)
                except OSError as exc:
                    _err(f"Could not save: {exc}")
                    return 1
                _ok(f"Saved → {args.save}")
            elif result["rows"] and sys.stdin.isatty():
                _ask_save(result, args.query, output_dir)
            return 0

        if getattr(args, "self_test", False):
            return action_self_test()

        if getattr(args, "list_tables", False):
            banner()
            _load_db_with_spinner(output_dir)
            result = _run_query(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            _print_table(result)
            return 0 if not result.get("error") else 1

        if args.output_dir:
            main_menu(output_dir)
            return 0

    main_menu()
    return 0
