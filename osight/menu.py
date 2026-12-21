from __future__ import annotations

import getpass
import sys
import time
from pathlib import Path
from typing import Optional

from . import database as database
from .actions import action_browser, action_examples, action_history, action_quick, action_shell, action_snapshot
from .banner import banner
from .colours import C, color
from .deps import HAVE_PSUTIL
from .examples import EXAMPLES
from .help_text import show_help
from .history import _load_hist
from .ui import SEP, _prompt, _warn, clear

def main_menu(output_dir: Optional[Path] = None) -> None:
    while True:
        banner()

        psutil_s = (color("psutil OK", C.GREEN)
                    if HAVE_PSUTIL
                    else color("psutil missing — pip install psutil", C.RED))
        hist_n   = len(_load_hist())
        user_s   = color(getpass.getuser(), C.CYAN)

        print(f"  {color('User:', C.DIM)} {user_s}"
              f"  {color('|', C.DIM)}  {psutil_s}"
              f"  {color(f'|  history: {hist_n}', C.DIM)}")
        print()

        items = [
            ("1", "SQL Shell",       "interactive REPL — run any SELECT query"),
            ("2", "Quick Query",     "run a single query and export"),
            ("3", "Example Queries", f"{len(EXAMPLES)} ready-made purple team queries"),
            ("4", "Table Browser",   "browse tables with schema + data"),
            ("5", "Query History",   "view and re-run past queries"),
            ("6", "Full Snapshot",   "dump all tables to disk"),
        ]
        for key, name, desc in items:
            print(f"  {color(f'[{key}]', C.GREEN)}"
                  f"  {color(name, C.WHITE):<22}"
                  f" {color('─ ' + desc, C.DIM)}")

        print()
        print(f"  {color('[H]', C.YELLOW)}  {color('Help', C.YELLOW):<22}"
              f" {color('[X]', C.RED)}  {color('Exit', C.RED)}")
        print()
        print(SEP)

        choice = _prompt("Select: ").upper()

        if choice == "1":
            action_shell(output_dir)
        elif choice == "2":
            action_quick(output_dir)
        elif choice == "3":
            action_examples(output_dir)
        elif choice == "4":
            action_browser(output_dir)
        elif choice == "5":
            action_history(output_dir)
        elif choice == "6":
            action_snapshot(output_dir)
        elif choice == "H":
            show_help()
        elif choice in ("X", "Q", "0"):
            _close_and_exit()
        else:
            _warn("Invalid choice.")
            time.sleep(0.4)


def _close_and_exit() -> None:
    if database._DB_CONN:
        try:
            database._DB_CONN.close()
        except Exception:
            pass
    clear()
    print(color("\n  [✔] OSight closed. owlsec.org  🦉\n", C.CYAN))
    sys.exit(0)
