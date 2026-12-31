from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List

from .constants import HIST_FILE, MAX_HIST
from .logging_setup import logger

def _load_hist() -> List[Dict[str, Any]]:
    if HIST_FILE.exists():
        try:
            data = json.loads(HIST_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [h for h in data if isinstance(h, dict) and {"ts", "query", "rows"} <= set(h)]
        except Exception:
            pass
    return []


def _save_hist(hist: List[Dict[str, Any]]) -> None:
    try:
        HIST_FILE.touch(mode=0o600)
        HIST_FILE.write_text(
            json.dumps(hist[-MAX_HIST:], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError as exc:
        logger.warning("Cannot write history: %s", exc)


def _add_hist(query: str, rows: int, saved: str = "") -> None:
    # Persistent history is opt-in. Explicit clearing remains available.
    import os
    if os.environ.get("OSIGHT_SAVE_HISTORY") != "1":
        return
    hist = _load_hist()
    hist.append({
        "ts":    datetime.now().isoformat()[:19],
        "query": query.strip(),
        "rows":  rows,
        "saved": saved,
    })
    _save_hist(hist)
