<h1 align="center">🦉 OSight</h1>

<p align="center"><b>Endpoint Visibility & SQL Query Engine</b><br/>
query live endpoint data with SQL · processes · ports · users · files · network · offline self-test</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-OForensics-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000" alt="OwlSec Toolkit"/>
  <img src="https://img.shields.io/badge/Version-2.0.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/OSight/releases/tag/v2.0.0"><b>⬇️ Download v2.0.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED PURPLE TEAM USE ONLY.** Query only endpoints you own or are
> explicitly permitted to assess.

> ⚠️ **AUTHORISED USE ONLY** — Use only on systems and data you own or have
> explicit written permission to assess. Unauthorised use is illegal.

## 📌 Overview

OSight collects live endpoint intelligence into an **in-memory SQLite database**
and lets you **query it with SQL**. It exposes 14 virtual tables — `system_info`,
`processes`, `users`, `listening_ports`, `connections`, `network_interfaces`,
`env_vars`, `open_files`, `cron_jobs`, `startup_items`, `loaded_modules`,
`arp_cache`, `dns_resolvers` and `sudoers` — and ships an interactive SQL shell,
20+ ready-made purple-team example queries, a schema-aware table browser, query
history and a full on-disk snapshot export. Mutating SQL is blocked; results
highlight high-risk indicators (reverse shells, C2 ports, suspicious cmdlines).

## 💭 Why I built this

During an incident or a purple-team exercise you want to *ask questions* of a
host — which processes have no executable path, what's listening on odd ports,
which cron jobs look wrong — without memorising a dozen different commands and
their flags. SQL is the natural query language for that, so I built an engine
that snapshots the endpoint into tables and lets me `SELECT` across them, with
an offline sandbox self-test so it can be trusted before it ever touches a
live box.

## ✨ Features

- **SQL over the endpoint** — 14 live virtual tables in an in-memory SQLite DB
- **Read-only** — SQLite itself refuses every statement that changes data or writes a file
- **Honest gaps** — what this user may not read is listed, not shown as an empty table
- **Highlighting** — reverse-shell / C2 / encoder indicators flagged in red
- **Shell** — REPL with `.tables`, `.schema`, `.save`, `.hist`, `.clear`
- **Examples** — 20+ ready-made purple-team queries
- **Browser** — schema + data table browser
- **Snapshot** — dump all tables to disk (TXT per table, JSON index, one self-contained HTML page)
- **Export** — TXT / JSON / HTML reports, query history
- Offline sandbox **self-test** and `--list-tables`

## ⚙️ Requirements

- **OS:** Linux (Debian / Owl OS / Ubuntu / Kali / Arch)
- **Python:** 3.8+
- **Python packages:** `psutil`

## 📥 Install

```bash
git clone https://github.com/owlsecx/OSight.git
cd OSight
pip install .           # installs the `OSight` command (+ psutil)
# or: python3 -m osight
```

`psutil` powers process / port / connection / interface collection; without it
OSight still runs, but those tables are empty.

## 🚀 Usage

```bash
OSight                           # interactive console
OSight -q "SELECT * FROM listening_ports"   # single query and exit
OSight -q "SELECT * FROM processes" --save procs.html   # one self-contained page
OSight --snapshot                # full snapshot to disk
OSight --list-tables             # list collected tables
OSight --self-test               # offline sandboxed self-test
OSight --no-color                # disable ANSI color
OSight --version
```

## 🗂️ Project layout

A Python package (`osight/`): `logging_setup`, `colours`, `ui`, `deps`,
`constants`, `history`, `cmd`, `database`, `query`, `display`, `save`, `page`,
`htmlkit`, `interrupt`, `banner`,
`examples`, `actions`, `help_text`, `menu`, `self_test`, `cli` and
`entry_point`.

---

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/OSight/issues). Pull requests are welcome.

---

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

🔗 [owlsec.org](https://owlsec.org)

---

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC

Released under the [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
