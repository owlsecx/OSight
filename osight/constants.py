from __future__ import annotations

from pathlib import Path
from typing import List

TOOL        = "OSight"
VERSION     = "v1.0"
DEV         = "khaled.s.haddad"
SITE        = "owlsec.org"
YEAR        = "2026"
REPORT_DIR  = Path("osight_reports")
HIST_FILE   = Path("osight_history.json")
MAX_HIST    = 100
MAX_COL_W   = 45
MAX_ROWS_DISPLAY = 500
MAX_OPEN_FILES_PER_PROC = 10

# High-risk keywords for red-highlighting in query output
_HIGHLIGHT_KEYWORDS = frozenset([
    "nc -e", "bash -i", "base64", "/dev/tcp", "/dev/udp",
    "powershell", "metasploit", "4444", "msfvenom",
    "wget ", "curl ", "chmod +x", "ncat", "socat",
    "python -c", "perl -e", "ruby -e",
])

TABLES: List[str] = [
    "system_info",
    "processes",
    "users",
    "listening_ports",
    "connections",
    "network_interfaces",
    "env_vars",
    "open_files",
    "cron_jobs",
    "startup_items",
    "loaded_modules",
    "arp_cache",
    "dns_resolvers",
    "sudoers",
]
