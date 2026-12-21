from __future__ import annotations

import signal
import sys

from .cli import main as _main
from .colours import C, color
from .logging_setup import logger
from .menu import _close_and_exit


def main():
    signal.signal(
        signal.SIGINT,
        lambda _s, _f: (
            print(color("\n\n  [!] Interrupted — owlsec.org  🦉\n", C.YELLOW)),
            _close_and_exit(),
        ),
    )
    try:
        raise SystemExit(_main())
    except KeyboardInterrupt:
        _close_and_exit()
    except EOFError:
        _close_and_exit()
    except Exception as exc:
        logger.exception("Fatal error")
        print(color(f"\n  [✘] Fatal error: {exc}\n", C.RED))
        sys.exit(1)
