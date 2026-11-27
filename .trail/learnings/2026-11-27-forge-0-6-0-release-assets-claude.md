---
title: Forge 0.6.0 release assets
author: Claude
date: 2026-11-27
branch: main
cost: { minutes: 282, tokens: 17781390 }
id: l-774e885e
scope: repo
status: active
src: agent
touches:
  - BACKLOG.md
  - CLAUDE.md
  - SNAPSHOT.md
  - THIRD_PARTY_NOTICES.md
  - nas-lz4/README.md
  - nas-lz4/install-forge.py
  - nas-lz4/ps5lz4.py
  - nas-lz4/ui.html
  - tests/nas/test_forge.py
  - tools/quer3q_update.py
---

Decided: from Forge v0.6.0 the release ships a bare static CLI per arch (ps5-dump-forge-cli-<v>-linux-<arch>), no tarball; install-forge.py downloads and SHA-checks it directly, and tools/quer3q_update.py uses that name and also moves FORGE_PS5_VERSION/SHA256 in ps5lz4.py from SHA256SUMS. Forge 0.6.0 removed --lz4-runtime; forge_command must not pass it.
