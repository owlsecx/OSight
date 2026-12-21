from __future__ import annotations

import subprocess
from typing import List

def _run_cmd(args: List[str], timeout: int = 10) -> str:
    """Run a subprocess safely, returning stdout or empty string."""
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.stdout
    except (subprocess.TimeoutExpired, FileNotFoundError,
            PermissionError, OSError):
        return ""
