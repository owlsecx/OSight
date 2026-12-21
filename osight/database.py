from __future__ import annotations

import getpass
import os
import platform
import socket
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

from .cmd import _run_cmd
from .constants import MAX_OPEN_FILES_PER_PROC
from .deps import HAVE_PSUTIL, psutil
from .logging_setup import logger

_DB_CONN:  Optional[sqlite3.Connection] = None
_DB_BUILT: bool = False


def _get_conn() -> sqlite3.Connection:
    global _DB_CONN, _DB_BUILT
    if _DB_CONN is None:
        _DB_CONN = sqlite3.connect(":memory:")
        _DB_CONN.row_factory = sqlite3.Row
    if not _DB_BUILT:
        _build_tables(_DB_CONN)
        _DB_BUILT = True
    return _DB_CONN


def _exec(cursor: sqlite3.Cursor, sql: str,
          params: tuple = ()) -> None:
    """Execute silently; log warnings only at DEBUG level."""
    try:
        cursor.execute(sql, params)
    except sqlite3.Error as exc:
        logger.debug("SQL exec error: %s | sql=%s", exc, sql[:80])


def _build_tables(conn: sqlite3.Connection) -> None:
    """Populate all virtual tables with live endpoint data."""
    cur = conn.cursor()

    # ── system_info ──────────────────────────────────────────
    _exec(cur, """CREATE TABLE system_info (
        hostname TEXT, os_name TEXT, os_version TEXT,
        arch TEXT, kernel TEXT, uptime_sec INTEGER,
        cpu_count INTEGER, ram_mb INTEGER,
        python_ver TEXT, current_user TEXT
    )""")
    try:
        uptime = int(time.time() - psutil.boot_time()) if HAVE_PSUTIL else 0
        ram_mb = int(psutil.virtual_memory().total / 1024 / 1024) if HAVE_PSUTIL else 0
        cpu_n  = psutil.cpu_count() if HAVE_PSUTIL else os.cpu_count() or 0
        _exec(cur, "INSERT INTO system_info VALUES (?,?,?,?,?,?,?,?,?,?)", (
            platform.node(),
            platform.system(),
            platform.version(),
            platform.machine(),
            platform.release(),
            uptime,
            cpu_n,
            ram_mb,
            platform.python_version(),
            getpass.getuser(),
        ))
    except Exception as exc:
        logger.debug("system_info: %s", exc)

    # ── processes ─────────────────────────────────────────────
    _exec(cur, """CREATE TABLE processes (
        pid INTEGER, ppid INTEGER, name TEXT,
        path TEXT, cmdline TEXT, username TEXT,
        status TEXT, cpu_pct REAL, mem_mb REAL,
        create_time TEXT, num_threads INTEGER
    )""")
    if HAVE_PSUTIL:
        attrs = ["pid", "ppid", "name", "exe", "cmdline",
                 "username", "status", "cpu_percent",
                 "memory_info", "create_time", "num_threads"]
        for proc in psutil.process_iter(attrs):
            try:
                i   = proc.info
                cmd = " ".join(i["cmdline"]) if i.get("cmdline") else ""
                mem = round(i["memory_info"].rss / 1024 / 1024, 2) \
                      if i.get("memory_info") else 0.0
                ct  = datetime.fromtimestamp(
                    i["create_time"]).strftime("%Y-%m-%d %H:%M:%S") \
                      if i.get("create_time") else ""
                _exec(cur, "INSERT INTO processes VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                    i["pid"],
                    i.get("ppid") or 0,
                    i.get("name") or "",
                    i.get("exe") or "",
                    cmd[:300],
                    i.get("username") or "unknown",
                    i.get("status") or "",
                    i.get("cpu_percent") or 0.0,
                    mem,
                    ct,
                    i.get("num_threads") or 0,
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied,
                    psutil.ZombieProcess):
                pass

    # ── users ─────────────────────────────────────────────────
    _exec(cur, """CREATE TABLE users (
        username TEXT, terminal TEXT,
        host TEXT, started TEXT, pid INTEGER
    )""")
    if HAVE_PSUTIL:
        for u in psutil.users():
            try:
                _exec(cur, "INSERT INTO users VALUES (?,?,?,?,?)", (
                    u.name,
                    u.terminal or "",
                    u.host or "local",
                    datetime.fromtimestamp(u.started).strftime(
                        "%Y-%m-%d %H:%M:%S"),
                    u.pid or 0,
                ))
            except Exception:
                pass
    else:
        _exec(cur, "INSERT INTO users VALUES (?,?,?,?,?)", (
            getpass.getuser(), "", "local",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 0))

    # ── listening_ports ───────────────────────────────────────
    _exec(cur, """CREATE TABLE listening_ports (
        pid INTEGER, port INTEGER, protocol TEXT,
        address TEXT, process_name TEXT, process_path TEXT
    )""")
    if HAVE_PSUTIL:
        pid_info: Dict[int, Tuple[str, str]] = {}
        for proc in psutil.process_iter(["pid", "name", "exe"]):
            try:
                pid_info[proc.info["pid"]] = (
                    proc.info.get("name") or "",
                    proc.info.get("exe") or "",
                )
            except Exception:
                pass
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.status == psutil.CONN_LISTEN:
                    name, path = pid_info.get(c.pid or 0, ("unknown", ""))
                    _exec(cur, "INSERT INTO listening_ports VALUES (?,?,?,?,?,?)", (
                        c.pid or 0,
                        c.laddr.port,
                        "tcp",
                        c.laddr.ip,
                        name,
                        path,
                    ))
        except psutil.AccessDenied:
            pass

    # ── connections (all active) ──────────────────────────────
    _exec(cur, """CREATE TABLE connections (
        pid INTEGER, process_name TEXT,
        local_ip TEXT, local_port INTEGER,
        remote_ip TEXT, remote_port INTEGER,
        status TEXT, protocol TEXT
    )""")
    if HAVE_PSUTIL:
        pid_names: Dict[int, str] = {
            p.pid: (p.info.get("name") or "")
            for p in psutil.process_iter(["pid", "name"])
            if p.info.get("pid")
        }
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.raddr:
                    _exec(cur, "INSERT INTO connections VALUES (?,?,?,?,?,?,?,?)", (
                        c.pid or 0,
                        pid_names.get(c.pid or 0, "unknown"),
                        c.laddr.ip if c.laddr else "",
                        c.laddr.port if c.laddr else 0,
                        c.raddr.ip if c.raddr else "",
                        c.raddr.port if c.raddr else 0,
                        c.status or "",
                        "tcp",
                    ))
        except psutil.AccessDenied:
            pass

    # ── network_interfaces ────────────────────────────────────
    _exec(cur, """CREATE TABLE network_interfaces (
        name TEXT, ip TEXT, ip6 TEXT, mac TEXT,
        bytes_sent INTEGER, bytes_recv INTEGER,
        packets_sent INTEGER, packets_recv INTEGER,
        is_up INTEGER, speed_mbps INTEGER
    )""")
    if HAVE_PSUTIL:
        addrs  = psutil.net_if_addrs()
        stats  = psutil.net_if_stats()
        io     = psutil.net_io_counters(pernic=True)
        for iface, addr_list in addrs.items():
            ip   = next((a.address for a in addr_list
                         if a.family == socket.AF_INET), "")
            ip6  = next((a.address for a in addr_list
                         if a.family == socket.AF_INET6), "")
            mac  = next((a.address for a in addr_list
                         if hasattr(psutil, "AF_LINK") and
                         a.family == psutil.AF_LINK), "")
            st   = stats.get(iface)
            up   = int(st.isup) if st else 0
            spd  = st.speed if st else 0
            nio  = io.get(iface)
            bs   = nio.bytes_sent   if nio else 0
            br   = nio.bytes_recv   if nio else 0
            ps   = nio.packets_sent if nio else 0
            pr   = nio.packets_recv if nio else 0
            _exec(cur, "INSERT INTO network_interfaces VALUES (?,?,?,?,?,?,?,?,?,?)", (
                iface, ip, ip6, mac, bs, br, ps, pr, up, spd))

    # ── env_vars ──────────────────────────────────────────────
    _exec(cur, "CREATE TABLE env_vars (name TEXT, value TEXT)")
    for k, v in os.environ.items():
        _exec(cur, "INSERT INTO env_vars VALUES (?,?)", (k, v[:500]))

    # ── open_files ────────────────────────────────────────────
    _exec(cur, """CREATE TABLE open_files (
        pid INTEGER, process_name TEXT, path TEXT, fd INTEGER
    )""")
    if HAVE_PSUTIL:
        pid_names2: Dict[int, str] = {}
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                pid_names2[proc.info["pid"]] = proc.info.get("name") or ""
            except Exception:
                pass
        for proc in psutil.process_iter(["pid"]):
            try:
                for f in proc.open_files()[:MAX_OPEN_FILES_PER_PROC]:
                    _exec(cur, "INSERT INTO open_files VALUES (?,?,?,?)", (
                        proc.pid,
                        pid_names2.get(proc.pid, ""),
                        f.path,
                        f.fd,
                    ))
            except (psutil.NoSuchProcess, psutil.AccessDenied,
                    psutil.ZombieProcess):
                pass

    # ── cron_jobs ─────────────────────────────────────────────
    _exec(cur, "CREATE TABLE cron_jobs (source TEXT, entry TEXT)")
    _cron_dirs = [
        "/etc/crontab",
        "/etc/cron.d",
        "/etc/cron.daily",
        "/etc/cron.hourly",
        "/etc/cron.weekly",
        "/etc/cron.monthly",
        os.path.expanduser("~/.crontab"),
        "/var/spool/cron/crontabs",
    ]
    for cp in _cron_dirs:
        if os.path.isfile(cp):
            try:
                with open(cp, errors="ignore") as fh:
                    for line in fh:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            _exec(cur, "INSERT INTO cron_jobs VALUES (?,?)",
                                  (cp, line[:300]))
            except OSError:
                pass
        elif os.path.isdir(cp):
            try:
                for fn in sorted(os.listdir(cp)):
                    fp = os.path.join(cp, fn)
                    if os.path.isfile(fp):
                        try:
                            with open(fp, errors="ignore") as fh:
                                for line in fh:
                                    line = line.strip()
                                    if line and not line.startswith("#"):
                                        _exec(cur, "INSERT INTO cron_jobs VALUES (?,?)",
                                              (fp, line[:300]))
                        except OSError:
                            pass
            except OSError:
                pass

    # ── startup_items ─────────────────────────────────────────
    _exec(cur, "CREATE TABLE startup_items (source TEXT, name TEXT, command TEXT)")
    # systemd enabled units
    out = _run_cmd(["systemctl", "list-unit-files",
                    "--state=enabled", "--no-legend", "--type=service"])
    for line in out.splitlines():
        parts = line.split()
        if parts:
            _exec(cur, "INSERT INTO startup_items VALUES (?,?,?)",
                  ("systemd", parts[0], parts[1] if len(parts) > 1 else ""))
    # /etc/rc.local
    for rc in ("/etc/rc.local", "/etc/rc.d/rc.local"):
        if os.path.isfile(rc):
            try:
                with open(rc, errors="ignore") as fh:
                    for line in fh:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            _exec(cur, "INSERT INTO startup_items VALUES (?,?,?)",
                                  (rc, "", line[:300]))
            except OSError:
                pass
    # XDG autostart
    xdg_dir = os.path.expanduser("~/.config/autostart")
    if os.path.isdir(xdg_dir):
        for fn in os.listdir(xdg_dir):
            if fn.endswith(".desktop"):
                _exec(cur, "INSERT INTO startup_items VALUES (?,?,?)",
                      (xdg_dir, fn, ""))

    # ── loaded_modules ────────────────────────────────────────
    _exec(cur, "CREATE TABLE loaded_modules (name TEXT, size INTEGER, used_by TEXT)")
    out = _run_cmd(["lsmod"])
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            _exec(cur, "INSERT INTO loaded_modules VALUES (?,?,?)", (
                parts[0],
                int(parts[1]) if parts[1].isdigit() else 0,
                parts[3] if len(parts) > 3 else "",
            ))

    # ── arp_cache ─────────────────────────────────────────────
    _exec(cur, "CREATE TABLE arp_cache (ip TEXT, mac TEXT, iface TEXT)")
    out = _run_cmd(["arp", "-n"])
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 3 and parts[1] not in ("(incomplete)", "Type"):
            _exec(cur, "INSERT INTO arp_cache VALUES (?,?,?)", (
                parts[0],
                parts[2] if len(parts) > 2 else "",
                parts[-1] if len(parts) > 3 else "",
            ))

    # ── dns_resolvers ─────────────────────────────────────────
    _exec(cur, "CREATE TABLE dns_resolvers (nameserver TEXT, source TEXT)")
    resolv = Path("/etc/resolv.conf")
    if resolv.exists():
        try:
            for line in resolv.read_text(errors="ignore").splitlines():
                line = line.strip()
                if line.startswith("nameserver"):
                    parts = line.split()
                    if len(parts) >= 2:
                        _exec(cur, "INSERT INTO dns_resolvers VALUES (?,?)",
                              (parts[1], "/etc/resolv.conf"))
        except OSError:
            pass
    # systemd-resolved
    out = _run_cmd(["resolvectl", "status"])
    for line in out.splitlines():
        if "DNS Servers" in line:
            ips = line.split(":", 1)[-1].strip().split()
            for ip in ips:
                _exec(cur, "INSERT INTO dns_resolvers VALUES (?,?)",
                      (ip, "systemd-resolved"))

    # ── sudoers ───────────────────────────────────────────────
    _exec(cur, "CREATE TABLE sudoers (source TEXT, entry TEXT)")
    sudoers_paths = ["/etc/sudoers"]
    sudoers_d = "/etc/sudoers.d"
    if os.path.isdir(sudoers_d):
        sudoers_paths += [
            os.path.join(sudoers_d, f)
            for f in sorted(os.listdir(sudoers_d))
            if os.path.isfile(os.path.join(sudoers_d, f))
        ]
    for sp in sudoers_paths:
        try:
            with open(sp, errors="ignore") as fh:
                for line in fh:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        _exec(cur, "INSERT INTO sudoers VALUES (?,?)",
                              (sp, line[:300]))
        except (OSError, PermissionError):
            pass

    conn.commit()
