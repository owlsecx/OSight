from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Dict, List, Tuple

def _own_env() -> Dict[str, str]:
    """The environment as it was before the packaged program changed it."""
    env = dict(os.environ)
    if getattr(sys, "frozen", False):
        for name in [n for n in env if n.startswith("_PYI") or n == "_MEIPASS2"]:
            del env[name]
        for name in ("LD_LIBRARY_PATH", "LIBPATH"):
            old = env.pop(name + "_ORIG", None)
            env.pop(name, None)
            if old:
                env[name] = old
    return env


def _run_cmd(args: List[str], timeout: int = 10) -> str:
    """Run a subprocess safely, returning stdout or empty string."""
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**_own_env(), "LC_ALL": "C"},
            errors="replace",
        )
        return result.stdout
    except (subprocess.TimeoutExpired, FileNotFoundError,
            PermissionError, OSError):
        return ""


_STARTED: Dict[Tuple[str, ...], "Future[str]"] = {}


def _start_cmds(commands: List[List[str]]) -> None:
    """Start slow programs side by side; _run_cmd takes their output later."""
    pool = ThreadPoolExecutor(max_workers=len(commands))
    for args in commands:
        _STARTED[tuple(args)] = pool.submit(_run_cmd, args)
    pool.shutdown(wait=False)


def _output_of(args: List[str]) -> str:
    started = _STARTED.pop(tuple(args), None)
    return started.result() if started else _run_cmd(args)
