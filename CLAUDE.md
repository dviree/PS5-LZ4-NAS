# Notes for Claude Code

## Memory files (read first, update last)

- **SNAPSHOT.md**: where the code stands (pieces, pipeline, key functions, state,
  pins). Read it at the start instead of scanning the repo.
- **BACKLOG.md**: bugs found, stubs, ideas, and the `>RESUME HERE` block for work
  that spans sessions. Start there; put new findings there, not only in chat.
- When a task is done (pushed and checked), update all three: CLAUDE.md (new
  standing rules), BACKLOG.md (resume point, done/open items), SNAPSHOT.md (what
  changed in the layout). Keep them short.

## Standing rules from the owner

- Chat in Swedish; product, UI, repo and docs text in English. Short answers.
- Push to `nas-build`, then `main`. No force-push without permission. Commit
  trailers as the session gives them; no model IDs in commits.
- No real game names in the repo (Title IDs only), no personal data.
- Never delete or overwrite original games; deletes only with
  `DELETE_ORIGINALS=yes`. Keep temporary data after a failed run.
- Don't change other Docker containers or NAS settings.
- Tell "verified on the NAS" apart from "playable on the PS5".
- Packs are made from the original (folder, .exfat or PS5 game .pkg, from the
  PS5 library or the package folder) → Zstd. An
  LZ4 copy may be the source only when its original is not in the library
  (owner, 2026-11-13): Forge unpacks it in memory; the LZ4 copy stays.
- New packs are Zstd only, packed by PS5 Dump Forge for ampr-emu-ng (owner,
  2026-11-13; replaces "LZ4 NG or Zstd"). No LZ4 or LZ4 NG option anywhere;
  existing LZ4 copies stay and are listed (runtime upgrade only by hand).
- Nothing from theghostonline in the repo or image (owner, 2026-11-10): no
  engine, PS5 app, `ampr_pack`, APR-EMU file, profiles or loose-file rules, sync. Only
  quer3q's Forge and ampr-emu-ng. Don't bring any of it back.
- Follow only quer3q's repos (ampr-emu-ng main, ps5-dump-forge releases), not
  James St-Pierre's or other forks (owner, 2026-11-13); fixes come in when quer3q
  merges them. quer3q's code only after review and the owner's OK. Don't route around proxy 403s.
- After a feature, give the update command:
  `cd /volume2/docker/ps5-lz4 && ./lz4-ps5.sh update --force`
  (after the `Build NAS image` run on `nas-build` is green).
- `update` does not touch packed copies (owner, 2026-11-27): they keep the ampr-emu-ng
  they were packed with; `./lz4-ps5.sh apr --fix` upgrades them only when run by hand.
- Older NAS installs must first replace their local `lz4-ps5.sh` with this repo's
  wrapper; its update migrates the Zstd mount and exports `COMPOSE_FILE`.
- A report for one codec must not make a fresh pack of the other codec count
  as done; select the requested codec before checking queue results.
- No theghostonline community reports in the page (no tab, counts or share
  links). Game reports come from and go to quer3q/ampr-emu-ng (Zstd, LZ4 NG).
- No TOML profiles (owner, 2026-11-10): no chooser, editor, upload or switch;
  Forge's own packing rules decide every pack.
- Save backups go to the games share's `ps5-saves` (`SAVES_DIR`, mounted at `/saves`;
  owner, 2026-12-04); older ones in `state/saves` stay listed and restorable.
- Packing uses every CPU core, at nice 19; all game data
  (library, work, copies) stays on volume1, the app and state on volume2.
- Show mockups/screenshots before building larger UI changes when asked.

## Current upstream integration

- The "Follow quer3q" workflow runs by hand only (owner, 2026-11-24); no schedule.
  Don't turn the schedule back on without the owner's OK.

- ampr-emu-ng is pinned to upstream main `97ccaf5` (v0.5.3: failed software reads named in the trace, indexed loose files stay read-only on a read-only /app0; v0.5.2, after v0.5.1: 12 fds in a title without
  packs, open retried on EMFILE; v0.5.1: lane EOP overlap back,
  8-thread pread pool, loose save icon from disk, directory listing on EINVAL; after v0.5.0: errno fix, save icon as
  bytes; v0.5.0: ENOENT for missing loose files, full getdents; index hash fix, 4.xx-backport
  saves, 150.89 MiB PRX, load-time stack overflow fix, bigger cache, save-mount fixes; compiled index view, v0.4.0 save-thread stack overflow fixed, save/equeue fixes, fds under 1024), including the fd read priority fix from PR #51 (issue #37). Forge is v0.6.4 (v0.6.4: --restore-metadata from a file, versionFileUri kept, games with many empty files; v0.6.3: PlayGo stub kept in packages, DLC manifest from the version XML, root launcher kept out of packs; v0.6.2: Workbench, applying patches, PlayGo chunks, `--kraken` default smallest; v0.6.1: DLC packages, installed games as a source, ffpfsc from other tools; bare static CLI asset, no tarball; `--lz4-runtime` is gone).
- The Remote tab can install/start the checksum-verified Forge PS5 ELF; its
  bundled runtime is separate from the newer runtime installed by NAS packing.

## Mandatory Trail-Code workflow

Always use [Trail-Code](https://github.com/trailhq/Trail-Code) as the primary codebase
navigation and context system.

At the start of every session, check `command -v trail`. If it is missing, install it with
`npm install -g @trailhq/trail-code` (cloud sessions: it belongs in the environment's setup
script), then run `trail build` if `graft/` is missing.

Use Trail-Code only for finding code: `trail ask`, `trail grep`, `trail callers`,
`trail skeleton` and `trail map`, never grep, rg, find, sed or reading whole files to
search. Read only the line ranges Trail points to (to edit them), and test with the repo's
own tools. Trail indexes code only (.py, .c/.h, .js/.jsx), not ui.html, Dockerfile,
shell scripts, workflows or Markdown: for those, say in the reply that Trail can't search
them before reading them, and read only the file that needs the change.

Before implementing changes:
- Consult Trail's code map (`trail ask`, `trail map`, `trail skeleton`, `trail grep`) and the
  relevant learnings in `.trail/`.
- Identify affected functions, callers and dependencies (`trail callers <symbol> -d N`).
- Check existing architectural decisions (learnings marked Decided / Tried and ruled out).

After modifying code:
- Review the impact radius (`trail blast --base origin/main`).
- Run `trail check` when applicable.
- Preserve and update relevant project learnings (`trail note --title "<about>"`).

Keep Trail's "[trail] tokens saved" lines in the output (don't filter them away) and end
every reply that used Trail with "🌱 trail saved ~N tokens this turn", N summed from them.

If Trail-Code is unavailable, report that explicitly. Do not claim Trail checks were
performed unless they actually ran.

Privacy: run Trail with `DO_NOT_TRACK=1`, and never with the look-back over past sessions
(`TRAIL_NO_LOOK_BACK=1`): they hold personal data that must not reach the repo. A learning
never names a real game (Title IDs only), a person, a user name or a LAN address.
