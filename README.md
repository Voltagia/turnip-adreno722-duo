# Turnip Duo

A Turnip (Mesa) Vulkan driver for the **Retroid Pocket Duo** (Qualcomm Dragonwing Q-7790, Adreno 722), made for
[Peanuts Native DUO](https://github.com/Voltagia/pn-DUO).

> [!NOTE]
> An unofficial, experimental build of Mesa. Report problems in this repository's
> [Issues](https://github.com/Voltagia/turnip-adreno722-duo/issues), not to Mesa or to the authors of the patches it uses.

## Which file to download

Get a zip from [Releases](https://github.com/Voltagia/turnip-adreno722-duo/releases). Each release has one variant:

| File | What it is |
|---|---|
| `Turnip-Duo-v<version>-cool-fix.zip` | **cool** plus two rendering fixes made after v5.1 (a cache flush before sysmem render passes, and Qualcomm's own texture-unit setting for the A722). The newest one. |
| `Turnip-Duo-v<version>-cool.zip` | The v5.1 patch set without GPU clock forcing: the GPU clocks down when a frame leaves it idle, so the Duo runs cooler, especially with a frame-rate cap. |

If a game looks wrong with one, try the other and open an issue saying which game and which file.

## Install it in Peanuts Native DUO

1. Download the zip and keep it as it is: don't unzip it.
2. In Peanuts Native DUO, open **GPU driver**: in Settings for every game, or in a game's own settings for that game alone.
3. Tap **Install…** › **Pick a zip…** and choose the file.
4. Pick the driver from the list, then start the game.

It is an AdrenoTools package (with `meta.json`), so apps that take AdrenoTools drivers, such as Eden, install it the same
way from their GPU driver manager.

## Settings worth knowing

The driver renders in system memory by default (patch 36), which is what this device needs. Two environment variables
change that. Set them in a game's **Extra environment** in Peanuts Native DUO:

- `TU_Z_SYSMEM_ONLY=0` lets the driver use the GPU's on-chip memory (GMEM) again where it can. It can be faster or cooler
  in some games, and break others. Compare the thermal headroom in the game's log with and without it.
- **Don't** set `TU_DEBUG=sysmem`. On the Duo it corrupts the screen's buffers (purple or black vertical lines, GPU hangs).
  Patch 36 already forces system memory through its own path.

## What's in it

* **Mesa** pinned to [`74920caa`](https://gitlab.freedesktop.org/mesa/mesa/-/commit/74920caaa0bed55313e7af00036c61515621913b)
  (27.0.0-devel). Releases don't follow Mesa's main branch.
* **vauzi's Turnip 4.4-exp patch set** in `patches/`, from [`93ec337`](https://github.com/Vauzi-17/710/commit/93ec337) on
  the `sw` branch: the WN-Turnip patches, the Turnip-Z set (30-37) and the Adreno 710/720 register fixes.
* **A722 blob registers**: `patches/56-fd722-blob.py`, from vauzi's [`14298e1`](https://github.com/Vauzi-17/710/commit/14298e1).
  It defines a standalone `a722_raw_magic_regs` with 12 registers corrected against Qualcomm blob traces, and sets
  `has_lpac = False`.
* **Duo-specific guard**: `patches/57-fd722-duo.py` checks FD722's `num_ccu = 1`, `tile_align_h = 16`,
  `highest_bank_bit = 15` and 32 KiB `cs_shared_mem_size` (the Duo's real limit). Patch 56 already sets these values, so
  57 normally changes nothing and isn't listed as applied in the release notes. It fails the build if anything moves them.
* **Variants** in `patches/variants/`: `cool` turns off the GPU clock forcing of `17-wn-apply-perf-variant.py`; `cool-fix`
  adds `25-tu-fix-subpass-fence-sysmem.py` and `60-fd722-tp-ubwc-hint-off.py`. Each folder's README says more.

Each release's notes list the exact patches it applied, the Mesa commit, and the zip's SHA-256.

## Building

Actions › **Turnip Duo v5.1 Cool** › Run workflow (`.github/workflows/turnip_builder.yml`). Set the release `version`, the
`variants` to build (for example `cool-fix`, or `all`) and, optionally, `changes` for the release notes, separated by
`;`. The notes are written by `release_notes.py`, which also reads `release_notes/v<version>.md` when it exists.

The older workflows (`build-turnip.yml`, `release-duo-v1.yml`, `bisect-builds.yml`) and `legacy-patches/` are kept
but not used for releases.

## Credits

- [Mesa](https://gitlab.freedesktop.org/mesa/mesa) and its Turnip / freedreno developers
- vauzi ([Vauzi-17/710](https://github.com/Vauzi-17/710)) for the patch set and the A722 register work, which build on
  WN-Turnip and Turnip-Z
- sherft2607 ([turnip-adreno722-duo](https://github.com/sherft2607/turnip-adreno722-duo)), the Duo driver this repository
  is forked from, whose v6.0 and v7.1 fixes are in `cool-fix`

Mesa is under the MIT license. The patches keep their authors' licenses.
