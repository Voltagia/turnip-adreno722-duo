# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Experimental Mesa Freedreno (Turnip) Vulkan driver fork for the **Retroid Pocket Duo (Qualcomm Adreno 722, Android 16)**, building on upstream Mesa and earlier work by `vauzi`, `WinNative-Emu`, and `sherft2607`.

> **AI Collaboration & Experimental Notice:** Patches 20–61 (except Patch 56, inherited from `sherft2607/turnip-adreno722-duo`) were implemented, compiled, and hardware-tested on a Retroid Pocket Duo by `chendo24` with **Gemini Neon**, and underwent 7 rounds of independent static/binary code auditing plus an independent 5-round on-device benchmark re-check by **Claude Mythos 5.2**. This is an unofficial experimental build — performance and compatibility vary by game, emulator, and thermals, and bugs may still occur. Do **not** report issues from this fork to upstream Mesa.

**Quick Links:** [Download & Install](#latest-release-turnip-duo-v147) · [What's Fixed](#whats-fixed-in-v147) · [Known Limits](#known-limits--live-gameplay-status) · [Benchmarks](#verification--benchmarks-v147) · [Recommended Settings](#recommended-retroid-pocket-duo-configuration) · [Hardware Specs](#target-hardware--silicon-ground-truth) · [Build & Patches](#architecture-binary-verification--patch-stack-v147) · [Credits](#credits--licenses)

---

## Latest Release: Turnip Duo v14.7

* **Download**: [Turnip-Duo-v14.7.zip](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.7) (`3,368,552` bytes · full `.zip` and inner `libvulkan_freedreno.so` SHA-256 checksums are on the Release page)
* **Mesa Base**: Mesa `27.0.0-devel` commit [`dbfb907dbf0d`](https://gitlab.freedesktop.org/mesa/mesa/-/commit/dbfb907dbf0dcc32f49434c7d4d1ba81876ad280) (2026-12-13) · **Vulkan `1.4.370`**
* **Toolchain**: Android NDK r29 (`29.0.14206865`, `minApi 30` matching `LIBC_R`, tested on Android 16 / API 36), Full LTO (`--lto-O3`), tracked 7-workload on-device PGO (`profiles/pgo_v147.profdata`, `454.8M` counts across `4,624` functions from `13` `.profraw` files, `0` hash-mismatch warnings), static `libzstd 1.5.7`
* **Quality Gates**:
  * `67/67` `verify-driver.sh` checks PASS (`22/22` strict negative tests rejected, `OVERRIDES: none`)
  * Bit-identical `libvulkan_freedreno.so` (`15d33111...`) and `Turnip-Duo-v14.7.zip` (`99517ed0...`) across clean & `CCACHE_DISABLE=1` builds on the same host and build path (Gate G2)
  * `34/34` Gate G1 asserted correctness & silicon suites PASS (`S1`–`S4` PASS; `0` failures, `2` INFO probes) + strict vs `-fno-strict-aliasing` dual-build parity guard PASS
  * `60/60` awake and `56/60` asleep G4 autotuner PASS with `0/200` in-run mode switches; `0 0 0 0 0 0 0 0` KGSL GPU faults across all clean final gates
* **Full Technical Release Notes**: [release_notes/14.7.md](release_notes/14.7.md)

### Installation

1. Open the [Releases](https://github.com/chendo24/turnip-adreno722-duo/releases) page and download **`Turnip-Duo-v14.7.zip`**.
2. Open your emulator (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**, **Azahar**, **Cemu**).
3. Import the `.zip` in the GPU Driver Manager and select **Turnip Duo v14.7**.

---

## What's Fixed in v14.7

| Area | What Changed vs `v14.6` | Measured Result on Retroid Pocket Duo |
| :--- | :--- | :--- |
| **Second-Screen & UI Lag** *(Patch 33)* | Reverted the `v12.0`–`v14.6` hardcoded `TU_KGSL_PRIORITY=2` regression back to `-1` (standard per-queue `LOW=12 / MEDIUM=8 / HIGH=4`, verified via KGSL ioctl spy against Qualcomm OEM `1.3.284`) | Contended UI recovers from **`0.2 FPS` (starved)** to **`25.8–93.4 FPS`** across the four G7 contention modes (within ~4% of OEM in realistic 60 Hz; 2 of 10 saturated 60 Hz rounds dip to ~6 FPS) |
| **Preemption & Dual-Context State** *(Patches 20, 33, 47)* | Fixed A7xx `BIN_PREAMBLE` BV overwrite + added preventive BR guard; reset cross-context `RB_UNKNOWN_88F0` (`0x88f0`) and `RB_RESOLVE_SYSTEM_BUFFER_ARRAY_PITCH` (`0x88db`) in static regs; added preventive `>256`-IB chunk-boundary alignment | `0/11,520` corrupted submits on `0x88f0` (vs `1,697/11,520` without the fix); `0` errors & `0` faults across a 52-second soak with **`28,098` live hardware preemptions** |
| **Autotuner Stability, High-Res & Geometry** *(Patches 36, 47)* | Aligned `tile_gpu_data` to 16 bytes for `RB_SAMPLE_COUNTER_BASE`, dropped A7xx underflow samples, split GMEM/SYSMEM EMAs with `±12.5%` hysteresis, removed `64`/`128` tile cutoffs, and added sparse-coverage direct-draw `vertex_count` + transient-depth UBWC credit | **`0/200` mode switches** on all `60/60` sweep points; eliminated `28/80` 1080p MRT4 oscillation spikes (**p95 `-63.8%`**); **`-69.5%`** on 1440p MRT4; **`-50.8%`** on 4K MRT1; former `+148%` 1440p geometry regression eliminated (`60/60` awake, `56/60` asleep) |
| **Memory, Disk Cache & Android 16 WSI** *(Patches 15, 16, 21, 32, 45, 59, 60)* | Bypassed BO recycle cache for `VK_EXT_zero_initialize_device_memory`; hashed all 4 `ir3` toggles into shader cache UUID; fixed `mesa_cache_db_multipart` wipe race + unreadable `part0` write loop; bounded deferred Android release-fence wait (2 s soft fallback); added bit-exact NV21/P010, grouped NV12-UBWC, and AIMapper5 bounds checks | `0/100` image + `0/20` buffer zero-init leaks; `7,500` concurrent cache wipes with `0` crashes; fresh-process disk cache HIT with `EACCES` `part0`; `0` channel diff vs OEM on NV12/NV21/P010; 7/7 bounds-fault modes rejected |
| **Far-Plane, Eden Scope & Compiler Safety** *(Patches 43, 58, 61)* | Made Patch 43 far-plane clamp VS-only with `gl_FragDepth` clamp preservation (`S4` PASS — `v14.6` failed `S4`); scoped `tu_no_force_sample_interp` to `"yuzu Emulator"` / Eden / `nxnative`; fixed `tu6_emit_vpc` C++ strict-aliasing UB + enforced dual-build parity guard | Bit-identical strict vs `-fno-strict-aliasing` render hashes across `34/34` G1 checks + benches (`0` faults; pre-Patch-61 failed with `VK_ERROR_DEVICE_LOST`); `minApi 30`, `16 KB` alignment, bit-identical G2 builds |

### Known Limits & Live Gameplay Status

* **Live gameplay (*Breath of the Wild*):** On an earlier `v14.7` release candidate (`26f5f314`), *Mario Kart 8 Deluxe* (Sky-High Sundae — clean blue sky, no pink flicker) and *The Legend of Zelda: Link's Awakening* ran without issues, while *The Legend of Zelda: Breath of the Wild* hung once (`269` rate-limited kernel `GPU PAGE FAULT` lines printed across two runs on `26f5f314`; root cause not determined). On the final `15d33111` binary, preventive BR and `>256`-IB chunk-boundary hardening were added and all synthetic/silicon/soak gates passed with zero KGSL faults and zero kernel page faults; however, a multi-start live *Breath of the Wild* comparison against `v14.6` has not yet been completed on `15d33111` (published by owner decision as an experimental build).
* **Autotuner limits:** Indirect draws do not add to `vertex_count`; passes with zero recorded samples yet (first frames / right after a workload reset) evaluate full `sparse_w`; and `> 25%` vertex-count drift can reset passes with rapidly changing instance counts/LOD (tracked for a future release).
* **CPU recording trade-off:** Pure synthetic CPU command recording is about `2–6%` slower than `v14.6` in six synthetic rows due to the added correctness guards; GPU-bound frame totals remain within ~`1.5%`.
* **Waived synthetic checks:** Literal G5 (`max/min <= 1.25`) is owner-waived (`0/200` in-run mode switches on `60/60` points); G4 asleep passed `56/60` (`60/60` awake; all four asleep misses ran the optimal/same mode and passed awake at `0.898x–1.054x`).

---

## Verification & Benchmarks (v14.7)

All measurements below are **synthetic Vulkan microbenchmarks and stress harnesses** run on one Retroid Pocket Duo (`Adreno 722`, `0x43020100`, Android 16) on the final `v14.7` binary (`libvulkan_freedreno.so` `15d33111...`, `Turnip-Duo-v14.7.zip` `99517ed0...`). Raw verification logs are kept in the maintainers' private audit archive (not committed to this public repository).

### 1. Second-Screen / UI Contention (`gate_g7_starve.log`, 5 Interleaved Rounds)

Versions `v12.0`–`v14.6` hardcoded `TU_KGSL_PRIORITY=2`, placing games in KGSL ringbuffer 0 above Android's SurfaceFlinger compositor (RB1) and normal UI contexts (RB2). `v14.7` restores the default `-1` (`LOW=12`, `MEDIUM=8`, `HIGH=4`). Unloaded OEM UI baseline: `high@120Hz` `118.4 FPS` (`p50 = 1.64 ms`), `medium@60Hz` `59.7 FPS` (`p50 = 1.65 ms`).

| Synthetic Load / UI Target | Driver | UI FPS med (mean) | UI p50 ms | Heavy FPS med | GPU busy% |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Saturated · `high@120Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `5.67` / `5.67` | `99.0%` / `98.7%` |
| **Saturated · `high@120Hz`** | **`v14.7` (default `-1`)** | **`93.4 (93.0)`** | **`10.72`** | **`5.53`** | **`99.0%`** |
| **Saturated · `high@120Hz`** | Qualcomm OEM (`1.3.284`) | `91.2 (91.7)` | `10.92` | `5.31` | `99.0%` |
| **Saturated · `medium@60Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `5.30` / `5.28` | `98.7%` / `99.0%` |
| **Saturated · `medium@60Hz`** | **`v14.7` (default `-1`)** | **`11.0 (9.0)`** | **`94.80`** | **`5.28`** | **`99.0%`** |
| **Saturated · `medium@60Hz`** | Qualcomm OEM (`1.3.284`) | `10.6 (10.6)` | `99.41` | `5.00` | `99.0%` |
| **Realistic · `high@120Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `49.75` / `49.62` | `98.8%` / `98.5%` |
| **Realistic · `high@120Hz`** | **`v14.7` (default `-1`)** | **`49.4 (49.4)`** | **`20.26`** | **`49.16`** | **`98.7%`** |
| **Realistic · `high@120Hz`** | Qualcomm OEM (`1.3.284`) | `46.9 (46.9)` | `21.71` | `46.52` | `98.1%` |
| **Realistic · `medium@60Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `48.73` / `48.60` | `98.6%` |
| **Realistic · `medium@60Hz`** | **`v14.7` (default `-1`)** | **`25.8 (25.7)`** | **`41.41`** | **`48.39`** | **`98.6%`** |
| **Realistic · `medium@60Hz`** | Qualcomm OEM (`1.3.284`) | `26.9 (27.2)` | `43.05` | `46.31` | `98.3%` |

Under `v14.7` default, UI throughput is within ~5% of Qualcomm OEM `1.3.284` (`512.800.73`) in realistic 60 Hz mode (~4% below OEM in this run, ~4% above in the prior run on `26f5f314`); under full saturation at 60 Hz, `v14.7` fell to `5.9` and `5.6 FPS` in 2 of 5 rounds in this run (`2` of `10` rounds total on `15d33111`), where OEM held `10.4–10.8 FPS` (`0` KGSL GPU faults).

### 2. Autotuner Ledger & Sweeps (`v14.6` vs `v14.7`)

| Synthetic Autotuner Workload (`n=80` fr/rd) | `v14.6` med / mean / p95 `[med min..max]` | `v14.7` med / mean / p95 `[med min..max]` | Result |
| :--- | :---: | :---: | :--- |
| **`1080p_mrt4_rp_qs035`** | `2.296 / 3.717 / 6.674 [2.282..2.417] ms` *(28/80 spikes)* | **`2.239 / 2.259 / 2.419 [2.224..2.396] ms`** *(0/80 spikes)* | Med FLAT (`-2.48%`); **mean `-39.23%`, p95 `-63.75%`**, spikes eliminated |
| **`1080p_mrt4_dyn_qs035`** | `2.221 / 2.241 / 2.415 [2.215..2.266] ms` | `2.242 / 2.264 / 2.395 [2.234..2.253] ms` | FLAT (`+0.95%`, `0/80` spikes) |
| **`1440p_mrt4_rp_qs035`** | `11.014 / 11.044 / 11.202 [10.937..11.113] ms` | **`3.355 / 3.401 / 3.723 [3.335..3.388] ms`** | **`-69.54%` med / `-69.20%` mean** (tile cutoffs removed) |
| **`4k_mrt1_rp_qs025`** | `7.430 / 7.464 / 7.618 [7.414..7.475] ms` | **`3.655 / 3.691 / 3.988 [3.642..3.665] ms`** | **`-50.81%` med / `-50.55%` mean** (cutoff raised/removed) |
| **`1440p_geom_rp`** *(4,096 tiny tris)* | `1.342 / 1.223 / 1.515 [1.333..1.345] ms` | **`1.344 / 1.216 / 1.485 [1.333..1.361] ms`** | **FLAT (`+0.15%`)** — former `+148%` regression eliminated (forced `G=1.619 / S=0.659 / D=0.651 ms`) |

* **65-point literal sweeps**: **`0/200` in-run mode switches** on all `60/60` sweep points (`samples_ok=66`, `samples_drop=0`), **`60/60` G4 PASS awake**, `56/60` G4 PASS asleep (all four asleep misses ran the faster/same mode and passed awake at `0.898x–1.054x`), `5/5` `Test H` PASS, `4/4` History Independence PASS, `A6 PREEMPT_OPTIMIZE` PASS.
* **Held-out low-fill geometry (direct draws only)**: `19/24` PASS on held-out 24 points (all `8/8` former `1.38x–3.32x` 1-MRT regressions fixed to `0.940x–1.026x`, `0/200` switches) and `11/12` matched the faster forced mode on unseen validation points (`11/12` `<= 1.10x`, `0/200` switches).

### 3. Held-Out PGO A/B (`14.7-nopgo` vs Final `v14.7`)

5 interleaved rounds on workloads strictly excluded from PGO training:
* `BOTW_C_DYNRP_REC`: **`-24.46%`** (`0.466 -> 0.352 ms`) · `BOTW_D_FRAME_REC`: **`-17.80%`** (`2.157 -> 1.773 ms`) · `BOTW_D_SUBMIT_CPU`: **`-17.82%`** (`0.769 -> 0.632 ms`) · `BOTW_D_FRAME_TOTAL`: **`-15.27%`** (`5.240 -> 4.440 ms`).
* `AF2_MT_RECORD_4T` (`-3.68%`), `AF2_MT_ENC4T` (`-7.86%`), `BOTW_C_DYNRP_TOTAL` (`-2.79%`), and GPU-bound rows (`AF1`, `AF3`, `BOTW_A`) were flat within spread with **zero rows slower by `> 1%`**.

### 4. Independent 5-Round Benchmark Re-Check (`v14.7` vs `v14.6` vs Qualcomm OEM `1.3.284`)

Independently run on the owner's Retroid Pocket Duo by **Claude Mythos 5.2** (`taskset 80`, screen off, 5 interleaved rotated rounds per driver — 47 suite runs total across screen-off, screen-on, and forced-mode checks; `0 0 0 0 0 0 0 0` KGSL faults and `0` kernel `GPU PAGE FAULT` lines).

> **Method disclosure:** This is this fork's own synthetic suite (20–60 frames per test). `duo_vk_bench`, `emu_vk_bench`, `peanuts_vk_bench`, and `msaa_def_bench` are in `v14.7`'s PGO training set; `allfronts_vk_bench` and `test_v145_botw` are held out. Values are **median `[min..max]`** (synthetic only — not real-game FPS).

| Synthetic Test | **`v14.7` (`15d33111`)** | `v14.6` (`d016f2ea`) | Qualcomm OEM (`1.3.284`) |
| :--- | :---: | :---: | :---: |
| **`T6` 1080p overdraw (FPS ↑)** | `211.8 [200.8..220.1]` | `214.6 [205.4..222.2]` | `225.8 [215.9..231.6]` |
| **`T7` 8-layer blend (FPS ↑)** | `116.4 [116.1..118.2]` | `116.8 [116.6..117.4]` | `115.0 [114.5..115.5]` |
| **`T8` multi-pass (FPS ↑)** | `178.4 [177.1..185.9]` | `180.7 [174.7..193.6]` | `176.3 [175.8..192.7]` |
| **`T3` 4000 draws CPU (ms ↓)** | `0.643 [0.621..0.652]` | `0.634 [0.610..0.649]` | `1.145 [1.113..1.198]` |
| **`T4` 200 submits (ms ↓)** | `12.49 [10.86..13.30]` | `11.61 [10.89..14.47]` | `17.18 [13.98..19.61]` |
| **`T5` 64 MiB compute (ms ↓)** | `44.6 [44.0..45.4]` | `44.6 [44.3..45.5]` | `145.9 [145.9..182.7]` |
| **`T1` shaders cold (ms ↓)** | `121.1 [120.3..121.7]` | `122.3 [121.9..125.0]` | `241.9 [241.1..244.8]` |
| **`SW3` docked 1080p (FPS ↑)** | `101.8 [101.4..102.0]` | `102.3 [102.0..102.8]` | `99.9 [99.6..99.9]` |
| **`SW2` draw storm (FPS ↑)** | `147.7 [138.8..157.6]` | `152.3 [144.0..160.2]` | `105.9 [105.5..107.2]` |
| **`PN1` MK8D frame (ms ↓)** | `71.2 [70.8..72.0]` | `70.9 [70.7..71.1]` | `105.1 [104.4..105.4]` *(9/11 fallback)* |
| **`PN2` encode CPU (ms ↓)** | `1.629 [1.622..1.659]` | `1.595 [1.572..1.627]` | `6.60 [6.47..6.71]` *(9/11 fallback)* |
| **`N3DS2` dual 4× (FPS ↑)** | `28.2 [28.2..28.4]` | `28.3 [28.3..28.4]` | `28.3 [28.3..28.4]` |
| **`N3DS3` PICA batches (FPS ↑)** | `222.4 [219.7..223.9]` | `224.3 [219.5..226.7]` | `144.0 [137.6..156.4]` |
| **`MD1` MSAA 4× (FPS ↑)** | `516.8 [500.5..532.7]` | `532.3 [523.9..539.4]` | `511.1 [486.2..514.7]` |
| **`MD2` deferred (FPS ↑)** | `484.7 [476.3..487.7]` | `481.4 [471.5..493.8]` | `506.2 [490.9..513.9]` |
| **`AF1` barriers (ms ↓, held-out)** | `0.621 [0.563..0.777]` | `0.632 [0.553..0.649]` | `0.548 [0.544..0.607]` |
| **`AF2` 4-thread record (FPS ↑, held-out)** | `507.2 [494.1..510.8]` | `507.1 [501.6..513.7]` | `419.2 [408.4..421.5]` |
| **`AF3` instanced (FPS ↑, held-out)** | `396.9 [378.0..438.1]` | `384.1 [342.5..416.6]` | `370.2 [342.0..398.0]` |
| **`BOTW A` barriers (ms ↓, held-out)** | `2.54 [2.20..2.69]` | `2.53 [2.32..2.69]` | *test does not run* |
| **`BOTW D` record CPU (ms ↓, held-out)** | `0.623 [0.592..0.628]` | `0.601 [0.580..0.616]` | *test does not run* |
| **Silicon check (`S1`–`S4`)** | **`S1–S4` PASS** | `S1–S3` PASS, **`S4` FAIL** | `S2`, `S4` PASS |

* **Takeaway**: `v14.7` and `v14.6` are equally fast in this suite (`v14.7` compiles shaders ~`1%` faster; `v14.6` records ~`2%` faster in `PN2`, and ~`2–6%` faster in six synthetic CPU recording rows in the separate G8 ledger), while `v14.7` fixes the `S4` far-plane check that `v14.6` fails alongside the priority, preemption, autotuner, memory, cache, and WSI fixes above. Against Qualcomm OEM `1.3.284`, `v14.7` shows similar GPU throughput, ~`1.4–1.5x` higher throughput on draw-heavy tests (`1.8–4x` less recording CPU; `PN` uses a 9/11 fallback path on OEM; `BOTW` requires `HMI` and does not run on OEM), `2–2.4x` faster cold shader compilation, and `3.3x` faster 64 MiB compute/SMMU execution. Screen-on rounds showed the same picture.

---

## Visual Regression Reference (Mario Kart 8 Deluxe — Sky-High Sundae, Historical `v14.3` vs `v14.5`)

| Before (`Turnip Duo v14.3` — far-plane 1-ULP depth loss) | After (`Turnip Duo v14.5` — Patch 43 far-plane fix) |
| :---: | :---: |
| ![Sky-High Sundae before fix on Turnip Duo v14.3](assets/screenshots/mk8d-sky-high-sundae-before-v14.3.jpg) | ![Sky-High Sundae after fix on Turnip Duo v14.5](assets/screenshots/mk8d-sky-high-sundae-after-v14.5.jpg) |
| *Flickering salmon-pink skybox triangles* | *Clean blue sky after Patch 43* |

> Single-session live gameplay benchmark tables from earlier pre-audit releases (`v14.3`–`v14.6`) have been removed under the v14.7 audit's archived-log rules. Patch 43's far-plane `EQUAL`, `gl_FragCoord.xy`, both GPL <-> monolithic directions, `gl_FragDepth` clamp preservation, and D24/D32 dynamic depth-bias bounds are covered by Gate G1 on `v14.7` (with documented `gl_FragCoord.z = 1.000001` above `maxDepth`). See [Known Limits & Live Gameplay Status](#known-limits--live-gameplay-status) for the current real-game status across *Mario Kart 8 Deluxe*, *Link's Awakening*, and *Breath of the Wild*.

---

## Recommended Retroid Pocket Duo Configuration

* **Performance Mode**: Set to **`Performance`** for Switch emulation (`Standard` is sufficient for lighter systems).
* **Smart Fan Curve** (Retroid Pocket Duo's 5-point curve has a `20%` hardware minimum; set **`Thermal zone reference` → `GPU`**, then tap **Save**):

| Curve Point | Recommended (Switch) | Quiet All-Round | Stock Default |
| :---: | :---: | :---: | :---: |
| **`25 °C`** | **20%** | 20% | 20% |
| **`45 °C`** | **20%** | 20% | 20% |
| **`65 °C`** | **55%** | 35–40% | 45% |
| **`85 °C`** | **95% (or 100%)** | 80–85% | 70% |
| **`105 °C`** | **100%** | 100% | 100% |

* **Peanuts Native (`nxnative`)**: Select **`Turnip Duo v14.7`**, keep default memory mode (no `TU_DEBUG` override needed), **`Upscaler: SGSR1`**, **`Background pipelines: On`**. Patch 37 selects the `bandwidth` autotuner for `nxnative`, Patch 33 defers GPU `PWR_MAX` to Peanuts Native's own dynamic KGSL clock-floor governor, and Patch 46 skips redundant sparse-aliasing L2 barriers when unused.
* **Eden / Citron / Sudachi / Suyu**: Graphics Accuracy `Normal`, VSync `Mailbox` / `FIFO Relaxed`, Window Adapting Filter `Bilinear`. Uses Android 16 IMapper5 gralloc (Patch 15), UBWC swapchain usage (Patch 16), and Switch-emulator-scoped `tu_no_force_sample_interp` (Patch 58).
* **Azahar (3DS)**: Per-draw read-only stencil LRZ (Patch 48) and static-state / push-template fast paths (Patch 50).
* **Cemu (Wii U)**: Highest bank bit `15` queried cleanly from KGSL at runtime.
* **DXVK / vkd3d**: Remain on upstream `prefer_sysmem` by default (`TU_AUTOTUNE_ALGO` / `debug.mesa.tu.autotune.algo` allows A/B testing without rebuilding).

---

## Target Hardware & Silicon Ground Truth

Parameters read directly from the Retroid Pocket Duo (device tree, `msm_kgsl.ko`, stock `vkjson`) and cross-checked against upstream Mesa's `freedreno_devices.py` / `freedreno_devices.h`.

| Parameter | Verified Duo Value | Source / Verification |
| :--- | :--- | :--- |
| **Device / OS** | Retroid Pocket Duo · Android 16 (API 36, 16 KB page alignment) | Live device + `PT_LOAD` alignment verification |
| **SoC / CPU** | Qualcomm Dragonwing Q7790 (`CQ7790S`, platform `sun` / SoC ID `732` / `kera`) — 1× + 4× Cortex-A720 + 3× Cortex-A520 (`armv8.6-a+dotprod+fp16`, no SVE) | `/proc/cpuinfo` across all 8 cores |
| **GPU / Chip ID** | Qualcomm Adreno (TM) 722 · `0x43020100` (`1124204800`) | `msm_kgsl` (`adreno_gpu_core_gen7_17_0`, `gpurev 0x00071100`) |
| **On-Chip GMEM** | `1 MiB` (`0x100000`) | Kernel core structure; matches upstream FD722 (`gmem_size = 1024 * 1024`) & runtime KGSL query |
| **Highest Bank Bit** | `15` (`0xf`) | Device tree & kernel `RB_NC_MODE_CNTL = 0x814`; queried via KGSL at runtime |
| **Compute Shared Memory** | `32 KiB` (`32768` bytes) | Matches OEM `maxComputeSharedMemorySize` & upstream FD722; guarded by Patch 57 |
| **Subgroup Size** | `64` (OEM) / `128` (Turnip `a7xx` double threadsize) | Upstream Mesa default (unchanged) |
| **CCU Geometry** | `num_ccu = 2`, `tile_align_w = 64`, `tile_align_h = 16` | Upstream Mesa `8c589b89` (A722 has 2 CCUs / 2 SPs; `num_ccu = 1` overruns private memory on spill) |
| **Descriptor Prefetches** | `fs = 4`, `non_fs = 8`, `binning_vs = 16` | Upstream `a7xx_gen1` limits (`8d91b023`), guarded by Patch 57 |
| **Subpass Fence / FSR** | `has_subpass_fence = false`, linear FSR | Upstream Mesa (`b3068ad7`, `34ac5bb8`): A7xx gen1 silicon lacks `SUBPASS_FENCE` |
| **UBWC Configuration** | Mode `4.0`, 32-byte min access | Device tree (`qcom,ubwc-mode = 4`, `qcom,min-access-length = 0x20`) |
| **Hardware Magic Regs** | Dedicated `a722_raw_magic_regs` (37 entries) | Patch 56 (inherited from `sherft2607/turnip-adreno722-duo`, no vendor blob dump archived; `TPL1_DBG_ECO_CNTL1 = 0x00000700`, `enable_tp_ubwc_flag_hint = False`, `QCTDD11168486 = True`) |

* **Why `TU_DEBUG=forcecb` (Concurrent Binning) stays OFF by default (and is unsupported)**: On-device Moving-Z testing reproduced an A722 issue in this build with `TU_DEBUG=forcecb` where double-buffered `FD_LRZ_FLIP` leaves stale LRZ across SYSMEM→GMEM transitions, over-culling geometry moving farther away to clear color (`0xff1a120d`), and Patch 33's preemption fix does not support `forcecb`.

---

## Release History (`v10.0` → `v14.7`)

> Earlier release notes (`v10.0`–`14.6`) are preserved for historical reference with audit banners noting superseded pre-audit claims and the `v12.0`–`v14.6` `TU_KGSL_PRIORITY=2` regression.

| Version | Highlights | Notes |
| :---: | :--- | :--- |
| **[v14.7](release_notes/14.7.md)** | Reverts `v12.0`–`v14.6` `TU_KGSL_PRIORITY=2` second-screen starvation regression, fixes A7xx `BIN_PREAMBLE` BV overwrite & cross-context `0x88f0`/`0x88db` resets, fixes autotuner sample-alignment/oscillation/1440p/4K/low-fill-geometry bugs (`0/200` switches), fixes zero-init BO recycle, cache-key UUID, cache-wipe race + `EACCES` `part0`, bounded release-fence wait, NV21/P010/AIMapper5 bounds, VS-only far-plane (`S4` PASS), Eden driconf scoping, and `tu6_emit_vpc` strict-aliasing UB + parity guard | [14.7.md](release_notes/14.7.md) |
| **[v14.6](release_notes/14.6.md)** | **Patch 48** per-draw read-only stencil LRZ, **Patch 49** skip unneeded `safe_const_variant` compiles, **Patch 50** `BindPipeline` static-state ping-pong fix + push-descriptor template dedup *(historical)* | [14.6.md](release_notes/14.6.md) |
| **[v14.5](release_notes/14.5.md)** | **Patch 46** lazy sparse-aliasing L2 barriers, **Patch 47** dynamic-RP GMEM cache + steady-state SYSMEM autotune throttle + lock-free KGSL submit pool + waiter-gated timeline condvar *(historical)* | [14.5.md](release_notes/14.5.md) |
| **[v14.4](release_notes/14.4.md)** | **Patch 43** A722 far-plane skybox depth clamp fix, **Patch 44** fast GPL cache probes & lazy `patchpoints_ctx`, **Patch 45** shared-mmap `mesa_cache_db_multipart` *(historical)* | [14.4.md](release_notes/14.4.md) |
| **[v14.3](release_notes/14.3.md)** | L3/DDR bus constraint attempt, 16-slot dynamic tiling/VSC cache, 48 MiB GPU BO recycling cache *(historical)* | [14.3.md](release_notes/14.3.md) |
| **[v14.2](release_notes/14.2.md)** | `nxnative` dynamic KGSL clock-floor deference, initial heuristic A722 autotune terms (clear discount and occlusion penalty later removed in `v14.7`) *(historical)* | [14.2.md](release_notes/14.2.md) |
| **[v14.1](release_notes/14.1.md)** | MK8D / Peanuts Native shader & rendering fixes (`DM_VK_PUSH_DELTA` layout persistence, 128 B 8/16-bit SSBO copy, `pow(0,0) == 1.0`, `ir3_valid_flags` `mad32.u16`/`shb` guards, unconditional `CCHE_INVALIDATE`) *(historical)* | [14.1.md](release_notes/14.1.md) |
| **[v14.0](release_notes/v14.0.md)** | Native A7xx `trig` & 5-op `mulhi`, direct Vulkan entrypoints & push-desc dedup, 5-suite PGO *(historical)* | [v14.0.md](release_notes/v14.0.md) |
| **[v13.0](release_notes/v13.0.md)** | Small-GMEM hybrid autotuner (Patch 36), `nxnative` driconf (Patch 37), draw-state & sysmem fast paths (Patch 38), UBO prefetch priority (Patch 34) *(historical)* | [v13.0.md](release_notes/v13.0.md) |
| **[v12.1](release_notes/v12.1.md)** | Switch & 3DS PGO + `VK_KHR_dynamic_rendering` / `sub_cs` refinements *(historical)* | [v12.1.md](release_notes/v12.1.md) |
| **[v12.0](release_notes/v12.0.md)** | First on-device Duo build: 2 MiB SMMU superpages + IO-coherent LLC, `KGSL_CONTEXT_TYPE_VK` + L1 GMEM preemption fix, active-submit power constraints (also introduced `TU_KGSL_PRIORITY=2` regression, reverted in `v14.7`) *(historical)* | [v12.0.md](release_notes/v12.0.md) |
| **[v11.0](release_notes/v11.0.md)** | Full LTO (`--lto-O3`), `ir3` matrix reassoc chains, CS BO pool, bind-pipeline dedup, KGSL single-sync fast path *(historical)* | [v11.0.md](release_notes/v11.0.md) |
| **[v10.0](release_notes/v10.0.md)** | Static `libzstd` 4 GiB disk shader cache, vertex/push/descriptor dedup, suballocator BO pool, cached dedicated buffers, no-VS-preamble *(historical)* | [v10.0.md](release_notes/v10.0.md) |

---

## Architecture, Binary Verification & Patch Stack (v14.7)

Built on upstream Mesa `27.0.0-devel` pinned to commit `dbfb907dbf0d` (2026-12-13, Vulkan `1.4.370`), using **Android NDK r29 (`29.0.14206865`, `aarch64-linux-android35-clang` + `ld.lld`, `minApi 30` matching `LIBC_R`, tested on Android 16 / API 36)** with Whole-Program Full LTO (`--lto-O3`), Tracked 7-Workload On-Device PGO (`profiles/pgo_v147.profdata`), static hidden-visibility `libzstd 1.5.7`, and Q7790 ARMv8.6-A flags (`-march=armv8.6-a+dotprod+fp16 -mtune=cortex-a720`).

| Binary Quality Gate | Verified v14.7 Result |
| :--- | :--- |
| **`verify-driver.sh 14.7` + Negative Suite** | `67/67` checks PASS (`OVERRIDES: none`) · `22/22` negative tests rejected (`39` applied + `1` read-only guard `57-fd722-duo.py`, `0` fuzz) |
| **Build Reproducibility (Gate G2)** | Bit-identical `libvulkan_freedreno.so` (`15d33111...`) **and** `Turnip-Duo-v14.7.zip` (`99517ed0...`) across clean & `CCACHE_DISABLE=1` builds on the same host and build path |
| **Binary Size (`.so` / `.zip`)** | `10,422,680` B / `3,368,552` B |
| **ARMv8.6-A Codegen & ABI Hygiene** | `554` inlined LSE atomics / `0` outline helpers · `321` `ldapr` · `0` SVE · `32,087` `bl` · `1,358` `@plt` · `16 KB` `PT_LOAD` · `0` extra `NEEDED` libs · only `HMI` exported · `minApi 30` · `37/37` FD722 `magic_raw` pairs checked |
| **Gate G1 Correctness & Silicon Suite** | `34/34` ASSERTED PASS (`0` failures, `2` INFO probes, `0 0 0 0 0 0 0 0` KGSL GPU faults) |
| **Strict vs `-fno-strict-aliasing` Parity Guard** | PASS (`profiles/parity-guard-v14.7.log`, metadata parity + `34/34` G1 + `emu_vk_bench` + `peanuts_vk_bench`, bit-identical render hashes, `0` faults; proven to fail on pre-Patch-61; enforced by `verify-driver.sh` and CI) |

<details>
<summary><strong>Active Patches (40 entries: 39 applied + 1 read-only guard, all zero-fuzz)</strong> — click to expand</summary>

See also [patches/README.md](patches/README.md) for the patch directory layout and quick index.

* **Patch 01** (`01-u_gralloc-always-use-ubwc-detection.patch`): fallback UBWC flag detection on Qualcomm gralloc handles without `'gmsm'` magic (bypassed when aimapper loads).
* **Patch 15** (`15-wn-add-aimapper-gralloc.py` + `aimapper/u_gralloc_aimapper.c`): Android 16 IMapper5 stable-C SP-HAL gralloc backend with `SMT_ALLOCATION_SIZE` bounds validation, grouped 4-plane `NV12(VID_ENC_UBWC)` collapse, and QTI P010 normalization.
* **Patch 16** (`16-wn-add-ubwc-swapchain-usage.py`): requests UBWC-compressed swapchain allocations via Qualcomm's vendor AHB usage bit (`0x10000000`) on non-CPU-accessible, non-storage allocations, withholding UBWC on `MUTABLE_FORMAT` swapchains unless a format list proves UBWC compatibility.
* **Patch 20** (`20-kgsl-chunk-large-submits.patch`): splits large KGSL IB-list submissions into sequential <=256-IB chunks aligned at recorded primary CB boundaries that emitted `tu_init_hw()` (preventive hardening — no failure was reproduced; single primary CB > 256 IB1s falls back to raw 256-IB split).
* **Patch 21** (`21-android-shader-disk-cache.patch`): enables Mesa's Vulkan shader disk cache by default on Android (`mesa_cache_db_multipart`, 4 GiB cap with static `libzstd 1.5.7`), `/code_cache` with `/proc/self/cmdline` fallback, `ENOENT` wipe recovery, and hashing all four `ir3` toggle switches into the cache UUID.
* **Patch 22** (`22-tu-dedup-vertex-buffers.patch`): skips redundant `sub_cs` draw-state writes in `tu_CmdBindVertexBuffers2` when bound `(base, size)` ranges are unchanged while always applying dynamic `pStrides`.
* **Patch 23** (`23-tu-dedup-push-consts-and-desc-sets.patch`): deduplicates unchanged push constants and descriptor-set bindings with full invalidation across reset, begin, descriptor buffer updates, and `vkCmdExecuteCommands`.
* **Patch 24** (`24-tu-suballoc-bo-pool.patch`): 4-slot bounded best-fit BO recycle cache on `tu_suballocator` with `*fence = 0` cleared after allocation for `SIMULTANEOUS_USE_BIT` safety.
* **Patch 25** (`25-tu-cached-dedicated-buffers.patch`): promotes non-shareable, non-WSI, non-replayable dedicated `HOST_VISIBLE | HOST_COHERENT` allocations >= 64 KiB to `HOST_CACHED` on IO-coherent writeback SoCs.
* **Patch 26** (`26-ir3-no-vs-preamble.patch`): disables single-thread uniform-math `ir3_nir_opt_preamble` on `MESA_SHADER_VERTEX` by default (toggled via `IR3_VS_PREAMBLE`, hashed into cache UUID).
* **Patch 27** (`27-tu-dedup-bind-pipeline.patch`): deduplicates redundant graphics and compute `tu_CmdBindPipeline` calls when draw states are live and no precompiled static state was overwritten.
* **Patch 28** (`28-tu-cs-bo-pool.patch`): aligns `tu_cs_add_bo()` to Android 16 16 KB page capacity and adds a bounded per-device read-only CS BO pool.
* **Patch 29** (`29-ir3-matrix-reassoc-chain.patch`): loops `nir_opt_reassociate_matrix_mul` with `nir_opt_dce` + `nir_opt_cse` across both draw and binning vertex shaders so both stay aligned.
* **Patch 30** (`30-tu-z-mutable.py`): keeps `DRM_FORMAT_MOD_QCOM_COMPRESSED` swapchain images tiled (`TILE6_3`) while leaving game-internal mutable image handling upstream.
* **Patch 31** (`31-kgsl-submit-sync-fastpath.patch`): borrows the single wait syncobj in `kgsl_queue_submit()` for `wait_count <= 1` without extra `fcntl`/`close` syscalls.
* **Patch 32** (`32-kgsl-superpages-and-llc.patch`): requests 2 MiB SMMU alignment (`21u << KGSL_MEMALIGN_SHIFT`), enables IO-coherent writeback LLC flags on `>= 64 KiB` app GPU BOs, and adds a bounded 48 MiB GPU BO recycle cache that bypasses recycling for `VK_EXT_zero_initialize_device_memory` allocations and keeps cached bytes accounted in `VK_EXT_memory_budget`.
* **Patch 33** (`33-kgsl-vk-context-prio-pwr-and-preempt.patch`): sets `KGSL_CONTEXT_TYPE_VK` + `KGSL_CONTEXT_NO_SNAPSHOT`, drops `KGSL_CONTEXT_SAVE_GMEM`, restores default `TU_KGSL_PRIORITY=-1` (`LOW=12/MEDIUM=8/HIGH=4`, verified against OEM `1.3.284`), applies thermally-bounded active-submit GPU power constraints (deferring GPU `PWR_MAX` on `nxnative`, skipping on `LOW` queues), fixes A7xx `BIN_PREAMBLE` BV overwrite + preventive `CP_COND_REG_EXEC(THREAD_MODE | BR)` guard + per-tile `tu7_emit_tile_render_begin_regs`, and resets `RB_UNKNOWN_88F0` (`0x88f0`) and `RB_RESOLVE_SYSTEM_BUFFER_ARRAY_PITCH` (`0x88db`) in `tu6_init_static_regs()`.
* **Patch 34** (`34-ir3-a722-ubo-prefetch-priority.patch`): prioritizes UBO descriptor prefetches on small `a7xx_gen1` (`max_prefetches <= 8`) tables (`IR3_NO_UBO_PREFETCH_PRIO`, hashed into cache UUID).
* **Patch 35** (`35-tu-pipeline-suballoc-and-zstd-fast.patch`): expands `pipeline_suballoc` to 512 KiB, sets `ZSTD_COMPRESSION_LEVEL=1`, and skips inactive/const-less stages in const emission.
* **Patch 36** (`36-tu-a722-smart-autotune.patch`): small-GMEM (`<= 1 MiB`) autotuner: 16-byte aligned `tile_gpu_data`, `ZPASS_DONE` underflow drops, separate GMEM/SYSMEM EMAs with Q8 mode-ratio normalization (`[1.0, 64]`) + `±12.5%` hysteresis, shared `VkRenderPass`/`VK_KHR_dynamic_rendering` accounting, `64`/`128` tile cutoffs removed, sparse-coverage direct-draw `vertex_count` + transient depth/stencil UBWC credit, `workload_gen`, `TU_AUTOTUNE_TRACE=1`, and zero-I/O `TU_AUTOTUNE_STATS=1`.
* **Patch 37** (`37-tu-driconf-nxnative.patch`): driconf rule selecting the `bandwidth` autotuner for Peanuts Native (`engine_name == "nxnative"`).
* **Patch 38** (`38-tu-draw-state-and-sysmem-fastpath.patch`): dirty-masked `tu_emit_draw_state`, inlined push-descriptor binding, merged `TU_DRAW_STATE_DESC_SETS`, cached `dyn_dirty`, and skip unnecessary LRZ flush on color-only passes.
* **Patch 39** (`39-ir3-a7xx-native-trig-and-mulhi.patch`): native A7xx trig (`IR3_TRIG_WA` toggle, error `<= 1.19e-07` up to `|x| <= 1e7`) and native `umul_high`/`imul_high` (`IR3_NO_NATIVE_MULHI` toggle, `1,048,625` pairs, `0` errors; both hashed into cache UUID).
* **Patch 40** (`40-ir3-a7xx-fast-fpow-and-const-pow.patch`): extends constant power repeated-squaring to `16.0`, `32.0`, and `64.0` for non-negative bases while preserving `pow(0, 0) == 1.0` and `NaN` for negative bases.
* **Patch 41** (`41-tu-a7xx-barrier-cche-and-wfi-opt.patch`): removes duplicate back-to-back `CP_WAIT_FOR_IDLE` after `TU_CMD_FLAG_CCHE_INVALIDATE` (`S1`: `100,000` iterations, `0` errors).
* **Patch 42** (`42-tu-cpu-draw-push-and-mt-fastpaths.patch`): direct Vulkan entrypoints, push-descriptor fast path with dedup, cached `draw_initiator_base`, 16-slot dynamic tiling/VSC cache, lock-free `tu6_lazy_init_vsc()` common path, and 16 MiB CS BO pool.
* **Patch 43** (`43-tu-a7xx-far-plane-depth-clamp.patch`): VS/pre-rasterization-only far-plane `gl_Position.z == gl_Position.w` rewrite (`w * (1 + 2^-20)`) with `gl_FragDepth` `[0, 1]` viewport-clamp preservation and user depth-clamp / static depth-bias bypass (`gl_FragCoord.z` reads `1.000001` on rewritten vertices).
* **Patch 44** (`44-tu-gpl-fast-cache-probe-and-lazy-rp-ctx.patch`): caches per-stage `nir_blake3` on `tu_graphics_lib_pipeline`, defers `nir_shader_clone()` past cache probes, clears `fdm_bin_patchpoints`, and lazily allocates `cmd->patchpoints_ctx`.
* **Patch 45** (`45-util-mesa-cache-db-multipart-fast-index-lookup.patch`): shared-mmap atomic `mesa_cache_gen`, lazy partition open + failure backoff reset, race-free `init_part()` pointer return, remap-before-retire wipe recovery, skipping unreadable/dead partitions in `entry_write()` & `select_victim_part()`, and in-memory index pre-filter.
* **Patch 46** (`46-tu-lazy-sparse-aliasing-barriers.patch`): tracks active sparse-aliased binds to skip redundant L2 barrier flushes when unused while preserving bit-exact coherency (`0/262,144` mismatches) when bound.
* **Patch 47** (`47-tu-submit-and-dynamic-rp-fastpaths.patch`): 16-slot `dynamic_gmem_cache`, inline `rp_entry_batch`, 1-in-4 steady-state sampling throttle, cached `approx_now_ns`, single-slot `kgsl_cached_submit`, primary CB `emitted_init_hw` boundary tracking, waiter-gated `timeline_cond`, and steady-state `vis_stream` mutex elision.
* **Patch 48** (`48-tu-stencil-lrz-per-draw.patch`): per-draw LRZ write disable for read-only opaque stencil draws, escalating to whole-pass disable on stencil writes, blending, or occlusion queries.
* **Patch 49** (`49-tu-ir3-skip-unneeded-safe-const-variant.patch`): raises standalone VS safe-const threshold to `256` vec4s, defers monolithic `safe_const_variant` until `> 512` const overflow, destroys `deferred_ir3[]` cleanly, and accounts for `empty_fs_fdm` on rasterizer-discard pipelines.
* **Patch 50** (`50-tu-bind-pipeline-static-dedup-and-push-template.patch`): fixes static-state ping-pong in `tu_CmdBindPipeline` / `tu6_draw_common()` and adds deduplication to `tu_update_push_descriptor_set_with_template<CHIP>()`.
* **Patch 56** (`56-fd722-blob.py`): applies `a722_raw_magic_regs` (37 entries, inherited from `sherft2607/turnip-adreno722-duo`), `enable_tp_ubwc_flag_hint = False`, and `QCTDD11168486 = True` to FD722.
* **Patch 57** (`57-fd722-duo.py`): read-only build guard verifying all FD722 and `a7xx_gen1` invariants.
* **Patch 58** (`58-tu-no-force-sample-interp.patch`): keeps `force_sample_shading` enabled under `sampleShadingEnable` and scopes `tu_no_force_sample_interp` to `^(Eden|yuzu|citron|sudachi|suyu)( .*)?$|^nxnative$` via driconf.
* **Patch 59** (`59-vk-android-release-fence-deferred.patch`): bounded monotonic condvar wait for deferred KGSL release signals (`MESA_VK_ANB_DEFERRED_WAIT_MS`, default `2000` ms) with soft fallback (`*pNativeFenceFd = -1`, `VK_SUCCESS`; never returns `VK_TIMEOUT`).
* **Patch 60** (`60-vk-android-nv21-p010.patch`): bit-30-tagged NV21 Cr/Cb swizzle support and Vulkan P010 format/view/plane mappings (bit-exact vs Qualcomm OEM alongside Patch 15).
* **Patch 61** (`61-tu-fix-vpc-strict-aliasing.patch`): fixes C++ strict-aliasing UB in `tu6_emit_vpc()` and `tu6_emit_blend_constants()`, enforced by the dual-build parity guard (`profiles/parity-guard-v14.7.log`).

</details>

<details>
<summary><strong>Runtime Environment Variables & Android Properties</strong> — click to expand</summary>

All features use safe defaults; no overrides are required for normal use.

| Variable / Property | Default | Effect |
| :--- | :---: | :--- |
| `TU_AUTOTUNE_ALGO` / `debug.mesa.tu.autotune.algo` | `bandwidth` (or `prefer_sysmem` for DXVK/vkd3d) | Upstream autotuner override (`bandwidth`, `prefer_sysmem`, `prefer_gmem`, `profiled`; read once per process) |
| `TU_AUTOTUNE_TRACE` | `0` | `1` logs per-frame autotune mode decisions (`sel`, `tiles`, `draws`, `verts`, `samples`, `sys_bw`, `gmem_bw`) |
| `TU_AUTOTUNE_STATS` | `0` | `1` logs one zero-I/O summary line at `~tu_autotune()` with in-run `switches_after40`, `samples_ok`, `samples_drop` |
| `TU_AUTOTUNE_ALWAYS_SAMPLE` | `0` | `1` disables 1-in-4 steady-state `ZPASS_DONE` throttling |
| `TU_KGSL_PRIORITY` | `-1` | KGSL context priority (`-1` = standard per-queue `LOW=12/MEDIUM=8/HIGH=4`; `0`–`15` overrides) |
| `TU_NO_PWR_CONSTRAINT` | `0` | `1` disables active-submit KGSL GPU power constraints (Patch 33) |
| `TU_FORCE_PWR_CONSTRAINT` | `0` | `1` forces GPU core `PWR_MAX` even on Peanuts Native (`nxnative`) |
| `TU_NO_SUPERPAGES` | `0` | `1` disables 2 MiB SMMU superpage alignment (Patch 32) |
| `TU_NO_LLC_COHERENT` | `0` | `1` disables `IOCOHERENT \| WRITEBACK` LLC promotion on GPU BOs |
| `TU_NO_BO_CACHE` | `0` | `1` disables 48 MiB GPU BO recycling cache (Patch 32) |
| `TU_NO_CS_BO_POOL` | `0` | `1` disables per-CB command-stream BO recycling pool (Patch 28) |
| `TU_NO_CACHED_DEDICATED` | `0` | `1` disables `HOST_CACHED` promotion on >= 64 KiB dedicated buffers (Patch 25) |
| `IR3_VS_PREAMBLE` | `0` | `1` re-enables vertex shader uniform preamble (Patch 26, hashed into cache UUID) |
| `IR3_NO_UBO_PREFETCH_PRIO` | `0` | `1` disables UBO prefetch priority over samplers (Patch 34, hashed into cache UUID) |
| `IR3_TRIG_WA` | `0` | `1` re-enables legacy A3xx–A6xx trig workaround on A7xx (Patch 39, hashed into cache UUID) |
| `IR3_NO_NATIVE_MULHI` | `0` | `1` disables native A7xx `umul_high`/`imul_high` (Patch 39, hashed into cache UUID) |
| `TU_FORCE_SAMPLE_INTERP` | `0` | `1` overrides Switch-emulator `tu_no_force_sample_interp` driconf opt-out (Patch 58) |
| `MESA_VK_ANB_DEFERRED_WAIT_MS` | `2000` | Maximum deferred Android release-fence wait bound in ms before soft fallback (`0` disables wait, Patch 59) |
| `MESA_SHADER_CACHE_DIR` / `MESA_SHADER_CACHE_DISABLE` | Auto (`/code_cache`) / `false` | Override Android disk shader cache path or disable caching (Patch 21) |

</details>

<details>
<summary><strong>Building From Source & Publishing a Gated Release</strong> — click to expand</summary>

All release pins (`MESA_REF`, NDK r29 clang/lld checksums, `ANDROID_MIN_API=30`, tracked `profiles/pgo_v147.profdata` + `MESA_REF`/`PATCHES_SHA256` binding, and gated `.so` / parity-guard pins) live in [`release-defaults.env`](release-defaults.env) and are sourced automatically by `turnip_builder.sh` and CI.

```bash
# Verify all 40 patch entries (39 applied + 1 read-only guard) apply with zero fuzz
BUILD_VERSION=14.7 PATCH_ONLY=1 bash turnip_builder.sh

# Build release Android AdrenoTools ZIP (pinned Mesa, NDK r29, Full LTO, static libzstd 1.5.7, tracked PGO)
BUILD_VERSION=14.7 bash turnip_builder.sh

# Optional: build a non-PGO development binary explicitly (requires ALLOW_NO_PGO=1)
BUILD_VERSION=14.7-nopgo ALLOW_NO_PGO=1 ANDROID_PGO=off bash turnip_builder.sh
```

Build overrides: `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, `ANDROID_LTO=full|thin|false`, `ANDROID_ZSTD=1|0`, `ANDROID_PGO=off|gen|<profdata>`, `ALLOW_NO_PGO=1`, `ALLOW_UNPINNED_PGO=1`, `ZIP_MTIME=<epoch>` (default `1765670400` = `2025-12-14T00:00:00Z`), `BUILD_TARGET=android|glibc|zink`.

* **GitHub Actions CI (`.github/workflows/turnip_builder.yml`)**: Enforces pinned `ANDROID_PGO_SHA256`, `ANDROID_PGO_MESA_REF`, `ANDROID_PGO_PATCHES_SHA256`, `ANDROID_GATED_SO_SHA256` (`15d33111...`), and `profiles/parity-guard-v14.7.log` (`PASS` banner + strict and `-fno-strict-aliasing` hashes; `tools/verify-driver.sh` in the external verification harness additionally rejects any `[FAIL]` line). Keep `glibc=false` for gated Android releases.
* **Manual publish of the locally gated zip** (when a GitHub runner's build path produces a different `.so` hash; note `origin` points to `sherft2607/turnip-adreno722-duo` and the fork remote is `fork` — always pass `--repo chendo24/turnip-adreno722-duo` and `--target <commit>`):
  1. Verify `<build_dir>` contains **no other `*.zip`** alongside `Turnip-Duo-v14.7.zip`, `build-info.env`, `android-info.env`, and `patches-base.txt`, and verify both `sha256sum <build_dir>/Turnip-Duo-v14.7.zip` (`99517ed0...`) and `unzip -p <build_dir>/Turnip-Duo-v14.7.zip libvulkan_freedreno.so | sha256sum` (`15d33111...`).
  2. Confirm `bash <harness>/tools/verify-driver.sh 14.7` passes `100%` with zero overrides.
  3. Confirm `git remote get-url fork` -> `chendo24/turnip-adreno722-duo`, commit, push `git push fork main`, record `<commit>` (`git rev-parse HEAD`), and confirm tag `14.7` does not exist yet (`git ls-remote --tags fork refs/tags/14.7`).
  4. Generate notes and publish targeting `<commit>`:
     * `OUT_DIR=<build_dir> python3 release_notes.py > RELEASE_NOTES.md`
     * `gh release create 14.7 <build_dir>/Turnip-Duo-v14.7.zip --repo chendo24/turnip-adreno722-duo --target <commit> --title "Turnip Duo v14.7" --notes-file RELEASE_NOTES.md`
  5. Download the uploaded asset back and verify its SHA-256 matches `99517ed07395cc3065f0da05774e44a90522328a433e6577b19155d9aa4df164`:
     * `gh release download 14.7 --repo chendo24/turnip-adreno722-duo -p Turnip-Duo-v14.7.zip -O /tmp/verify-Turnip-Duo-v14.7.zip && sha256sum /tmp/verify-Turnip-Duo-v14.7.zip`

</details>

---

## Credits & Licenses

* **Mesa Freedreno Project**: Mesa graphics development team (MIT License).
* **Base Patch Set**: `vauzi` (`sw` branch) and `WinNative-Emu` (IMapper5 / UBWC swapchain).
* **Adreno 722 Hardware Profiling, Patch 56 Magic Regs & Earlier Duo Releases**: `sherft2607`.
* **v8–v14.7 Maintainer, Upstream Rebases, Patches 20–61 (excluding Patch 56), PGO Toolchain & Device Testing**: `chendo24` with **Gemini Neon** (implementation, builds, harnesses, and on-device testing).
* **v14.7 Independent Audits & On-Device Benchmark Re-Check**: **Claude Mythos 5.2** (7 rounds of strict static/binary code auditing, defect discovery across memory, cache, WSI, autotuner, preemption, and strict-aliasing, plus independent 5-round on-device benchmark re-verification).
* See [LICENSE](LICENSE) for full repository and third-party license notices.
