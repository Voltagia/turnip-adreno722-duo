# Turnip Duo

A Turnip (Mesa) Vulkan driver for the **Retroid Pocket Duo** (Qualcomm Dragonwing Q-7790, Adreno 722), made for
[Peanuts Native DUO](https://github.com/Voltagia/pn-DUO).

> [!NOTE]
> An unofficial, experimental build of Mesa. Report problems in this repository's
> [Issues](https://github.com/Voltagia/turnip-adreno722-duo/issues), not to Mesa or to the authors of the patches it uses.

## Which file to download

Get the newest release from [Releases](https://github.com/Voltagia/turnip-adreno722-duo/releases). Releases are numbered
`<base>.<n>`: the patch set they are built on, then this fork's own build of it. So 7.45.1 is the first build on
okkyun7-cmd's v7.45, and 5.1.2 the second on vauzi's v5.1.

| File | What it is |
|---|---|
| `Turnip-Duo-v7.45.1-cool-vz.zip` | **Recommended.** okkyun7-cmd's v7.45 patch set without GPU clock forcing, plus three patches from Vauzi-17/710. Renders in system memory. |
| `Turnip-Duo-v5.1.2-cool-fix.zip` | The older line, on vauzi's v5.1 patch set. Keep it as a fallback if a game looks wrong on 7.45.1. |

Pre-releases are test builds (other variants, diagnostics). Use them only when asked to test one.

If a game looks wrong, open an issue saying which game and which file.

## Install it in Peanuts Native DUO

1. Download the zip and keep it as it is: don't unzip it.
2. In Peanuts Native DUO, open **GPU driver**: in Settings for every game, or in a game's own settings for that game alone.
3. Tap **Install…** › **Pick a zip…** and choose the file.
4. Pick the driver from the list, then start the game.

It is an AdrenoTools package (with `meta.json`), so apps that take AdrenoTools drivers, such as Eden, install it the same
way from their GPU driver manager.

## What "cool" means

okkyun's own builds turn the GPU's power management off while a game runs, so the GPU stays at its top clock. The `cool`
builds leave the clock to the system: the GPU clocks down when a frame leaves it idle, which matters most with a
frame-rate cap. They also turn the texture unit's UBWC hint off, as Qualcomm's own A722 driver does.

## Settings worth knowing

Set these in a game's **Extra environment** in Peanuts Native DUO:

- `TU_LRZ_PRESERVE_FS_SIDEEFFECTS=0`: turns off one of the Vauzi patches (early depth rejection kept after shaders with
  side effects). Try it if geometry goes missing.
- `TU_IR3_SCHED_LOWER_LIVE=0`: turns off the Vauzi shader-scheduling patch. Clear the game's shader cache after changing
  it.
- `TU_DUO_FLUSHALL=1`: for decals drawn as 16-pixel blocks. It costs GPU time, so only for the game that needs it.
- `TU_Z_LODBIAS=<n>`: texture level-of-detail bias in 1/100 steps (default 45).
- **Don't** set `TU_DEBUG=sysmem`. On the Duo it corrupts the screen's buffers (purple or black vertical lines, GPU
  hangs). The driver already renders in system memory through its own path.

## What's in it

* **Mesa** pinned to [`74920caa`](https://gitlab.freedesktop.org/mesa/mesa/-/commit/74920caaa0bed55313e7af00036c61515621913b)
  (27.0.0-devel), with upstream fixes backported. Releases don't follow Mesa's main branch.
* **okkyun7-cmd's patch set** in `patches/`, from [okkyun7-cmd/turnip-adreno722-duo](https://github.com/okkyun7-cmd/turnip-adreno722-duo)
  v7.45:
  * the A722's hardware values (2 CCUs, highest bank bit 15, 32 KiB compute shared memory) and Qualcomm's A722 register values;
  * upstream Mesa and ARMSX2 backports;
  * rendering fixes found on the Duo;
  * the Turnip-Z parts that stay;
  * a PGO profile trained on the Duo.
  `patches/README.md` lists every patch.
* **Variants** in `patches/variants/`: a folder per build. `cool-vz` is `cool-fix` (patch 17's clock forcing skipped,
  `90-fd722-tp-ubwc-hint-off.py`) plus `91`–`93` from Vauzi-17/710. Each folder's `DESCRIPTION` says what it changes.

Each release's notes list the exact patches it applied, the Mesa commit, and the zip's SHA-256.

## Branches

- `duo-cool-742`: the 7.4x line, on okkyun7-cmd's patch set. The newest releases are built from it.
- `duo-cool`: the 5.1.x line, on vauzi's patch set.

## Building

Actions › **Turnip Duo release build** › Run workflow (`.github/workflows/turnip_builder.yml`), on the branch of the line
you want. Set the release `version`, the `variants` to build (for example `cool-vz`) and, optionally, `changes` for the
release notes, separated by `;`. `prerelease` marks a test build. The notes are written by `release_notes.py`, which also
reads `release_notes/v<version>.md` when it exists.

## Credits

- [Mesa](https://gitlab.freedesktop.org/mesa/mesa) and its Turnip / freedreno developers
- okkyun7-cmd ([turnip-adreno722-duo](https://github.com/okkyun7-cmd/turnip-adreno722-duo)) for the 7.x patch set
- vauzi ([Vauzi-17/710](https://github.com/Vauzi-17/710)) for the 5.1 patch set, the A722 register work and patches 91–93
- sherft2607 ([turnip-adreno722-duo](https://github.com/sherft2607/turnip-adreno722-duo)), the Duo driver this repository
  is forked from
- ARMSX2's Turnip work, Turnip-Z and WN-Turnip, whose patches are part of these sets

Mesa is under the MIT license. The patches keep their authors' licenses.
