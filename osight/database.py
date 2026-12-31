from __future__ import annotations

import getpass
import os
import platform
import socket
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .cmd import _output_of, _own_env, _start_cmds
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
        NOTES.clear()
        _build_tables(_DB_CONN)
        _DB_BUILT = True
    return _DB_CONN


def _close_conn() -> None:
    """Forget the collected data; the next query collects again."""
    global _DB_CONN, _DB_BUILT
    if _DB_CONN is not None:
        _DB_CONN.close()
    _DB_CONN, _DB_BUILT = None, False


# What this user may not read: an empty table must not look like "nothing there".
NOTES: List[str] = []


def _note(text: str) -> None:
    if text not in NOTES:
        NOTES.append(text)


def _read_lines(path: str) -> List[str]:
    """Lines of a configuration file without comments and empty lines."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return [s for s in (line.strip() for line in fh) if s and not s.startswith("#")]
    except FileNotFoundError:
        return []
    except OSError as exc:
        _note(f"{path}: {exc.strerror or exc}")
        return []


def _files_in(folder: str) -> List[str]:
    try:
        return [p for p in (os.path.join(folder, n) for n in sorted(os.listdir(folder))) if os.path.isfile(p)]
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError as exc:
        _note(f"{folder}: {exc.strerror or exc}")
        return []


def _user() -> str:
    try:
        return getpass.getuser()
    except (KeyError, OSError):                 # a user without an entry in passwd
        return str(os.getuid())


def _exec(cursor: sqlite3.Cursor, sql: str,
          params: tuple = ()) -> None:
    """Execute silently; log warnings only at DEBUG level."""
    try:
        cursor.execute(sql, params)
    except sqlite3.Error as exc:
        logger.debug("SQL exec error: %s | sql=%s", exc, sql[:80])


_COMMANDS = [
    ["crontab", "-l"], ["ip", "-6", "neigh"],
]


def _build_tables(conn: sqlite3.Connection) -> None:
    """Populate all virtual tables with live endpoint data."""
    cur = conn.cursor()
    # resolvectl waits for seconds when systemd-resolved does not run
    resolved = os.path.isdir("/run/systemd/resolve")
    _start_cmds(_COMMANDS + ([["resolvectl", "status"]] if resolved else []))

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
            _user(),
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
        # the first reading of cpu_percent is always 0: measure a moment
        for proc in psutil.process_iter(["cpu_percent"]):
            pass
        time.sleep(0.3)
        hidden = 0
        for proc in psutil.process_iter(attrs):
            try:
                i   = proc.info
                if i.get("exe") is None:        # not ours: the path may not be read
                    i["exe"] = "(not readable)"
                    hidden += 1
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
                    cmd,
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
        if hidden:
            _note(f"program path of {hidden} processes of other users")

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
            _user(), "", "local",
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
                udp = c.type == socket.SOCK_DGRAM
                if c.status == psutil.CONN_LISTEN or udp and not c.raddr:
                    if c.pid is None:
                        _note("owner of some ports and connections (sockets of other users)")
                    name, path = pid_info.get(c.pid or 0, ("unknown", ""))
                    _exec(cur, "INSERT INTO listening_ports VALUES (?,?,?,?,?,?)", (
                        c.pid or 0,
                        c.laddr.port,
                        "udp" if udp else "tcp",
                        c.laddr.ip,
                        name,
                        path,
                    ))
        except (psutil.Error, OSError) as exc:
            _note(f"network connections: {exc}")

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
                        "udp" if c.type == socket.SOCK_DGRAM else "tcp",
                    ))
        except (psutil.Error, OSError) as exc:
            _note(f"network connections: {exc}")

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
    for k, v in _own_env().items():
        _exec(cur, "INSERT INTO env_vars VALUES (?,?)", (k, v))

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
                for f in proc.open_files():
                    _exec(cur, "INSERT INTO open_files VALUES (?,?,?,?)", (
                        proc.pid,
                        pid_names2.get(proc.pid, ""),
                        f.path,
                        f.fd,
                    ))
            except psutil.AccessDenied:
                _note("open files of processes of other users")
            except (psutil.NoSuchProcess, psutil.ZombieProcess):
                pass

    # ── cron_jobs ─────────────────────────────────────────────
    _exec(cur, "CREATE TABLE cron_jobs (source TEXT, entry TEXT)")
    _cron_dirs = [
        "/etc/crontab",
        "/etc/anacrontab",
        "/etc/cron.d",
        "/etc/cron.daily",
        "/etc/cron.hourly",
        "/etc/cron.weekly",
        "/etc/cron.monthly",
        "/var/spool/cron/crontabs",
    ]
    for cp in _cron_dirs:
        for fp in _files_in(cp) if os.path.isdir(cp) else [cp]:
            for line in _read_lines(fp):
                _exec(cur, "INSERT INTO cron_jobs VALUES (?,?)", (fp, line))
    for line in _output_of(["crontab", "-l"]).splitlines():       # the own one can be read this way
        if line.strip() and not line.strip().startswith("#"):
            _exec(cur, "INSERT INTO cron_jobs VALUES (?,?)", (f"crontab of {_user()}", line.strip()))

    # ── startup_items ─────────────────────────────────────────
    _exec(cur, "CREATE TABLE startup_items (source TEXT, name TEXT, command TEXT)")
    # systemd enabled units
    # an enabled service is a link below /etc/systemd (asking systemctl takes seconds)
    seen = set()
    for unit in sorted(Path("/etc/systemd/system").glob("*.*/*.service")):
        if unit.is_symlink() and unit.parent.suffix in (".wants", ".requires", ".upholds") and unit.name not in seen:
            seen.add(unit.name)
            lines = _read_lines(str(unit))
            command = next((s[10:].strip() for s in lines if s.startswith("ExecStart=")), "")
            _exec(cur, "INSERT INTO startup_items VALUES (?,?,?)",
                  ("systemd", unit.name, command if lines else "(unit file is missing)"))
    for rc in ("/etc/rc.local", "/etc/rc.d/rc.local"):
        for line in _read_lines(rc):
            _exec(cur, "INSERT INTO startup_items VALUES (?,?,?)", (rc, "", line))
    # XDG autostart, of the system and of this user
    for xdg_dir in ("/etc/xdg/autostart", os.path.expanduser("~/.config/autostart")):
        for fp in _files_in(xdg_dir):
            if fp.endswith(".desktop"):
                command = next((s[5:].strip() for s in _read_lines(fp) if s.startswith("Exec=")), "")
                _exec(cur, "INSERT INTO startup_items VALUES (?,?,?)", (xdg_dir, os.path.basename(fp), command))

    # ── loaded_modules ────────────────────────────────────────
    _exec(cur, "CREATE TABLE loaded_modules (name TEXT, size INTEGER, used_by TEXT)")
    for line in _read_lines("/proc/modules"):
        parts = line.split()
        if len(parts) >= 4:
            _exec(cur, "INSERT INTO loaded_modules VALUES (?,?,?)", (
                parts[0], int(parts[1]), parts[3].strip(",-")))

    # ── arp_cache ─────────────────────────────────────────────
    _exec(cur, "CREATE TABLE arp_cache (ip TEXT, mac TEXT, iface TEXT)")
    for line in _read_lines("/proc/net/arp")[1:]:
        parts = line.split()
        if len(parts) >= 6 and parts[3] != "00:00:00:00:00:00":     # that is an address without an answer
            _exec(cur, "INSERT INTO arp_cache VALUES (?,?,?)", (parts[0], parts[3], parts[5]))
    for line in _output_of(["ip", "-6", "neigh"]).splitlines():
        parts = line.split()
        if "lladdr" in parts and "dev" in parts:
            _exec(cur, "INSERT INTO arp_cache VALUES (?,?,?)", (
                parts[0], parts[parts.index("lladdr") + 1], parts[parts.index("dev") + 1]))

    # ── dns_resolvers ─────────────────────────────────────────
    _exec(cur, "CREATE TABLE dns_resolvers (nameserver TEXT, source TEXT)")
    for line in _read_lines("/etc/resolv.conf"):
        parts = line.split()
        if parts[0] == "nameserver" and len(parts) >= 2:
            _exec(cur, "INSERT INTO dns_resolvers VALUES (?,?)", (parts[1], "/etc/resolv.conf"))
    # systemd-resolved
    out = _output_of(["resolvectl", "status"]) if resolved else ""
    for line in out.splitlines():
        if "DNS Servers" in line:
            ips = line.split(":", 1)[-1].strip().split()
            for ip in ips:
                _exec(cur, "INSERT INTO dns_resolvers VALUES (?,?)",
                      (ip, "systemd-resolved"))

    # ── sudoers ───────────────────────────────────────────────
    _exec(cur, "CREATE TABLE sudoers (source TEXT, entry TEXT)")
    for sp in ["/etc/sudoers", *_files_in("/etc/sudoers.d")]:
        for line in _read_lines(sp):
            _exec(cur, "INSERT INTO sudoers VALUES (?,?)", (sp, line))

    conn.commit()
