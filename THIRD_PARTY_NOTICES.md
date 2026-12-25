# Third-party notices and credits

ps5lz4zstd builds on the projects below, each under its own terms.

- **[PS5 Dump Forge](https://github.com/quer3q/ps5-dump-forge)** and
  **[ampr-emu-ng](https://github.com/quer3q/ampr-emu-ng)** by quer3q
  (GPL-3.0-or-later), with fixes by James St-Pierre: the packer and the runtime.
  ampr-emu-ng is a hard fork of [ampr_emu](https://github.com/drakmor/ampr_emu)
  by Drakmor.
- **[pkg-sender](https://github.com/Loopayeh/pkg-sender)** (MIT): pkg-receiver,
  built here with the Glass theme in `pkg-receiver/`.
- **[PS5Upload installer](https://github.com/dviree/ps5uploadNAS/tree/a81ea28bba8ae354346b02b12a73417b07f1868a/payload/installer)**
  (GPL-3.0, from [phantomptr/ps5upload](https://github.com/phantomptr/ps5upload)): not in the image;
  the NAS downloads `ps5upload-installer.elf` 1.6.5 from that commit (SHA-256 checked) and sends it to
  the PS5's ELF loader. Its source is next to it at the same commit.
- **[PSBrew/MkPFS](https://github.com/PSBrew/MkPFS)**: reads exFAT and PFS images.
- **unrar** (RARLAB, freeware), **lz4** and **zstd** command-line tools in the image.
- **[ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus)** by Drakmor is
  what mounts the games on the PS5.

This repository began as a fork of theghostonline's PS5-LZ4-Compression
(GPL-3.0-or-later). Its engine, PS5 app, LZ4 packer, APR-EMU runtime and bundled
profiles were removed on 2026-11-10; the NAS app here remains under the GNU GPL
v3 or later (`LICENSE`).

## PS5 Dump Forge and ampr-emu-ng (NAS packing)

The NAS image includes the unmodified PS5 Dump Forge 0.6.4 CLI (GPL-3.0-or-later):
https://github.com/quer3q/ps5-dump-forge/tree/v0.6.4

Zstd and LZ4 NG use the ampr-emu-ng build described below. Forge also ships
an unmodified ampr-emu-ng 0.5.1 runtime, SHA-256
`7ca61afc444f0b44d2f005506dde16cb43e74dae4b1e045323b291b8db1c3d5d`,
which the NAS build replaces after packing with its pinned upstream build.

`nas-lz4/install-forge.py` pins the release archive hashes and runtime provenance.
The image includes Forge's license and dependency notices, NG's attribution, and
NG's corresponding source archive under `/opt/ps5lz4/licenses/ps5-dump-forge`.

### ampr-emu-ng runtime build

NG packing and repair use ampr-emu-ng commit
`97ccaf538ad44de5f70abe993f66d802aa90134d` (v0.5.3, including FPKG
games, writable /app0, split reads, save fixes, fd read thread priority, exact-size pack reads, and James St-Pierre's
low-descriptor, packed-fd slot, synthetic fd range and event ring fixes merged) from https://github.com/quer3q/ampr-emu-ng
(GPL-3.0-or-later). The build checks out exactly that commit; a source archive made
from it and the upstream LICENSE are included in the image under
`/opt/ps5lz4/licenses/ampr-emu-ng-97ccaf5/`.
The binary is built from this source, not downloaded as an unpinned branch asset.

Kernel AIO on packed files is part of that upstream commit; no patch is applied.
