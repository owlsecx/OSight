<h1 align="center">🦉 OSight</h1>

<p align="center"><b>Endpoint Visibility & SQL Query Engine</b><br/>
query live endpoint data with SQL · processes · ports · users · files · network · offline self-test</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-OForensics-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Version-1.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center"><a href="https://owlsec.org"><b>owlsec.org</b></a></p>

---

> ⚠️ **AUTHORISED PURPLE TEAM USE ONLY.** Query only endpoints you own or are
> explicitly permitted to assess.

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
- **Read-only** — mutating SQL (`DROP`/`DELETE`/`UPDATE`/`ATTACH`/…) is blocked
- **Highlighting** — reverse-shell / C2 / encoder indicators flagged in red
- **Shell** — REPL with `.tables`, `.schema`, `.save`, `.hist`, `.clear`
- **Examples** — 20+ ready-made purple-team queries
- **Browser** — schema + data table browser
- **Snapshot** — dump all tables to disk (TXT per table + JSON index)
- **Export** — TXT / JSON reports, query history
- Offline sandbox **self-test** and `--list-tables`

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
OSight --snapshot                # full snapshot to disk
OSight --list-tables             # list collected tables
OSight --self-test               # offline sandboxed self-test
OSight --no-color                # disable ANSI color
OSight --version
```

## 🗂️ Project layout

A Python package (`osight/`): `logging_setup`, `colours`, `ui`, `deps`,
`constants`, `history`, `cmd`, `database`, `query`, `display`, `save`, `banner`,
`examples`, `actions`, `help_text`, `menu`, `self_test`, `cli` and
`entry_point`.

## 📦 Part of OwlSec Toolkit

275+ original security and privacy tools — [owlsec.org](https://owlsec.org).

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC — [GNU GPL-3.0](LICENSE).
