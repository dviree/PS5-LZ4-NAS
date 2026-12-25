---
title: PS5Upload installer for PKG installs
author: Claude
date: 2026-12-25
branch: main
cost: { minutes: 21, tokens: 1203822 }
id: l-76beb9c7
scope: repo
status: active
src: agent
touches:
  - BACKLOG.md
  - CLAUDE.md
  - SNAPSHOT.md
  - THIRD_PARTY_NOTICES.md
  - nas-lz4/Dockerfile
  - nas-lz4/README.md
  - nas-lz4/install-forge.py
  - nas-lz4/ps5lz4.py
  - nas-lz4/ui.html
  - tests/nas/test_installer.py
---

Decided: PKG installs go to the PS5Upload installer daemon (port 9115, JSON lines) from dviree/ps5uploadNAS, pinned by commit and SHA-256 of the checked-in payload/installer ELF, sent to the ELF loader on demand; mode auto falls back to pkg-receiver, mode is kept in state/engine/installer-mode.json. Requests go out as plain UTF-8 (the daemon rejects \u escapes), card_name under 128 bytes (longer is refused as a bad parameter), wait_s = 900 s + 20 s per GB (max ~4 h) because the install call answers only once the PS5 has taken the package. One install at a time through a queue thread; busy is retried.
Decided: smp() asks quer3q's Kraken Mount first, directly on port 8097 (POST /api/v1/<route>, answer {status, error}, HTTP 4xx on errors), and falls back to ShadowMountPlus through pkg-receiver's /api/smp relay; a Kraken miss is not retried for 60 s. Kraken Mount and ShadowMountPlus never run together. Kraken answers only version, games, games/info, scan, manual/add|remove, games/uninstall, games/fakelib (unknown route: 404 'unknown route'); its games rows use name (not title_name), no platform, source_type folder|pkg|installed. games/uninstall keeps the files and excludes the source.
