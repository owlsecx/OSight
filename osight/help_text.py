from __future__ import annotations

from .banner import banner
from .colours import C, color
from .ui import pause

def show_help() -> None:
    banner()
    print(color("""
  ╔══════════════════════════════════════════════════════════╗
  ║                   OSight — HELP                          ║
  ╠══════════════════════════════════════════════════════════╣
  ║                                                          ║
  ║  ┌─ PURPOSE                                              ║
  ║  │  OSight loads live endpoint data into an in-memory   ║
  ║  │  SQLite database and lets you query it with SQL.     ║
  ║  │  Authorised purple team and forensics use only.      ║
  ║                                                          ║
  ║  ┌─ AVAILABLE TABLES                                     ║
  ║  │  system_info         OS, hostname, RAM, uptime        ║
  ║  │  processes           PID, name, cmdline, memory       ║
  ║  │  users               logged-in users                  ║
  ║  │  listening_ports     TCP ports + owning process       ║
  ║  │  connections         all active network connections   ║
  ║  │  network_interfaces  IP, MAC, bytes sent/recv         ║
  ║  │  env_vars            environment variables            ║
  ║  │  open_files          files opened by processes        ║
  ║  │  cron_jobs           cron entries from /etc/cron.*   ║
  ║  │  startup_items       systemd units, rc.local, XDG    ║
  ║  │  loaded_modules      kernel modules (lsmod)           ║
  ║  │  arp_cache           ARP table entries                ║
  ║  │  dns_resolvers       /etc/resolv.conf + systemd-res  ║
  ║  │  sudoers             /etc/sudoers entries             ║
  ║                                                          ║
  ║  ┌─ SHELL COMMANDS                                       ║
  ║  │  .tables             list all tables with row count  ║
  ║  │  .schema <table>     show table columns & types      ║
  ║  │  .save [txt|json]    save last result                 ║
  ║  │  .hist               show recent queries              ║
  ║  │  .clear              clear screen                     ║
  ║  │  .exit / .quit       return to menu                   ║
  ║                                                          ║
  ║  ┌─ REQUIREMENTS                                         ║
  ║  │  pip install psutil                                   ║
  ║                                                          ║
  ║  ┌─ OUTPUT                                               ║
  ║  │  Reports : osight_reports/                            ║
  ║  │  History : osight_history.json                        ║
  ║                                                          ║
  ╚══════════════════════════════════════════════════════════╝
""", C.CYAN))
    pause()
