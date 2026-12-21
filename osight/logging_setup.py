from __future__ import annotations

import logging
import sys

logging.basicConfig(
    level=logging.WARNING,
    format="%(levelname)s [OSight]: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("OSight")
