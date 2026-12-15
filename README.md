# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Experimental Mesa Freedreno (Turnip) Vulkan driver fork for the **Retroid Pocket Duo (Qualcomm Adreno 722, Android 16)**, building on upstream Mesa and earlier work by `vauzi`, `WinNative-Emu`, and `sherft2607`.

> **Note:** Patches 20–61 (except Patch 56, inherited from `sherft2607/turnip-adreno722-duo`) were made with **Gemini Neon** (AI-assisted) and iteratively compiled, benchmarked, and tested directly on a Retroid Pocket Duo over USB. This is an unofficial experimental build — performance and compatibility vary by game, emulator, and thermals, and bugs may still occur. Do **not** report issues from this fork to upstream Mesa.

---

## Latest Release: Turnip Duo v14.7

* **Download**: [Turnip-Duo-v14.7.zip](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.7) (see the GitHub Release page for generated `.zip` and inner `libvulkan_freedreno.so` SHA-256 checksums)
* **Mesa Base**: Mesa `27.0.0-devel` commit [`dbfb907dbf0d`](https://gitlab.freedesktop.org/mesa/mesa/-/commit/dbfb907dbf0dcc32f49434c7d4d1ba81876ad280) (2026-12-13) · **Vulkan `1.4.370`**
* **Toolchain**: Android NDK r29 (`29.0.14206865`, `aarch64-linux-android35-clang` / `ld.lld`, `minApi 30` matching `LIBC_R`, tested on Android 16 / API 36), Full LTO (`--lto-O3`) + tracked 7-workload on-device PGO (`profiles/pgo_v147.profdata`, `454.8M` counts across `4,624` functions from `13` `.profraw` profiles, bound to `MESA_REF` + `PATCHES_SHA256`, `0` PGO hash-mismatch warnings in `build-14.7.log`), static hidden-visibility `libzstd 1.5.7`
* **Checks**: `67/67` `verify-driver.sh` checks PASS (`22/22` strict negative tests rejected, `OVERRIDES: none`) · bit-identical `libvulkan_freedreno.so` (`15d33111...`) and `Turnip-Duo-v14.7.zip` (`99517ed0...`) across clean + `CCACHE_DISABLE=1` builds on the same host and build path (Gate G2) · `34/34` Gate G1 asserted correctness & silicon suites PASS (`S1`–`S4` PASS; `0` failures, `2` INFO probes) · hardened strict vs `-fno-strict-aliasing` dual-build parity guard PASS (`34/34` G1 + `emu_vk_bench` + `peanuts_vk_bench`, proven to fail on pre-Patch-61) · `60/60` awake and `56/60` asleep G4 PASS with `0/200` switches across all sweeps and `1440p_geom_rp` synthetic regression eliminated (direct draws only) · `0 0 0 0 0 0 0 0` KGSL GPU faults across all final clean gate runs
* **Release Notes**: [release_notes/14.7.md](release_notes/14.7.md)

### What's Fixed in v14.7 (Highlights)

| Area | What Changed vs `v14.6` | Measured Result on Retroid Pocket Duo |
| :--- | :--- | :--- |
| **Second-Screen & UI Lag** *(Patch 33)* | Reverted the `v12.0`–`v14.6` hardcoded `TU_KGSL_PRIORITY=2` regression back to `-1` (standard per-queue `LOW=12 / MEDIUM=8 / HIGH=4`, matching Qualcomm OEM via KGSL ioctl spy) | Contended UI recovers from **`0.2 FPS` (starved)** to **`25.8–93.4 FPS`** across the four G7 modes (within ~4% of Qualcomm OEM in realistic 60 Hz; 2/10 saturated 60 Hz rounds dip to ~6 FPS) |
| **Preemption & Dual-Context State** *(Patches 20, 33, 47)* | Fixed A7xx `BIN_PREAMBLE` BV overwrite + added preventive BR guard; reset cross-context `RB_UNKNOWN_88F0` (`0x88f0`) and `0x88db` in static regs; added preventive `>256`-IB chunk-boundary alignment | `0/11,520` corrupted submits on `0x88f0` (vs `1,697/11,520` without the fix); `0` errors & `0` faults across a 52-second soak with **`28,098` live hardware preemptions** |
| **Autotuner Stability & High-Res / Geometry** *(Patches 36, 47)* | Fixed `tile_gpu_data` 16-byte alignment, A7xx sample underflow drops, separate GMEM/SYSMEM EMAs with `±12.5%` hysteresis, removed `64`/`128` tile cutoffs, and added sparse-coverage direct-draw `vertex_count` + transient-depth UBWC credit | **`0/200` mode switches** on all `60/60` sweep points; eliminated `28/80` 1080p MRT4 oscillation spikes (**p95 `-63.8%`**); **`-69.5%`** on 1440p MRT4; **`-50.8%`** on 4K MRT1; former `+148%` 1440p geometry regression eliminated (`60/60` awake, `56/60` asleep) |
| **Memory, Cache & WSI Safety** *(Patches 15, 16, 21, 32, 45, 59, 60)* | Bypassed BO recycle cache for `VK_EXT_zero_initialize_device_memory`; hashed all 4 `ir3` toggles into shader cache UUID; fixed `mesa_cache_db_multipart` wipe race + unreadable `part0` write loop; bounded deferred Android release-fence wait (2 s soft fallback); added bit-exact NV21/P010, grouped NV12-UBWC, and AIMapper5 bounds checks | `0/100` image + `0/20` buffer zero-init leaks; `7,500` concurrent cache wipes with `0` crashes; fresh-process cache HIT with `EACCES` `part0`; `0` channel diff vs OEM on NV12/NV21/P010; all 7 bounds-fault checks rejected |
| **Far-Plane, Eden Scope & Compiler UB** *(Patches 43, 58, 61)* | Made Patch 43 far-plane clamp VS-only with `gl_FragDepth` clamp preservation (`S4` PASS — `v14.6` failed `S4`); scoped `tu_no_force_sample_interp` to `"yuzu Emulator"` / Eden / `nxnative`; fixed `tu6_emit_vpc` C++ strict-aliasing UB + enforced dual-build parity guard | Bit-identical strict vs `-fno-strict-aliasing` hashes across all 34 G1 checks + benches (`0` faults; pre-Patch-61 failed with `VK_ERROR_DEVICE_LOST`); `minApi 30`, `16 KB` alignment, bit-identical G2 builds |

> **Known limits & experimental status (`v14.7`):**
> * **Live gameplay (*Breath of the Wild*):** On an earlier `v14.7` release candidate (`26f5f314`), *Mario Kart 8 Deluxe* (Sky-High Sundae — clean blue sky, no pink flicker) and *The Legend of Zelda: Link's Awakening* ran without issues, while *The Legend of Zelda: Breath of the Wild* hung once (`269` rate-limited kernel `GPU PAGE FAULT` lines printed across two runs on `26f5f314`; root cause not determined). On the final `15d33111` binary, preventive BR and chunk-boundary hardening were added and all synthetic/silicon/soak gates passed with zero KGSL faults and zero kernel page faults, but a multi-start live *Breath of the Wild* comparison against `v14.6` has not yet been completed.
> * **Autotuner limits:** Indirect draws do not add to `vertex_count`; passes with zero recorded samples yet (first frames / right after a workload reset) evaluate full `sparse_w`; and `> 25%` vertex-count drift can reset passes with changing instance counts/LOD (tracked for a future release).
> * **CPU recording trade-off:** Pure synthetic CPU command recording is about `2–6%` slower than `v14.6` in six synthetic rows due to the added correctness guards; GPU-bound frame totals remain within ~`1.5%`.

---

## Turnip Duo v14.7 Verification Summary (Synthetic Benchmarks & Stress Harnesses)

All measurements in this section are **synthetic Vulkan microbenchmarks and stress harnesses** run on one Retroid Pocket Duo (`Adreno 722`, `0x43020100`, Android 16) on the final `v14.7` release binary (`libvulkan_freedreno.so` `15d33111...`, `Turnip-Duo-v14.7.zip` `99517ed0...`, bit-identical across clean and `CCACHE_DISABLE=1` builds on the same host and path). Raw verification logs are kept in the maintainers' private audit archive (not committed to this public repository).

### 1. GPU Priority Regression Fix & Contention (`gate_g7_starve.log`, 5 Interleaved Rounds, Synthetic)

Versions `v12.0` through `v14.6` hardcoded `TU_KGSL_PRIORITY=2` (Patch 33, commit `fec591d`), placing games in KGSL ringbuffer 0 above Android's SurfaceFlinger compositor (RB1) and above normal second-screen UI contexts (RB2). `v14.7` reverts the default to `-1` (standard per-queue Vulkan priority `LOW=12`, `MEDIUM=8`, `HIGH=4`, verified via `IOCTL_KGSL_DRAWCTXT_CREATE` interception against Qualcomm OEM `1.3.284` / `512.800.73`).

Tested with `subs=16, inflight=3` in `sat` mode and `subs=1, inflight=2` in `real` mode, explicit saturation synchronization (`gpu_busy = 98.1%..99.0%`), `G7_DISPLAY_MODE=asleep`, per-run timestamps, and heavy-process throughput logged beside every UI run. Unloaded OEM UI baseline (`T5`): `high@120Hz` `118.4 FPS` (`0.0%` missed, `p50 = 1.64 ms`, `max = 2.37 ms`); `medium@60Hz` `59.7 FPS` (`0.0%` missed, `p50 = 1.65 ms`, `max = 2.90 ms`).

| Synthetic Load / UI Target | Driver | UI FPS med (mean) | UI p50 ms | Missed% med | Heavy FPS med | GPU busy% |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Saturated · `high@120Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `100.0%` | `5.67` / `5.67` | `99.0%` / `98.7%` |
| **Saturated · `high@120Hz`** | **`v14.7` (default `-1`)** | **`93.4 (93.0)`** | **`10.72`** | **`99.6%`** | **`5.53`** | **`99.0%`** |
| **Saturated · `high@120Hz`** | Qualcomm OEM (`1.3.284` / `512.800.73`) | `91.2 (91.7)` | `10.92` | `98.9%` | `5.31` | `99.0%` |
| **Saturated · `medium@60Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `100.0%` | `5.30` / `5.28` | `98.7%` / `99.0%` |
| **Saturated · `medium@60Hz`** | **`v14.7` (default `-1`)** | **`11.0 (9.0)`** | **`94.80`** | **`100.0%`** | **`5.28`** | **`99.0%`** |
| **Saturated · `medium@60Hz`** | Qualcomm OEM (`1.3.284` / `512.800.73`) | `10.6 (10.6)` | `99.41` | `100.0%` | `5.00` | `99.0%` |
| **Realistic · `high@120Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `100.0%` | `49.75` / `49.62` | `98.8%` / `98.5%` |
| **Realistic · `high@120Hz`** | **`v14.7` (default `-1`)** | **`49.4 (49.4)`** | **`20.26`** | **`100.0%`** | **`49.16`** | **`98.7%`** |
| **Realistic · `high@120Hz`** | Qualcomm OEM (`1.3.284` / `512.800.73`) | `46.9 (46.9)` | `21.71` | `100.0%` | `46.52` | `98.1%` |
| **Realistic · `medium@60Hz`** | `v14.6` / `v14.7 (prio=2)` | `0.2 (0.2)` / `0.2 (0.2)` | Starved (`n<20`) | `100.0%` | `48.73` / `48.60` | `98.6%` |
| **Realistic · `medium@60Hz`** | **`v14.7` (default `-1`)** | **`25.8 (25.7)`** | **`41.41`** | **`100.0%`** | **`48.39`** | **`98.6%`** |
| **Realistic · `medium@60Hz`** | Qualcomm OEM (`1.3.284` / `512.800.73`) | `26.9 (27.2)` | `43.05` | `100.0%` | `46.31` | `98.3%` |

Under `v14.6` and `v14.7 (TU_KGSL_PRIORITY=2)`, the UI was fully starved (`0.2 FPS`). Under `v14.7` default, UI throughput is within about 5% of Qualcomm OEM `1.3.284` (`512.800.73`) in realistic 60 Hz mode (about 4% below in this run, 4% above in the previous one); under full saturation at 60 Hz, `v14.7` fell to `5.9` and `5.6 FPS` (`STARVED`, `n < 20`) in 2 of 5 rounds in this run (`2` of `10` rounds total on `15d33111...`), where Qualcomm OEM held `10.4–10.8 FPS` (`0` GPU faults).

### 2. Synthetic Autotuner Ledger & Held-Out Sweeps (`gate_g8_interleaved_ledger.log`, `gate_g4_g5_g6_autotune_{asleep,awake}.log`, `gate_d1_heldout24.log`, `gate_d1_unseen12.log`)

| Synthetic Autotuner Workload (`n=80` fr/rd) | `v14.6` med / mean / p95 `[med min..max]` | `v14.7` med / mean / p95 `[med min..max]` | Result |
| :--- | :---: | :---: | :--- |
| **`1080p_mrt4_rp_qs035`** | `2.296 / 3.717 / 6.674 [2.282..2.417] ms` *(28/80 spikes/rd)* | `2.239 / 2.259 / 2.419 [2.224..2.396] ms` *(0/80 spikes/rd)* | Med FLAT (`-2.48%`); **mean `-39.23%`, p95 `-63.75%`**, spikes eliminated |
| **`1080p_mrt4_dyn_qs035`** | `2.221 / 2.241 / 2.415 [2.215..2.266] ms` | `2.242 / 2.264 / 2.395 [2.234..2.253] ms` | FLAT (`+0.95%`, `0/80` spikes) |
| **`1440p_mrt4_rp_qs035`** | `11.014 / 11.044 / 11.202 [10.937..11.113] ms` | **`3.355 / 3.401 / 3.723 [3.335..3.388] ms`** | **`-69.54%` med / `-69.20%` mean** (tile cutoffs removed) |
| **`4k_mrt1_rp_qs025`** | `7.430 / 7.464 / 7.618 [7.414..7.475] ms` | **`3.655 / 3.691 / 3.988 [3.642..3.665] ms`** | **`-50.81%` med / `-50.55%` mean** (cutoff raised past 64 / removed) |
| **`1440p_geom_rp`** *(4,096 tiny tris)* | `1.342 / 1.223 / 1.515 [1.333..1.345] ms` | **`1.344 / 1.216 / 1.485 [1.333..1.361] ms`** | **FLAT (`+0.15%` med / `-0.57%` mean / `-1.98%` p95)** (`D1` vertex + sparse-depth model; forced `G=1.619 / S=0.659 / D=0.651 ms`) |

Across the full 65-point literal sweeps (`gate_g4_g5_g6_autotune_asleep.log` and `gate_g4_g5_g6_autotune_awake.log`, `AT_FB=240`, `AT_SKIP=40`, in-run `TU_AUTOTUNE_STATS=1`), the autotuner recorded **`0/200` in-run mode switches on all `60/60` sweep points** (`samples_ok=66`, `samples_drop=0`), **`60/60` G4 PASS awake (`G4_FAIL_NAMES: NONE`)**, `56/60` G4 PASS asleep (all four asleep misses — `LOAD_1920_m1_d0_q0.05` `1.107x`, `LOAD_1920_m1_d1_q0.05` `1.114x`, `2560_m4_d1_q0.25` `1.106x`, and `G6_3840_m4_dc128` `1.126x` med / `1.016x` mean — selected the faster/same mode as forced best under asleep bimodal/stepped frame times and all four passed awake at `0.898x`–`1.054x`), `5/5` G4 PASS on `Test H` (`0.999x..1.001x`, `max/min = 1.01..1.05`), `4/4` PASS on History Independence, and PASS on `A6 PREEMPT_OPTIMIZE`.

* **Low-fill geometry (`D1` resolved in the synthetic sweep; direct draws only, `V7-5`)**: Adding per-pass `vertex_count` across the four direct draw entry points (`64 B/vertex * sparse_w` BV/VSC/BR binning overhead; indirect draws are not counted) and smooth sparse-coverage transient-depth UBWC/CCU credit eliminated all `8/8` former `1.38x–3.32x` 1-MRT low-fill regressions in the 24-point held-out sweep (`gate_d1_heldout24.log`: `19/24` PASS, `0/200` switches on all 24 points; `1440p_geom_rp` 5/5 repeats at `0.651` vs forced `0.659 ms` SYSMEM) and matched the faster forced mode on **`11/12`** completely unseen validation points by the log's labels (`gate_d1_unseen12.log`, `11/12` `<= 1.10x`, single `1.107x` asleep timing-variance miss on optimal GMEM, `12th` point `UN_1800p_m4_dc256_i32_dyn` passed at `0.986x` on a `1.1%` near-tie, `0/200` switches). See [release_notes/14.7.md](release_notes/14.7.md) for full details and autotuner limits (`V7-1`, `V7-2`, `V7-5`).

### 3. Held-Out PGO A/B & Interleaved `v14.6` vs `v14.7` Synthetic Suite (`gate_g8_heldout_pgo_ab.log`, `gate_g8_full_benches_v146_vs_v147.log`)

* **Held-out PGO A/B (`14.7-nopgo` vs final `v14.7`, 5 interleaved rounds on workloads excluded from PGO training)**: `BOTW_C_DYNRP_REC` **`-24.46%`** (`0.466 -> 0.352 ms`), `BOTW_D_FRAME_REC` **`-17.80%`** (`2.157 -> 1.773 ms`), `BOTW_D_SUBMIT_CPU` **`-17.82%`** (`0.769 -> 0.632 ms`), `BOTW_D_FRAME_TOTAL` **`-15.27%`** (`5.240 -> 4.440 ms`); `AF2_MT_RECORD_4T` (`-3.68%` med / `-5.44%` mean), `AF2_MT_ENC4T` (`-7.86%` med / `-10.20%` mean), `BOTW_C_DYNRP_TOTAL` (`-2.79%` med / `-3.65%` mean), and GPU-bound rows (`AF1`, `AF3`, `BOTW_A`) were flat within spread with **zero rows slower by `> 1%`**.
* **Full 5-round interleaved synthetic suite (`v14.6` vs final `v14.7`)**: Faster non-flat rows: `SW1_SHADER_COLD` **`-1.11%`** (`169.118 -> 167.246 ms`) and `BOTW_C_DYNRP_REC` **`-9.49%`** (`0.390 -> 0.353 ms`). CPU command recording is about `2–6%` slower than `v14.6` in six synthetic rows (`PN2_MK8D_ENC_CPU` `+4.42%` with non-overlapping ranges `[2.961..3.118]` vs `[3.182..3.195]` ms, `AF2_MT_ENC4T` `+5.78%`, `BOTW_D_FRAME_REC` `+3.90%`, `SW2_DRAW_STORM_CPU` `+3.05%`, `AF2_MT_RECORD_4T` `+2.65%`, `N3DS3_PICA_CPU` `+2.38%` med / `+3.00%` mean; plus `PN2_MK8D_TOTAL` `+4.46%` inside spread). GPU-bound totals (`PN1`, `SW2_TOTAL`, `SW3–4`, `N3DS1–2`, `N3DS3_TOTAL`, `N3DS4`, `MD1–2`, `AF1`, `AF3`, `BOTW_A`, `BOTW_C_DYNRP_TOTAL`, `BOTW_D_FRAME_TOTAL` `-1.20%`, `BOTW_D_SUBMIT_CPU`) are within about `1.5%` (except `MD1` `+1.94%` and `AF1` `+2.95%` inside spread).

### 4. Independently Re-Checked 5-Round Comparison: `v14.7` vs `v14.6` vs Qualcomm OEM (`1.3.284`)

Measured on one Retroid Pocket Duo (`taskset 80`, screen off, 5 interleaved rotated rounds per driver, 20–60 frames per test, `0` KGSL faults and `0` kernel `GPU PAGE FAULT` lines). **Method disclosure:** this is this fork's own synthetic suite; `duo_vk_bench`, `emu_vk_bench`, `peanuts_vk_bench`, and `msaa_def_bench` are in `v14.7`'s PGO training set, while `allfronts_vk_bench` and `test_v145_botw` are held out. Values are **median `[min..max]`** (synthetic only — not real-game FPS).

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

* **Summary of this comparison**: `v14.7` and `v14.6` are equally fast in this suite (`v14.7` compiles shaders about `1%` faster; `v14.6` records about `2%` faster in `PN2`), while `v14.7` fixes the `S4` far-plane case that `v14.6` fails (alongside the G7 priority regression, preemption/RB2 resets, autotuner oscillation/1440p/4K fixes, and memory/cache/WSI fixes above). Against Qualcomm OEM `1.3.284`, `v14.7` shows similar GPU throughput, about `1.4–1.5x` higher throughput in draw-heavy tests (`1.8–4x` less recording CPU; `PN` runs a 9/11 fallback path on OEM), `2–2.4x` faster cold shader compilation, and `3.3x` faster 64 MiB compute/SMMU execution. Screen-on rounds gave the same picture.

---

## Visual Regression Reference (Mario Kart 8 Deluxe — Sky-High Sundae, Historical `v14.3` vs `v14.5`)

| Before (`Turnip Duo v14.3` — far-plane 1-ULP depth loss) | After (`Turnip Duo v14.5` — Patch 43 far-plane fix) |
| :---: | :---: |
| ![Sky-High Sundae before fix on Turnip Duo v14.3](assets/screenshots/mk8d-sky-high-sundae-before-v14.3.jpg) | ![Sky-High Sundae after fix on Turnip Duo v14.5](assets/screenshots/mk8d-sky-high-sundae-after-v14.5.jpg) |
| *Flickering salmon-pink skybox triangles* | *Clean blue sky after Patch 43* |

> Single-session live gameplay benchmark tables from earlier pre-audit releases (`v14.3`–`v14.6`) have been removed from this README under the v14.7 audit's archived-log rules. Patch 43's far-plane `EQUAL`, `gl_FragCoord.xy`, both GPL <-> monolithic directions, `gl_FragDepth` clamp preservation (`n4`), and D24/D32 dynamic depth-bias bounds are covered by Gate G1 on `v14.7` (with documented `gl_FragCoord.z = 1.000001` above `maxDepth`). In live spot-checks on the Retroid Pocket Duo (Peanuts Native) on an earlier `v14.7` candidate (`26f5f314`), *Mario Kart 8 Deluxe* (Sky-High Sundae — clean blue sky, no pink flicker) and *The Legend of Zelda: Link's Awakening* ran without issues, while *The Legend of Zelda: Breath of the Wild* hung once (`269` rate-limited kernel `GPU PAGE FAULT` lines printed across two runs on `26f5f314`; root cause not determined). On the final `v14.7` binary (`15d33111`), preventive BR and `>256`-IB chunk-boundary hardening were added and all synthetic/silicon/soak gates passed with zero faults, while a multi-start live *Breath of the Wild* comparison against `v14.6` has not yet been completed (released by owner decision as an experimental build).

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

* **Why `TU_DEBUG=forcecb` (Concurrent Binning) stays OFF by default (and is unsupported)**: On-device Moving-Z testing reproduced an A722 issue in this build with `TU_DEBUG=forcecb` where double-buffered `FD_LRZ_FLIP` leaves stale LRZ across SYSMEM→GMEM transitions, over-culling geometry moving farther away to clear color (`0xff1a120d`), and Patch 33's `V3-4` preemption fix does not support `forcecb`.

---

## Release History (`v10.0` → `v14.7`)

> Earlier release notes (`v10.0`–`14.6`) are preserved for historical reference with audit banners noting superseded pre-audit claims and the `v12.0`–`v14.6` `TU_KGSL_PRIORITY=2` regression.

| Version | Highlights | Notes |
| :---: | :--- | :--- |
| **[v14.7](release_notes/14.7.md)** | Reverts `v12.0`–`v14.6` `TU_KGSL_PRIORITY=2` regression back to `-1` (verified via KGSL ioctl spy against OEM `1.3.284`), fixes A7xx `BIN_PREAMBLE` BV overwrite (+ preventive `CP_COND_REG_EXEC(THREAD_MODE \| BR)` guard, no failure reproduced) and `RB_UNKNOWN_88F0` (`0x88f0`) / `RB_RESOLVE_SYSTEM_BUFFER_ARRAY_PITCH` (`0x88db`, `p2`) cross-context RB2 GMEM resets (Patch 33), adds preventive >256-IB chunk-boundary alignment to primary CBs that emitted `tu_init_hw()` (`p1`, no failure reproduced, Patch 20/47), fixes autotuner `tile_gpu_data` 16B alignment / underflow drop / separate EMAs / hysteresis / sparse-coverage `vertex_count` (direct draws only, `V7-5`) + transient-depth UBWC credit (`D1` resolved in the synthetic sweep, eliminating the `+148%` `1440p_geom_rp` and all `8/8` 1-MRT regressions, `60/60` awake and `56/60` asleep G4 PASS, `0/200` switches, Patch 36/47), adds bounded monotonic release-fence wait with soft fallback (Patch 59), moves Patch 43 far-plane clamp to VS-only with `gl_FragDepth` clamp preservation (`n4`), fixes `mesa_cache_db_multipart` wipe race (`V4-2`/`n1`/`n2`) and unreadable-part0 write-loop gap (`p10`, Patch 45), adds NV21/P010 + grouped NV12-UBWC (`n5`) + AIMapper5 bounds checks (`n6`/`p11`), scopes Patch 58 to real `"yuzu Emulator"` (`V4-1`), fixes `tu6_emit_vpc` strict-aliasing UB + hardened parity guard (`u1`/`u4`, Patch 61), pins PGO + gated `.so` hash in `release-defaults.env`, and passes `34/34` Gate G1 + bit-identical `.so` & `.zip` Gate G2 + `67/67` (`22/22` negative) Gate G3 + 52-second stability soak with `0` KGSL GPU faults | [14.7.md](release_notes/14.7.md) |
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

## Emulator Notes

* **Peanuts Native (`nxnative` — Nintendo Switch)**: Patch 37 selects Patch 36's `bandwidth` autotuner for `nxnative`; Patch 33 defers GPU core `PWR_MAX` to Peanuts Native's own dynamic KGSL clock-floor governor; Patch 46 skips redundant sparse-aliasing L2 barrier flushes when no sparse-aliased resource is bound.
* **Eden / Citron / Sudachi / Suyu (Nintendo Switch)**: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15) + UBWC swapchain usage (Patch 16), and Switch-emulator-scoped `tu_no_force_sample_interp` matching `"yuzu Emulator"` and `"nxnative"` via driconf regex (Patch 58).
* **Azahar (Nintendo 3DS)**: Per-draw read-only stencil LRZ (Patch 48) and static-state / push-template fast paths (Patch 50).
* **Cemu (Nintendo Wii U)**: Highest bank bit `15` queried cleanly from KGSL at runtime.
* **DXVK / vkd3d**: Remain on upstream `prefer_sysmem` by default; upstream `TU_AUTOTUNE_ALGO` / `debug.mesa.tu.autotune.algo` (read once per process) allows A/B testing without rebuilding.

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

* **Peanuts Native Settings**: Select **`Turnip Duo v14.7`**, keep default memory mode (no `TU_DEBUG` override needed), **`Upscaler: SGSR1`**, **`Background pipelines: On`**.
* **Eden Settings**: Graphics Accuracy `Normal`, VSync `Mailbox` / `FIFO Relaxed`, Window Adapting Filter `Bilinear`.

---

## Architecture, Binary Verification & Patch Stack (v14.7)

Built on upstream Mesa `27.0.0-devel` pinned to commit `dbfb907dbf0d` (2026-12-13, Vulkan `1.4.370`), using **Android NDK r29 (`29.0.14206865`, `aarch64-linux-android35-clang` + `ld.lld`, `minApi 30` matching `LIBC_R`, tested on Android 16 / API 36)** with:
* **Whole-Program Full LTO** (`ANDROID_LTO=full`, `-Wl,-O3,--lto-O3,--icf=safe,--gc-sections`)
* **Tracked 7-Workload On-Device PGO** (`profiles/pgo_v147.profdata`, `454.8M` counts across `4,624` functions from `13` `.profraw` profiles; pinned and hash-checked against `MESA_REF` and `PATCHES_SHA256` via `release-defaults.env`; `0` PGO hash-mismatch warnings in `build-14.7.log`; `allfronts_vk_bench`, `test_v145_botw`, and `at_audit` strictly held out)
* **Static hidden-visibility `libzstd 1.5.7`** (`-Dzstd=enabled -Dshader-cache-max-size=4G`)
* **Q7790 ARMv8.6-A CPU ISA**: `-march=armv8.6-a+dotprod+fp16 -mtune=cortex-a720 -fno-semantic-interposition -fno-plt -fomit-frame-pointer -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections`

| Binary Quality Gate (`gate_g2_reproducibility_final.log`, `gate_g3_verify.log`, `gate_g1_correctness.log`, `profiles/parity-guard-v14.7.log`) | Verified v14.7 Result |
| :--- | :--- |
| **`verify-driver.sh 14.7` + Strict Negative Suite** | `67/67` checks PASS (`OVERRIDES: none`) · `22/22` negative tests rejected with exact target `[FAIL]` lines (`39` applied + `1` read-only guard `57-fd722-duo.py`, `0` fuzz) |
| **Build Reproducibility (Gate G2, `n20`)** | Bit-identical `libvulkan_freedreno.so` (`15d33111...`) **and** `Turnip-Duo-v14.7.zip` (`99517ed0...`) across clean Run 1 and `CCACHE_DISABLE=1` Run 2 on the same host and build path |
| **Binary Size (`libvulkan_freedreno.so` / ZIP)** | `10,422,680` B / `3,368,552` B |
| **Inlined ARMv8.1 LSE Atomics / Outline Helpers** | `554` inlined / `0` outline helpers |
| **ARMv8.3 RCPC `ldapr` Acquire Loads** | `321` |
| **SVE Instructions** | `0` (safe on Q7790 Cortex-A720/A520) |
| **`bl` Call Sites / `@plt` Stubs** | `32,087` `bl` · `1,358` `@plt` |
| **Android 16 ELF Alignment & ABI Hygiene** | `16 KB` `PT_LOAD` · `0` extra `NEEDED` libs · only `HMI` exported · `minApi 30` (`LIBC_R`) · stripped & non-instrumented · all `37/37` FD722 `magic_raw` pairs checked |
| **Gate G1 On-Device Correctness & Silicon Suite** | `34/34` ASSERTED PASS (`EXPECTED=34`, `0` failures, `2` INFO probes, `0 0 0 0 0 0 0 0` KGSL GPU faults) |
| **V3-5 / V4-5 Strict vs `-fno-strict-aliasing` Parity Guard** | PASS (`u1` build-metadata parity verified + `34/34` G1 + `emu_vk_bench` + `peanuts_vk_bench` on both builds, bit-identical `S4`/`S7`/`S8`/`MRT4` render hashes, `0` faults; proven to fail on `14.7-v45-pre61`; enforced by `verify-driver.sh` and CI) |

### Active Patches (`patches/` — 40 Entries: 39 Applied + 1 Read-Only Guard, All Zero-Fuzz)

See also [patches/README.md](patches/README.md) for the patch directory layout and quick index.

* **Patch 01** (`01-u_gralloc-always-use-ubwc-detection.patch`): fallback UBWC flag detection on Qualcomm gralloc handles without `'gmsm'` magic (bypassed when aimapper loads).
* **Patch 15** (`15-wn-add-aimapper-gralloc.py` + `aimapper/u_gralloc_aimapper.c`): Android 16 IMapper5 stable-C SP-HAL gralloc backend. Validates `SMT_ALLOCATION_SIZE` bounds on `offsetInBytes`, `strideInBytes`, `totalSizeInBytes`, and `offset + total_size` (`m6`/`n6`/`p11`), collapses single-plane QTI UBWC `(data, meta)` and 4-plane grouped `NV12(VID_ENC_UBWC)` layouts (`n5`), normalizes QTI P010 layouts alongside Patch 60, and removes the non-upstream collective copyright line (`p5`).
* **Patch 16** (`16-wn-add-ubwc-swapchain-usage.py`): requests UBWC-compressed swapchain allocations via Qualcomm's vendor AHB usage bit (`0x10000000`) on non-CPU-accessible, non-storage allocations, and withholds UBWC on `MUTABLE_FORMAT` swapchains unless a format list proves UBWC compatibility (e.g., UNORM + SRGB).
* **Patch 20** (`20-kgsl-chunk-large-submits.patch`): splits large KGSL IB-list submissions into sequential <=256-IB chunks aligned at recorded primary command-buffer boundaries that actually emitted `tu_init_hw()` (`emitted_init_hw` + `tu_submit_mark_boundary()`, preventive hardening addressing `p1` — no failure was reproduced), avoiding splits before driver-inserted suspended dynamic-rendering CBs or internal helper command streams (a single primary CB exceeding 256 IB1s still falls back to a raw 256-IB split).
* **Patch 21** (`21-android-shader-disk-cache.patch`): enables Mesa's Vulkan shader disk cache by default on Android (`DISK_CACHE_DATABASE` / `mesa_cache_db_multipart`, 4 GiB cap with static `libzstd 1.5.7`), preferring `/code_cache` with `/proc/self/cmdline` fallback, mid-run wipe (`ENOENT`) recovery, and storing all four `ir3` toggle switches in `compiler_options` hashed into the cache UUID.
* **Patch 22** (`22-tu-dedup-vertex-buffers.patch`): skips redundant `sub_cs` draw-state writes in `tu_CmdBindVertexBuffers2` when bound `(base, size)` ranges are unchanged while always applying dynamic `pStrides`.
* **Patch 23** (`23-tu-dedup-push-consts-and-desc-sets.patch`): deduplicates unchanged push constants and descriptor-set bindings with full invalidation across reset, begin, descriptor buffer updates, and `vkCmdExecuteCommands`.
* **Patch 24** (`24-tu-suballoc-bo-pool.patch`): 4-slot bounded best-fit BO recycle cache on `tu_suballocator` with `*fence = 0` cleared after allocation for `SIMULTANEOUS_USE_BIT` command buffer safety.
* **Patch 25** (`25-tu-cached-dedicated-buffers.patch`): promotes non-shareable, non-WSI, non-replayable dedicated `HOST_VISIBLE | HOST_COHERENT` allocations >= 64 KiB to `HOST_CACHED` on IO-coherent writeback SoCs.
* **Patch 26** (`26-ir3-no-vs-preamble.patch`): disables single-thread uniform-math `ir3_nir_opt_preamble` on `MESA_SHADER_VERTEX` by default (toggled via `IR3_VS_PREAMBLE`, hashed into cache UUID).
* **Patch 27** (`27-tu-dedup-bind-pipeline.patch`): deduplicates redundant graphics and compute `tu_CmdBindPipeline` calls when draw states are live and no precompiled static state was overwritten.
* **Patch 28** (`28-tu-cs-bo-pool.patch`): aligns `tu_cs_add_bo()` to Android 16 16 KB page capacity and adds a bounded per-device read-only CS BO pool.
* **Patch 29** (`29-ir3-matrix-reassoc-chain.patch`): loops `nir_opt_reassociate_matrix_mul` with `nir_opt_dce` + `nir_opt_cse` across both draw and binning vertex shaders so both stay aligned.
* **Patch 30** (`30-tu-z-mutable.py`): keeps `DRM_FORMAT_MOD_QCOM_COMPRESSED` swapchain images tiled (`TILE6_3`) while leaving game-internal mutable image handling upstream.
* **Patch 31** (`31-kgsl-submit-sync-fastpath.patch`): borrows the single wait syncobj in `kgsl_queue_submit()` for `wait_count <= 1` without extra `fcntl`/`close` syscalls.
* **Patch 32** (`32-kgsl-superpages-and-llc.patch`): requests 2 MiB SMMU alignment (`21u << KGSL_MEMALIGN_SHIFT`), enables IO-coherent writeback LLC flags on `>= 64 KiB` app GPU BOs, and adds a bounded 48 MiB GPU BO recycle cache that bypasses recycling for `VK_EXT_zero_initialize_device_memory` allocations and keeps cached bytes accounted in `VK_EXT_memory_budget`.
* **Patch 33** (`33-kgsl-vk-context-prio-pwr-and-preempt.patch`): sets `KGSL_CONTEXT_TYPE_VK` + `KGSL_CONTEXT_NO_SNAPSHOT`, drops `KGSL_CONTEXT_SAVE_GMEM`, restores default `TU_KGSL_PRIORITY=-1` (standard per-queue `LOW=12/MEDIUM=8/HIGH=4` priority mapping, verified via KGSL ioctl spy against OEM `1.3.284`), applies thermally-bounded active-submit GPU power constraints (deferring GPU `PWR_MAX` on `nxnative`, skipping on `LOW` queues, never touching `KGSL_PROP_PWRCTRL`), fixes the A7xx `BIN_PREAMBLE` BV `CP_SET_AMBLE` overwrite + guards BR-only `emit_rb_ccu_cntl()` / `tu7_emit_tile_render_begin_regs()` inside `CP_COND_REG_EXEC(THREAD_MODE | BR)` on `A7XX` + restores `SP_UPDATE_CNTL`/`tu_init_hw_rp()`, keeps per-tile `tu7_emit_tile_render_begin_regs<CHIP>()` on `A7XX+` as defense-in-depth, and resets `RB_UNKNOWN_88F0` (`0x88f0`) and `RB_RESOLVE_SYSTEM_BUFFER_ARRAY_PITCH` (`0x88db`, `p2`) on `CHIP <= A7XX` in `tu6_init_static_regs()`.
* **Patch 34** (`34-ir3-a722-ubo-prefetch-priority.patch`): prioritizes UBO descriptor prefetches on small `a7xx_gen1` (`max_prefetches <= 8`) prefetch tables (toggled via `IR3_NO_UBO_PREFETCH_PRIO`, hashed into cache UUID).
* **Patch 35** (`35-tu-pipeline-suballoc-and-zstd-fast.patch`): expands `pipeline_suballoc` to 512 KiB, sets `ZSTD_COMPRESSION_LEVEL=1`, and skips inactive/const-less stages in const emission.
* **Patch 36** (`36-tu-a722-smart-autotune.patch`): small-GMEM (`<= 1 MiB`) autotuner fixes: aligns `tile_gpu_data::samples_start`/`samples_end` to 16 bytes for `RB_SAMPLE_COUNTER_BASE`, keeps upstream `tu_pass.cc` clear bandwidth accounting, drops per-tile `ZPASS_DONE` samples (`std::nullopt`) on `a7xx_gen1` unsigned underflow, tracks separate GMEM and SYSMEM EMAs with Q8 mode-ratio normalization (`[1.0, 64]`, `p3`, verified up to `31.88x` on Adreno 722 overdraw) and `+-12.5%` switching hysteresis, excludes mode-switch transitions from the workload step detector, shares accounting between `VkRenderPass` and `VK_KHR_dynamic_rendering`, drops the `64`/`128` tile cutoffs, adds a sparse-coverage (`[1/4, 1/3]` of `pass_pixel_count`, zero at dense coverage) per-pass `vertex_count` (`64 B/vertex * sparse_w`) and transient depth/stencil UBWC/CCU credit (`D1`), applies empirical heuristic binning/occlusion/barrier overhead estimates, adds `workload_gen` tracking, and adds `TU_AUTOTUNE_TRACE=1` (with `verts=`) and zero-I/O `TU_AUTOTUNE_STATS=1`.
* **Patch 37** (`37-tu-driconf-nxnative.patch`): driconf rule selecting the `bandwidth` autotuner for Peanuts Native (`engine_name == "nxnative"`).
* **Patch 38** (`38-tu-draw-state-and-sysmem-fastpath.patch`): guards `tu_emit_draw_state<CHIP>()` with its dirty mask, inlines push-descriptor binding, merges `TU_DRAW_STATE_DESC_SETS`, caches `dyn_dirty`, and skips unnecessary LRZ flush on color-only passes (pixel-exact vs `nolrz` in `S7`).
* **Patch 39** (`39-ir3-a7xx-native-trig-and-mulhi.patch`): skips legacy A3xx–A6xx trig workarounds on `gen >= 7` (explicit `WA=0` vs `WA=1` max abs diff `2.80e-05 <= 1e-4` in `S2`; native error `<= 1.19e-07` up to `|x| <= 1e7` and `4.86e-06` at `|x| = 1e10`, degrading for `|x| >= 1e20`) and emits native A7xx `umul_high`/`imul_high` with `ir3_valid_flags()` / `ir3_cp` guards (`S3`: `1,048,625` integer pairs, `0` errors; toggles hashed into cache UUID).
* **Patch 40** (`40-ir3-a7xx-fast-fpow-and-const-pow.patch`): extends constant power repeated-squaring to `16.0`, `32.0`, and `64.0` for non-negative bases while preserving `pow(0, 0) == 1.0` and `NaN` for negative bases (verified in `C13` + `c13_pow_disasm.log`).
* **Patch 41** (`41-tu-a7xx-barrier-cche-and-wfi-opt.patch`): removes duplicate back-to-back `CP_WAIT_FOR_IDLE` after `TU_CMD_FLAG_CCHE_INVALIDATE` (`S1`: `100,000` compute-write/barrier/texelFetch iterations, `0` errors).
* **Patch 42** (`42-tu-cpu-draw-push-and-mt-fastpaths.patch`): direct Vulkan entrypoints, push-descriptor fast path with dedup, cached `draw_initiator_base`, 16-slot dynamic tiling/VSC cache, lock-free `tu6_lazy_init_vsc()` common path, and 16 MiB CS BO pool.
* **Patch 43** (`43-tu-a7xx-far-plane-depth-clamp.patch`): eliminates Adreno 722 far-plane 1-ULP depth loss on unconditional `gl_Position.z == gl_Position.w` skybox shaders using a VS/pre-rasterization-only decision (`w * (1 + 2^-20)`, independent of `gl_FragCoord` and `LIBRARY_BIT`; note `gl_FragCoord.z` reads `1.000001` above `maxDepth`), keeps `[0, 1]` viewport clamping when FS writes `gl_FragDepth` (`n4`), and bypasses when user depth clamp or static depth bias is enabled (verified in `C5`/`S4`/`test_c5_v3_parity`; dynamic depth bias error bounded to `<= 16.0` D24 steps — with `-1..-16` D24 biases having no effect on rewritten vertices — and `<= 9.54e-7` / 16 ULP on D32).
* **Patch 44** (`44-tu-gpl-fast-cache-probe-and-lazy-rp-ctx.patch`): caches per-stage `nir_blake3` on `tu_graphics_lib_pipeline`, defers `nir_shader_clone()` past cache probes, unconditionally clears `fdm_bin_patchpoints`, and lazily allocates `cmd->patchpoints_ctx`.
* **Patch 45** (`45-util-mesa-cache-db-multipart-fast-index-lookup.patch`): shared-mmap atomic generation page (`mesa_cache_gen`) + lazy partition opening with terminal failure backoff and clean-open counter reset (`n2`) + race-free `init_part()` pointer return (`V4-2`) + remap-before-retire mid-run cache wipe recovery (`n1`, `ENOENT` + `stat()`) + skipping unreadable/dead partitions in `entry_write()` and `select_victim_part()` (`p10`, verified with `EACCES` `part0` and fresh-process disk cache HIT) + in-memory index pre-filter on `mesa_cache_db_multipart`.
* **Patch 46** (`46-tu-lazy-sparse-aliasing-barriers.patch`): tracks active sparse-aliased binds at create/destroy to skip redundant L2 barrier flushes when unused while preserving bit-exact coherency (`0/262,144` mismatches) when bound.
* **Patch 47** (`47-tu-submit-and-dynamic-rp-fastpaths.patch`): 16-slot `dynamic_gmem_cache`, inline `rp_entry_batch` array, 1-in-4 steady-state sampling throttle, cached `approx_now_ns`, lock-free single-slot `kgsl_cached_submit` buffer pool, primary CB `emitted_init_hw` boundary tracking for Patch 20 (`V4-4`/`p1`), waiter-gated `timeline_cond`, and steady-state `vis_stream` mutex elision.
* **Patch 48** (`48-tu-stencil-lrz-per-draw.patch`): per-draw LRZ write disable for read-only opaque stencil draws, escalating to whole-pass disable on stencil writes, blending, or occlusion queries (pixel-exact vs `nolrz` in `S8`).
* **Patch 49** (`49-tu-ir3-skip-unneeded-safe-const-variant.patch`): raises standalone VS safe-const threshold to `256` vec4s, defers monolithic `safe_const_variant` until `> 512` const overflow, destroys `deferred_ir3[]` before `ralloc_free(mem_ctx)`, and accounts for `empty_fs_fdm` vs `empty_fs` on rasterizer-discard pipelines (`S12` + `S12-FDM`: `VS=508 FS=4 sum=512`).
* **Patch 50** (`50-tu-bind-pipeline-static-dedup-and-push-template.patch`): fixes static-state ping-pong in `tu_CmdBindPipeline` / `tu6_draw_common()` (preserving dynamic viewport overrides in `S9`) and adds deduplication to `tu_update_push_descriptor_set_with_template<CHIP>()`.
* **Patch 56** (`56-fd722-blob.py`): applies `a722_raw_magic_regs` (37 entries, inherited from `sherft2607/turnip-adreno722-duo`), `enable_tp_ubwc_flag_hint = False`, and `QCTDD11168486 = True` to FD722.
* **Patch 57** (`57-fd722-duo.py`): read-only build guard verifying all FD722 and `a7xx_gen1` invariants.
* **Patch 58** (`58-tu-no-force-sample-interp.patch`): keeps per-sample FS execution (`force_sample_shading`) enabled everywhere under `sampleShadingEnable` and scopes `tu_no_force_sample_interp` to `^(Eden|yuzu|citron|sudachi|suyu)( .*)?$|^nxnative$` via driconf (`V4-1`, verified with `"yuzu Emulator"`, `"Eden"`, and `"my_Eden_app"`).
* **Patch 59** (`59-vk-android-release-fence-deferred.patch`): waits on a monotonic condition variable (`u_cnd_monotonic`) for deferred KGSL release signals up to `MESA_VK_ANB_DEFERRED_WAIT_MS` (default `2000` ms, polled in `<= 50` ms chunks, waiting up to 2 s per frame while the signal is held), maps non-timeout condvar failures to `VK_ERROR_UNKNOWN`, and falls back softly (`*pNativeFenceFd = -1`, `VK_SUCCESS`) if the bound expires (`V4-7`/`p4`, verified across two consecutive presents while unsignaled; never returns `VK_TIMEOUT`).
* **Patch 60** (`60-vk-android-nv21-p010.patch`): adds bit-30-tagged NV21 (`HAL_PIXEL_FORMAT_YCrCb_420_SP`) Cr/Cb swizzle support and Vulkan P010 format/view/plane mappings (bit-exact vs Qualcomm OEM in `3A` alongside Patch 15 across NV21, NV12, filled NV12-UBWC, and 16-bit P010).
* **Patch 61** (`61-tu-fix-vpc-strict-aliasing.patch`): fixes C++ strict-aliasing UB in `tu6_emit_vpc()` (`sp_out`/`sp_vpc_dst` direct `uint32_t` bit-packing) and `tu6_emit_blend_constants()` (`memcpy`), paired with the hardened dual-build parity guard (`tools/run-v35-parity-guard.sh` in the local verification harness outside this repo, enforced by `verify-driver.sh` and CI via tracked `profiles/parity-guard-v14.7.log`).

---

## Runtime Environment Variables & Android Properties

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

---

## Installation

1. Open the [Releases](https://github.com/chendo24/turnip-adreno722-duo/releases) section of this repository.
2. Download `Turnip-Duo-v14.7.zip`.
3. Open your emulator (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**, **Azahar**, **Cemu**).
4. Import the `.zip` in the GPU Driver Manager and select **Turnip Duo v14.7**.

---

## Building From Source

All release pins (`MESA_REF`, NDK r29 clang/lld checksums, `ANDROID_MIN_API=30`, tracked `profiles/pgo_v147.profdata` + `MESA_REF`/`PATCHES_SHA256` binding, and gated `.so` / parity-guard pins) live in [`release-defaults.env`](release-defaults.env) and are sourced automatically by `turnip_builder.sh` and CI.

```bash
# Verify all 40 patch entries (39 applied + 1 read-only guard) apply with zero fuzz
BUILD_VERSION=14.7 PATCH_ONLY=1 bash turnip_builder.sh

# Build release Android AdrenoTools ZIP (uses pinned Mesa, NDK r29, Full LTO, static libzstd 1.5.7, and tracked PGO profile)
BUILD_VERSION=14.7 bash turnip_builder.sh

# Optional: build a non-PGO development binary explicitly (requires ALLOW_NO_PGO=1)
BUILD_VERSION=14.7-nopgo ALLOW_NO_PGO=1 ANDROID_PGO=off bash turnip_builder.sh
```

Build overrides: `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, `ANDROID_LTO=full|thin|false`, `ANDROID_ZSTD=1|0`, `ANDROID_PGO=off|gen|<profdata>`, `ALLOW_NO_PGO=1`, `ALLOW_UNPINNED_PGO=1` (overrides `ANDROID_PGO_MESA_REF`/`ANDROID_PGO_PATCHES_SHA256` binding for development/ablation builds only), `ZIP_MTIME=<epoch>` (default `1765670400` = `2025-12-14T00:00:00Z` for deterministic zip member timestamps), `BUILD_TARGET=android|glibc|zink`.

### Publishing a Gated Release (`p8`)

The verification and dual-build parity guard scripts (`tools/verify-driver.sh`, `tools/run-v35-parity-guard.sh`) live in the local build/test harness outside this repository (and are archived with each audit return package).

* **GitHub Actions CI (`.github/workflows/turnip_builder.yml`)**: Enforces pinned `ANDROID_PGO_SHA256`, `ANDROID_PGO_MESA_REF`, `ANDROID_PGO_PATCHES_SHA256`, `ANDROID_GATED_SO_SHA256` (`15d33111...`), and `profiles/parity-guard-v14.7.log` (`PASS` banner + strict and `-fno-strict-aliasing` hashes; `tools/verify-driver.sh` additionally rejects any `[FAIL]` line). Keep `glibc=false` when publishing Android releases — enabling `glibc=true` builds an ungated `.tzst` package that is not covered by the Android device gates.
* **Manual publish of the locally gated zip (required if a GitHub runner's build path produces a different `.so` hash)**: Because reproducibility is verified on the same host and build path, CI refuses to publish if its runner's `.so` differs from `ANDROID_GATED_SO_SHA256`. In that case, publish the locally gated `<build_dir>/Turnip-Duo-v14.7.zip` directly (note: in this working copy, `origin` points to `sherft2607/turnip-adreno722-duo` and the owner's fork remote is `fork` — always pass `--repo chendo24/turnip-adreno722-duo` and `--target <commit>`):
  1. Verify the gated zip and its inner `.so` from the same `<build_dir>` (which must contain **no other `*.zip`** alongside `Turnip-Duo-v14.7.zip`, `build-info.env`, `android-info.env`, and `patches-base.txt`):
     * `sha256sum <build_dir>/Turnip-Duo-v14.7.zip` matches `99517ed07395cc3065f0da05774e44a90522328a433e6577b19155d9aa4df164`.
     * `unzip -p <build_dir>/Turnip-Duo-v14.7.zip libvulkan_freedreno.so | sha256sum` matches `15d3311144d5106ed42b19cc727a0b35adfc70b4c2c52badaf90ca8719e4953a`.
  2. Confirm `bash <harness>/tools/verify-driver.sh 14.7` passes `100%` with zero overrides (`--allow-no-pgo` / `--allow-no-parity` are refused for the release version).
  3. Confirm the `fork` remote URL (`git remote get-url fork` -> `chendo24/turnip-adreno722-duo`), commit the verified repository state, push to `fork` (`git push fork main`), record `<commit>` (`git rev-parse HEAD`), and confirm tag `14.7` does not exist yet (`git ls-remote --tags fork refs/tags/14.7`).
  4. From that committed checkout, with `OUT_DIR=<build_dir>` containing `Turnip-Duo-v14.7.zip`, `build-info.env`, `android-info.env`, and `patches-base.txt` (and no other `*.zip` or `*.tzst`), generate notes and publish targeting `<commit>`:
     * `OUT_DIR=<build_dir> python3 release_notes.py > RELEASE_NOTES.md`
     * `gh release create 14.7 <build_dir>/Turnip-Duo-v14.7.zip --repo chendo24/turnip-adreno722-duo --target <commit> --title "Turnip Duo v14.7" --notes-file RELEASE_NOTES.md`
  5. Download the uploaded asset back and verify its SHA-256 matches `99517ed07395cc3065f0da05774e44a90522328a433e6577b19155d9aa4df164`:
     * `gh release download 14.7 --repo chendo24/turnip-adreno722-duo -p Turnip-Duo-v14.7.zip -O /tmp/verify-Turnip-Duo-v14.7.zip && sha256sum /tmp/verify-Turnip-Duo-v14.7.zip`

---

## Credits & Licenses

* **Mesa Freedreno Project**: Mesa graphics development team (MIT License).
* **Base Patch Set**: `vauzi` (`sw` branch) and `WinNative-Emu` (IMapper5 / UBWC swapchain).
* **Adreno 722 Hardware Profiling, Patch 56 Magic Regs & Earlier Duo Releases**: `sherft2607`.
* **v8–v14.7 Upstream Rebases, Patches 20–61 (excluding Patch 56), PGO Toolchain & Duo Verification**: `chendo24` (with Gemini Neon).
* See [LICENSE](LICENSE) for full repository and third-party license notices.
