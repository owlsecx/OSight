from __future__ import annotations

from typing import List, Tuple

EXAMPLES: List[Tuple[str, str]] = [
    ("System Overview",
     "SELECT hostname, os_name, kernel, uptime_sec, cpu_count, ram_mb, current_user "
     "FROM system_info;"),

    ("All Running Processes (top memory)",
     "SELECT pid, ppid, name, username, status, mem_mb, num_threads "
     "FROM processes ORDER BY mem_mb DESC LIMIT 25;"),

    ("Suspicious Processes",
     "SELECT pid, name, cmdline, username, path FROM processes "
     "WHERE cmdline LIKE '%-enc%' OR cmdline LIKE '%base64%' "
     "OR cmdline LIKE '%/dev/tcp%' OR cmdline LIKE '%wget%' "
     "OR cmdline LIKE '%curl %' OR name LIKE '%powershell%' "
     "OR cmdline LIKE '%ncat%' OR cmdline LIKE '%socat%';"),

    ("Processes Without Executable Path",
     "SELECT pid, name, cmdline, username "
     "FROM processes WHERE path = '' AND pid != 2 AND ppid != 2;"),

    ("Listening Ports",
     "SELECT port, protocol, address, process_name, pid, process_path "
     "FROM listening_ports ORDER BY port;"),

    ("High-Risk / C2 Ports Open",
     "SELECT port, process_name, pid FROM listening_ports "
     "WHERE port IN (4444,5555,6666,1337,31337,9001,9002,8888,2222,1234);"),

    ("Active Outbound Connections",
     "SELECT pid, process_name, local_ip, local_port, "
     "remote_ip, remote_port, status "
     "FROM connections ORDER BY remote_ip;"),

    ("Logged-In Users",
     "SELECT username, terminal, host, started, pid FROM users;"),

    ("Network Interfaces (active)",
     "SELECT name, ip, ip6, mac, is_up, speed_mbps, "
     "bytes_sent, bytes_recv "
     "FROM network_interfaces WHERE ip != '' OR is_up = 1;"),

    ("Sensitive Environment Variables",
     "SELECT name, value FROM env_vars "
     "WHERE name LIKE '%PATH%' OR name LIKE '%TOKEN%' "
     "OR name LIKE '%SECRET%' OR name LIKE '%KEY%' "
     "OR name LIKE '%PASS%' OR name LIKE '%AWS%' "
     "OR name LIKE '%API%';"),

    ("Cron Jobs",
     "SELECT source, entry FROM cron_jobs ORDER BY source;"),

    ("Startup Items (systemd + rc.local)",
     "SELECT source, name, command FROM startup_items ORDER BY source;"),

    ("Loaded Kernel Modules (largest)",
     "SELECT name, size, used_by FROM loaded_modules ORDER BY size DESC LIMIT 30;"),

    ("Suspicious Open Files (/tmp, /dev, /run)",
     "SELECT pid, process_name, path FROM open_files "
     "WHERE path LIKE '/tmp/%' OR path LIKE '/dev/%' "
     "OR path LIKE '/run/%' OR path LIKE '/proc/%' "
     "ORDER BY pid;"),

    ("ARP Cache",
     "SELECT ip, mac, iface FROM arp_cache ORDER BY ip;"),

    ("DNS Resolvers",
     "SELECT nameserver, source FROM dns_resolvers;"),

    ("Sudoers Entries",
     "SELECT source, entry FROM sudoers;"),

    ("Top Memory Consumers",
     "SELECT pid, name, username, mem_mb, num_threads "
     "FROM processes ORDER BY mem_mb DESC LIMIT 10;"),

    ("Available Tables",
     "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"),

    ("Processes Spawned by Root",
     "SELECT pid, name, cmdline, path FROM processes "
     "WHERE username = 'root' ORDER BY pid;"),
]
