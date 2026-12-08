---
title: PS5 update and DLC uninstall
author: Claude
date: 2026-12-08
branch: main
cost: { minutes: 1, tokens: 1051 }
id: l-80703a5b
scope: repo
status: active
src: agent
---

Decided: the Uninstall tab goes through pkg-receiver (Glass build 10), never by deleting /user/patch or /user/addcont over FTP (the PS5 would keep the registration). The AppInstUtil names are not documented: uninstall-patch tries sceAppInstUtilAppUnInstallPat then sceAppInstUtilAppUnInstallPatch with (tid); uninstall-addcont calls sceAppInstUtilAppUnInstallAddcont(tid, label). Each answer carries fn and rc. Not yet confirmed on a PS5: check this before trusting it. Routes /api/uninstall-patch and /api/uninstall-addcont must come before /api/uninstall in glass.py (prefix match).
