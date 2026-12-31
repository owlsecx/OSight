from __future__ import annotations

import sys

from .cli import cli_main
from .colours import C, color
from .interrupt import single_interrupt
from .logging_setup import logger
from .menu import _close_and_exit


def main():
    single_interrupt()
    try:
        raise SystemExit(cli_main())
    except KeyboardInterrupt:
        print(color("\n\n  [!] Interrupted — owlsec.org  🦉\n", C.YELLOW))
        sys.exit(130)
    except EOFError:
        print()
        _close_and_exit()
    except Exception as exc:
        logger.exception("Fatal error")
        print(color(f"\n  [✘] Fatal error: {exc}\n", C.RED))
        sys.exit(1)
