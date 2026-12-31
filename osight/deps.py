from __future__ import annotations

try:
    import psutil
    HAVE_PSUTIL = True
except ImportError:
    psutil = None
    HAVE_PSUTIL = False
