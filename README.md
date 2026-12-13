# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Custom Mesa Freedreno (Turnip) Vulkan driver engineered, profiled, and real-silicon verified for the **Retroid Pocket Duo (Qualcomm Adreno 722, Android 16)** — tuned for universal Switch emulation (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**), **Nintendo 3DS (Azahar)**, **Wii U (Cemu)**, and Android Vulkan workloads.

---

## Latest Release: Turnip Duo v14.5

* **Download**: [Turnip-Duo-v14.5.zip](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.5) (`3,371,042` bytes)
* **SHA-256**: `7A538E9556255C0439D5ADAD726A0207251006C4B5B704FCD0C87C48788A16A2`
* **Mesa Base**: Mesa `27.0.0-devel` commit [`dbfb907dbf0d`](https://gitlab.freedesktop.org/mesa/mesa/-/commit/dbfb907dbf0dcc32f49434c7d4d1ba81876ad280) (2026-12-13) · **Vulkan `1.4.370`**
* **Toolchain**: Android NDK r29 (Clang 21.0.0 + `ld.lld`), **Full LTO** (`--lto-O3`) + **Unified 9-Suite On-Device PGO** (`639.7M` counts across `4,620` functions, **`0` hash mismatches**), static hidden-visibility `libzstd 1.5.7`
* **Verification**: **46/46 `verify-driver.sh` PASS** · **0 KGSL GPU faults** (`[0 0 0 0 0 0 0 0]`) · **0 SMMU page faults** · **Moving-Z bit-exact (`0x06bc8ebe`)** · **0/402 exhaustive math mismatches** · **0/262,144 sparse-aliased coherency mismatches** · **100% skybox & shader parity**
* **Release Notes**: [release_notes/14.5.md](release_notes/14.5.md)

---

## Target Hardware & Silicon Ground Truth

Parameters read directly from the Retroid Pocket Duo (device tree, `msm_kgsl.ko`, Qualcomm vendor blobs, stock `vkjson`) and cross-checked against upstream Mesa's `freedreno_devices.py` / `freedreno_devices.h`.

| Parameter | Verified Duo Value | Source / Verification |
| :--- | :--- | :--- |
| **Device / OS** | Retroid Pocket Duo · Android 16 (API 36, 16 KB page alignment) | Live device + `PT_LOAD` alignment verification |
| **SoC / CPU** | Qualcomm Dragonwing Q7790 (`CQ7790S`, platform `sun` / SoC ID `732` / `kera`) — 1× + 4× Cortex-A720 + 3× Cortex-A520 (`armv8.6-a+dotprod+fp16`, no SVE) | `/proc/cpuinfo` across all 8 cores |
| **GPU / Chip ID** | Qualcomm Adreno (TM) 722 · `0x43020100` (`1124204800`) | `msm_kgsl` (`adreno_gpu_core_gen7_17_0`, `gpurev 0x00071100`) |
| **On-Chip GMEM** | `1 MiB` (`0x100000`) | Kernel core structure; matches upstream FD722 (`gmem_size = 1024 * 1024`) & runtime KGSL query |
| **Highest Bank Bit** | `15` (`0xf`) | Device tree & kernel `RB_NC_MODE_CNTL = 0x814`; queried via KGSL at runtime |
| **Compute Shared Memory** | `32 KiB` (`32768` bytes) | Matches OEM blob `maxComputeSharedMemorySize` & upstream FD722; guarded by Patch 57 |
| **Subgroup Size** | `64` (OEM blob) / `128` (Turnip `a7xx` double threadsize) | Upstream Mesa default (unchanged) |
| **CCU Geometry** | `num_ccu = 2`, `tile_align_w = 64`, `tile_align_h = 16` | Upstream Mesa `8c589b89` (A722 has 2 CCUs / 2 SPs; `num_ccu = 1` overruns private memory on spill) |
| **Descriptor Prefetches** | `fs = 4`, `non_fs = 8`, `binning_vs = 16` | Upstream `a7xx_gen1` limits (`8d91b023`), guarded by Patch 57 |
| **Subpass Fence / FSR** | `has_subpass_fence = false`, linear FSR | Upstream Mesa (`b3068ad7`, `34ac5bb8`): A7xx gen1 silicon lacks `SUBPASS_FENCE` |
| **UBWC Configuration** | Mode `4.0`, 32-byte min access | Device tree (`qcom,ubwc-mode = 4`, `qcom,min-access-length = 0x20`) |
| **Hardware Magic Regs** | Dedicated `a722_raw_magic_regs` (37 entries) | Patch 56 (`TPL1_DBG_ECO_CNTL1 = 0x00000700`, `enable_tp_ubwc_flag_hint = False`, `QCTDD11168486 = True`) |

---

## Real-World Live Gameplay Results (Retroid Pocket Duo)

All driver improvements live inside `libvulkan_freedreno.so` and apply **universally across all Switch games** (Peanuts Native, Eden, Citron, Kenji-NX), **3DS (Azahar)**, **Wii U (Cemu)**, and Android Vulkan apps.

### 1. *The Legend of Zelda: Breath of the Wild* (`Peanuts Native 0.2.1`, 8 min / 13,396 Frames)

Matched heat-soaked heavy open-world windows (`≥180` render passes, `≥4,000` draws, `thermal=5`, `headroom 1.40–1.41`, `SGSR1`, `sparse tile blocks 0 MiB`):

| Live Metric (Heat-Soaked Heavy Open World, `thermal=5`) | Turnip Duo `v14.4` (`n=31`) | **Turnip Duo `v14.5` (`n=24`)** | Delta |
| :--- | :---: | :---: | :---: |
| **Average / Min FPS** | 28.92 FPS *(min 26.4)* | **29.50 FPS** *(min 27.4)* | **Locked closer to 30 FPS** |
| **GPU Busy `p50 / p90`** | 27.29 / 42.45 ms | **26.50 / 38.50 ms** | **-2.9% p50 / -9.3% p90** |
| **Replay Recording CPU** | 20.17 ms | **19.19 ms** | **-1.0 ms (-4.9%)** |
| **Encoder `barriers` µs/call** *(despite 30-cap lower CPU clocks)* | 0.45 µs | **0.38 µs** | **-15.4% raw** |
| **Discarded Frames / Failed Pipelines** | 3 / 0 | **0 / 0** | **0 drops** |
| **GPL Cache-Only Misses (41 misses)** | — | **1 ms total (`0.02 ms`/miss)** | **Zero compile hitch** |
| **KGSL GPU Faults** | `0 0 0 0 0 0 0 0` | **`0 0 0 0 0 0 0 0`** | **0 faults** |

### 2. *Mario Kart 8 Deluxe — Sky-High Sundae* (`Peanuts Native 0.2.1`, 120 Hz Panel, 36 Race Windows / 13,200 Frames)

| Before (`Turnip Duo v14.3` — far-plane 1-ULP depth loss) | After (`Turnip Duo v14.5` — Patch 43 far-plane fix) |
| :---: | :---: |
| ![Sky-High Sundae before fix on Turnip Duo v14.3](assets/screenshots/mk8d-sky-high-sundae-before-v14.3.jpg) | ![Sky-High Sundae after fix on Turnip Duo v14.5](assets/screenshots/mk8d-sky-high-sundae-after-v14.5.jpg) |
| *Flickering salmon-pink skybox triangles · `GPU 10.5 ms` · `1% low 46 FPS`* | *100% clean blue sky · `GPU 9.5 ms` (`-1.0 ms`) · `1% low 49 FPS`* |

| Live Metric (Sky-High Sundae Race, `SGSR1`, 60 FPS Cap) | Turnip Duo `v14.3` | **Turnip Duo `v14.4` / `v14.5`** | Delta |
| :--- | :---: | :---: | :---: |
| **Sky-High Sundae salmon skybox flicker** | Severe | **0 (100% clean blue sky)** | **100% Fixed (Patch 43)** |
| **Locked 60.0 FPS frames** (1–2 panel refreshes) | 95.70% | **99.51%** | **+3.81%** |
| **3-refresh hitch frames** | 672 / 15,830 (4.25%) | **65 / 13,200 (0.49%)** | **8.7× fewer** |
| **4+ refresh stutters** | 9 | **0** | **100% eliminated** |
| **Recording → GPU end latency (`p50 / p90`)** | 11.46 / 14.98 ms | **10.46 / 12.61 ms** | **-1.00 / -2.37 ms (-15.8% p90)** |
| **GPU clock floor boost needed** | 50% of race | **19% of race** *(53.3 °C GPU)* | **-31% boost load** |
| **In-game compile hitches / skipped draws** | 69 / 3,104 draws | **0 / 0 draws** | **100% eliminated** |
| **KGSL GPU Faults** | `0 0 0 0 0 0 0 0` | **`0 0 0 0 0 0 0 0`** | **0 faults** |

---

## v14.4–v14.5 Targeted Silicon Breakthrough Proofs (Adreno 722)

Measured directly on Retroid Pocket Duo (`Adreno 722`, Android 16, Cortex-A720 pinned interleaved 3-round A/B where applicable):

| Silicon Verification Test | Before (`v14.3` / `v14.4`) | **Turnip Duo `v14.5`** | Verified Gain |
| :--- | :---: | :---: | :---: |
| **Patch 46 — 250 UCHE Barriers** (`sparseResidencyAliased=1`, 0 binds) | 3.569 ms/fr *(v14.4)* | **2.213 ms/fr** *(CRC `0x55194000`)* | **-38.0% GPU (`1.61×` faster)** |
| **Patch 46 — Live Sparse-Aliased `VkMemoryBarrier2`** (262,144 elems) | 0/262,144 (`PASS`) | **0/262,144 (`PASS`)** | **100% bit-exact coherency** |
| **Patch 47 — BOTW 33 Submits / 198 Dyn-RPs / 4,158 Draws (Submit CPU)** | 0.535 ms/fr *(v14.4)* | **0.356 ms/fr** *(best `0.298 ms`)* | **-33.5% CPU (`1.50×`, peak `1.79×`)** |
| **Patch 47 — BOTW 33 Submits / 198 Dyn-RPs / 4,158 Draws (Record CPU)** | 0.714 ms/fr *(v14.4)* | **0.631 ms/fr** | **-11.6% CPU** |
| **Patch 47 — 40× 720p Dynamic RPs (Record CPU)** | 0.170 ms/fr *(v14.4)* | **0.145 ms/fr** | **-14.7% CPU** |
| **Patch 47 — 200× MT Timeline Wait-Before-Signal** | 200/200 (`PASS`) | **200/200 (`PASS`)** | **0 deadlocks / 0 races** |
| **Patch 44+45 — GPL LTO 66 Cache-Only MISSES** *(disk cache ON)* | 44.769 ms *(v14.3)* | **0.110 ms** *(1.7 µs/miss)* | **407× faster** *(81.7× on cold miss)* |
| **Patch 44 — GPL LTO 66 Cache-Only HITS** *(disk cache ON)* | 2.775 ms *(v14.3)* | **0.271 ms** *(4.1 µs/hit)* | **10.2× faster** |
| **Patch 44 — 73 Dynamic RPs × 100 Frames** | 5.46 ms *(v14.3)* | **3.44 ms** *(0.034 ms/fr)* | **-37.0% CPU** |
| **Patch 45 — Empty Disk-Cache Partition Dirs Created** | 50 dirs / 100 files | **1 dir (`part0`)** | **-98% I/O spam** |
| **Patch 43 — Far-Plane Normal-Z `[0..1]` D32F `!= 1.0f`** (19 angles) | 11,224,280 bad px | **0 bad px** | **100.000% fixed** |
| **Patch 43 — Two-Mesh `EQUAL` Salmon Failures** (20 angles, 1080p) | 17,771,930 px (`20/20`) | **0 px (`0/20`)** | **100.000% fixed** |
| **Patch 43 — Reversed-Z `[1..0]` D32F `!= 0.0f`** (5 angles) | 3,300,365 bad px | **0 bad px** | **100.000% fixed** |
| **Patch 43 — Foreground Occluders Preserved** | 1,166,400 px | **1,166,400 px** | **100% bit-exact** |

---

## Full v14.5 On-Device Benchmark Suite (Retroid Pocket Duo, Normal Thermal Governor)

Verified end-to-end on the final 0-mismatch 9-suite PGO `Turnip Duo v14.5` binary across Core Vulkan, Switch (`Eden`), Peanuts Native (`nxnative`), 3DS (`Azahar`), MSAA 4× / Deferred, All-Fronts, Allocation Latency, and Correctness Torture suites:

| Suite / Workload (↑ = higher better, ↓ = lower better) | Turnip Duo `v14.4` | **Turnip Duo `v14.5`** | Delta / Status |
| :--- | :---: | :---: | :---: |
| **Core `T3` 4,000 Draws CPU / Total** (↓) | 0.666 ms CPU | **0.655 ms CPU / 2.544 ms total** | **-1.7% CPU** |
| **Core `T4` 200 Queue Submits** (↓) | 13.994 ms | **12.568 ms** (`0.063 ms`/sub) | **-10.2% faster** |
| **Core `T5` 64 MiB SMMU TLB / LLC** (↓) | 43.22 ms | **43.62 ms** (`0x76280000`) | Parity |
| **Core `T6` 1080p 8×-Overdraw PBR** (↑) | 215.3 FPS | **216.4 FPS** (Moving-Z **216.7 FPS**, `0x06bc8ebe`) | **+0.5%, bit-exact** |
| **Core `T7` 1080p 8-Layer Blend PBR** (↑) | — | **128.1 FPS** (`7.806 ms`, `0x8baa0b44`) | Bit-exact |
| **Core `T8` 14-Pass Multi-RP** (↑) | 188.5 FPS | **186.6 FPS** (`5.359 ms`, `0x9e7d1cd0`) | Parity |
| **Switch (`Eden`) `SW1` 22 Pipelines Cold / Warm** (↓) | 265.8 / 2.07 ms | **275.4 / 2.09 ms** | Parity |
| **Switch (`Eden`) `SW2` 3K Dyn-State Draw Storm** (↑) | 73.0 FPS | **75.1 FPS** (`5.50 ms` CPU / `13.31 ms`) | **+2.9% FPS** |
| **Switch (`Eden`) `SW3` 1080p Docked** (↑) | 104.6 FPS | **104.7 FPS** (`9.55 ms`, `0xcab3af97`) | **+0.1%, bit-exact** |
| **Switch (`Eden`) `SW4` 48 MiB ASTC Stream** (↓) | 8.33 ms | **8.43 ms** (`0x2d2af928`) | Parity |
| **Peanuts Native Readiness** | 11/11 PASS | **11/11 PASS** (`169` exts, `dynRend/timeline/map2/placed/push/gpl`) | **100% PASS** |
| **Peanuts `PN1` MK8D 1080p 141-Pass** *(pinned IL A/B)* | 71.90 ms (`pass 0.522 ms`) | **71.99 ms (`pass 0.485 ms`)** | **Parity (`pass CPU -7.1%`)** |
| **Peanuts `PN2` MK8D Encoder Stress** *(pinned IL A/B)* | 97.4 FPS (`pass 0.482 ms`) | **99.5 FPS (`pass 0.421 ms`)** | **+2.1% FPS (`pass CPU -12.7%`)** |
| **Peanuts `PN3` 18 Dyn-RP Pipelines Cold / Warm** (↓) | 242.7 / 1.85 ms | **247.6 / 2.14 ms** | Parity |
| **MK8D Real-RP `R1` (80 RP / 160 bar / 160 occ)** (↓) | 70.69 ms (`nxnative`) | **70.69 ms (`nxnative`) / 70.67 ms (`Eden`)** | **`OCC_CHECK PASS`** |
| **MK8D Real-RP `R2` (1080p / 24 bar / 24 occ)** (↓) | 6.86 ms (`nxnative`) | **6.85 ms (`nxnative`) / 6.89 ms (`Eden`)** | **`OCC_CHECK PASS`** |
| **3DS (`Azahar`) `N3DS1` 19 TEV Cold / Warm** (↓) | 94.2 / 2.15 ms | **93.10 / 2.24 ms** | **-1.2% cold** |
| **3DS (`Azahar`) `N3DS2` 4× Dual-Screen** (↑) | 21.4 FPS | **21.3 FPS** (`46.91 ms`) | Parity |
| **3DS (`Azahar`) `N3DS3` 2K PICA Batches / 8 Flushes** (↑) | 99.3 FPS | **101.8 FPS** (`3.88 ms` CPU / `9.82 ms`) | **+2.5% FPS** |
| **3DS (`Azahar`) `N3DS4` 64 MiB HD Tex Pack** (↓) | 10.65 ms | **10.55 ms** (`0xd3c6a6f0`) | **-0.9% faster** |
| **MSAA 4× `MD1` Transient 1080p Resolve** (↑) | 422.5 FPS | **431.4 FPS** (`2.318 ms`) | **+2.1% FPS** |
| **Deferred `MD2` 2-Subpass 1080p G-Buffer** (↑) | 402.6 FPS | **400.4 FPS** (`2.498 ms`) | Parity |
| **All-Fronts `AF1` 240-Step Barrier Chain** *(pinned IL A/B)* | 0.574 ms | **0.573 ms** (`EXACT_OK`, `0x08c88dc5`) | **Bit-exact** |
| **All-Fronts `AF2` 4-Thread MT Record (3,200 draws)** *(IL)* | 501.4 FPS | **496.2 FPS** (`0.464 ms` enc4T) | Parity |
| **All-Fronts `AF3` Instanced Loop PBR (4,096 inst)** *(IL)* | 381.1 FPS | **385.8 FPS** (`2.592 ms`) | **+1.2% FPS** |
| **GPU BO Realloc (`test_alloc_lat`)** | 256K `0.01` / 1M `0.02` ms | **256K `0.01` / 1M `0.01` / 4M `9.12` / 8M `23.16` ms** | **BO cache active** |
| **Correctness Torture + Exhaustive Math + `MATH2`** | 0 failures | **`TOTAL_FAILURES=0`, `0/402`, `0/256`, `0/36` (`1.19e-07`)** | **100% PASS** |

---

## Real-Hardware 13-Driver All-Fronts Showdown (Retroid Pocket Duo, Cortex-A720, 1150 MHz Matched Baseline)

Measured head-to-head on identical Retroid Pocket Duo hardware at a locked thermal baseline (`1150 MHz` matched rounds) comparing **Turnip Duo** against 11 community Turnip builds and Qualcomm's OEM driver. **v14.5** preserves this full 13-driver dominance while adding v14.1–v14.5's shader/skybox fixes, 12/12 GMEM/SYSMEM physics calibration, L3 bus boost, tiling/BO caches, `407×` faster GPL misses, zero-syscall multipart disk cache, `-38.0%` lazy sparse-aliasing L2 barriers, and `-33.5%` submit CPU / `-10.2%` `T4` / `+2.1%–2.9%` Switch/3DS/Peanuts/MSAA gains on top.

| Workload (↑ = higher FPS better, ↓ = lower ms better) | **Turnip Duo (`v14.0` baseline → `v14.5`+)** | `Turnip Duo` v13.0 | `sherft2607` v5.1 | `faux123` v1.3.1-turbo | `MrPurple` T31v2 / T31v1 | `StevenMXZ` v27-R4 | `whitebelyash` V32 | `Vauzi` v4.8 (unif / sw) | `Banner` (710-720 / AIO) | Qualcomm OEM (`1.3.284`) | **Duo vs `sherft` v5.1** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Core `T6` 1080p 8×-Overdraw PBR** (↑) | **243.4 FPS** *(223–238 IL)* | 194.3 FPS | 105.6 FPS | 175.9 FPS | 162.7 / 176.8 FPS | 171.9 FPS | 102.0 FPS | 107.9 / 106.5 FPS | 168.0 / 108.4 FPS | 234.7 *(194.9 IL)* | **2.30× (+130%)** |
| **Core `T7` 1080p 8-Layer Blend PBR** (↑) | **139.6 FPS** *(122 IL)* | 114.4 FPS | 108.1 FPS | 106.3 FPS | 102.8 / 105.2 FPS | 104.0 FPS | 106.3 FPS | 112.0 / 109.7 FPS | 101.1 / 112.6 FPS | 120.3 *(114.0 IL)* | **+29.1% (#1 all 13)** |
| **Core `T8` 14-Pass Multi-RP** (↑) | **210.0 FPS** *(173 IL)* | 166.3 FPS | 99.9 FPS | 100.4 FPS | 46.2 / 97.1 FPS | 99.6 FPS | 99.6 FPS | 102.7 / 104.1 FPS | 101.5 / 105.8 FPS | 173.6 *(163.7 IL)* | **2.10× (+110%)** |
| **Core `T3` 4,000 Draws** (CPU / Total FPS, ↑) | **0.65 ms / 413.1 FPS** | 0.71 ms / 382.8 | 2.37 ms / 176.2 | 1.82 ms / 190.9 | 85.9 / 87.1 FPS | 93.3 FPS | 173.9 FPS | 198.3 / 192.7 FPS | 95.8 / 195.2 FPS | 1.05 ms / 290.3 | **2.34× (+134%)** |
| **Core `T4` 200 Queue Submits** (↓) | **9.13 ms** *(v14.5 `-10.2%` further)* | 14.29 ms | 20.53 ms | 14.99 ms | 16.44 / 16.94 ms | 11.97 ms | 17.78 ms | 12.85 / 11.65 ms | 14.98 / 13.20 ms | 12.38 ms | **2.25×+ faster** |
| **Core `T5` 64 MiB SMMU TLB / LLC** (↓) | **41.7 ms** | 42.7 ms | 148.1 ms | 148.0 ms | 147.8 / 148.3 ms | 148.7 ms | 147.5 ms | 147.8 / 147.8 ms | 147.7 / 147.8 ms | 147.2 ms | **3.55× faster** |
| **Switch `SW3` 1080p Docked** (Shadow+MRT+Post, ↑) | **99.9–100.7 FPS** | 99.7 FPS | 37.4 FPS | 81.4 FPS | 65.1 / 90.2 FPS | 90.7 FPS | 37.0 FPS | 37.5 / 37.6 FPS | 89.0 / 38.0 FPS | 99.8 FPS | **2.69× (+169%)** |
| **Switch `SW2` 3K Dyn-State Draws** (↑) | **132.5–135.8 FPS** *(v14.5 `+2.9%`)* | 130.3–141.7 | 81.4 FPS | 106.6 FPS | 43.9 / 64.1 FPS | 54.2 FPS | 78.8 FPS | 85.2 / 84.9 FPS | 64.8 / 95.3 FPS | 104.8 FPS | **+67%+ FPS** |
| **Switch `SW1` Cold / Warm Shaders** (22 pipes, ↓) | **280.0 / 2.07 ms** *(v14.5 `-5.4%` cold)* | 277.2 / 2.20 ms | 313.3 / 310.9 ms | 309.5 / 2.18 ms | 310.6 / 310.2 ms | 316.1 / 315.8 ms | 306.2 / 305.8 ms | 318.6 / 316.3 ms | 317.5 / 316.4 ms | 411.8 / 408.9 ms | **150× warm** |
| **Peanuts Native `PN1` MK8D 141-Pass 1080p** (↑) | **14.0–14.2 FPS** (`70.6 ms` IL) | 70.7–70.8 ms | 105.8 ms | 100.6 ms | 224.0 / 90.0 ms | 90.8 ms | 107.4 ms | 105.0 / 104.7 ms | 89.1 / 106.2 ms | 104.5 ms | **+50% FPS (#1 all 13)** |
| **Peanuts Native `PN2` Encoder Stress** (↓) | **1.77 ms CPU / 10.99 ms** *(v14.5 `+2.1%`)* | 1.79 / 10.92 ms | 2.41 / 15.78 ms | 1.75 / 10.83 ms | 28.75 / 14.35 ms | 13.47 ms | 15.65 ms | 15.28 / 15.74 ms | 13.69 / 12.92 ms | 6.30 / 15.67 ms | **+44%+ faster** |
| **Peanuts Native `PN3` Warm Shaders** (↓) | **1.85 ms** *(v14.5 `-5.9%` cold)* | 1.83 ms | 285.6 ms | 2.10 ms | 284.9 / 285.9 ms | 290.1 ms | 282.1 ms | 291.4 / 291.8 ms | 291.1 / 292.5 ms | 372.1 ms | **155× warm** |
| **3DS `N3DS2` Dual-Screen 4× Native** (↑) | **22.2 FPS** (`45.1 ms`) | 22.1 FPS | 16.4 FPS | 21.7 FPS | 21.9 / 18.2 FPS | 18.3 FPS | 16.5 FPS | 16.4 / 16.4 FPS | 18.1 / 17.1 FPS | 28.2 FPS | **+35.4% (#1 Turnip)** |
| **3DS `N3DS3` 2K PICA Batches / 8 Flushes** (↑) | **158.2 FPS** *(v14.5 `+2.5%`)* | 162.0 FPS | 106.6 FPS | 156.3 FPS | 89.0 / 100.4 FPS | 110.1 FPS | 119.6 FPS | 121.6 / 108.3 FPS | 104.5 / 172.8 FPS | 124.4 FPS | **+48.4%+ FPS** |
| **MSAA 4× `MD1` Transient 1080p Resolve** (↑) | **524.4–541.1 FPS** *(IL; v14.5 `+2.1%`)* | 523.0–538.2 FPS | 27.9–28.2 FPS | 347.6–387.0 FPS | 317.6 / 449.4 FPS | 361.7 FPS | 28.1 FPS | 28.1 / 28.1 FPS | 459.6 / 24.4 FPS | 461.5–463.6 FPS | **19.4×+ FPS (#1 all 13)** |
| **Deferred `MD2` 2-Subpass 1080p G-Buffer** (↑) | **497.5–501.0 FPS** *(IL)* | 478.2–480.8 FPS | 61.2–61.9 FPS | 63.9–64.0 FPS | 330.9 / 340.5 FPS | 336.7 FPS | 62.6 FPS | 61.9 / 62.1 FPS | 319.9 / 63.3 FPS | 483.1–488.5 FPS | **8.2× FPS (#1 all 13)** |
| **Barriers `AF1` 240-Step Sync Chain** (↓) | **0.55–0.58 ms** *(IL)* | 0.60–0.70 ms | 0.62–0.63 ms | 0.59–0.64 ms | 0.62 / 0.61 ms | 0.67 ms | 0.61 ms | 0.64 / 0.63 ms | 0.65 / 0.61 ms | 0.55–0.60 ms | **+13% IL (#1 all 13)** |
| **4-Thread MT Record `AF2` (3,200 draws)** (↑) | **294.1–301.0 FPS** (`1.55 ms` enc) | 278.4 FPS | 273.5 FPS | 259.0–276.5 FPS | 264.6 / 265.4 FPS | 246.7 FPS | 277.7 FPS | 289.4 / 289.5 FPS | 273.3 / 252.1 FPS | 233.2–234.3 FPS | **+9.3% IL (#1 all 13)** |
| **Instanced Loop PBR `AF3` (1080p, 4096 inst)** (↑) | **399.5–409.3 FPS** *(v14.5 `+1.2%`)* | 385.8–396.5 FPS | 45.5–46.5 FPS | 48.0–48.4 FPS | 315.9 / 369.1 FPS | 348.8 FPS | 46.1 FPS | 46.3 / 46.0 FPS | 354.5 / 47.3 FPS | 380.8–384.6 FPS | **8.8×+ (+780%, #1 all 13)** |
| **MATH2 (`sin`/`cos`, `umul`/`imul`/`idiv`)** | **PASS (`1.19e-07`, 0/36)** | PASS (`1.19e-07`) | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | — | — | — | FAIL (`3.27e-02`) | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | **275,000× more accurate** |

*(IL = matched-temperature interleaved fairness round; Moving-Z `BENCH_ZSHIFT=1`: bit-exact `0x06bc8ebe` match vs Qualcomm OEM.)*

* **Flawless Stability & Correctness**: **50/50 stress & preemption passes**, **Moving-Z (`BENCH_ZSHIFT=1`) 100% bit-exact** match against Qualcomm OEM (`0x06bc8ebe`), **`0` KGSL GPU faults** (`gpufaults = [0 0 0 0 0 0 0 0]`), and **`0` SMMU page faults**. (By contrast, `Vauzi v4.8 base` and `win` corrupted 1080p frames with `8–11` preemptions and collapsed to `9.0` / `17.8` FPS on the Duo.)
* **Why `TU_DEBUG=forcecb` (Concurrent Binning) stays OFF by default**: On-device Moving-Z testing uncovered a real upstream Mesa A722 hardware bug in `forcecb` — double-buffered `FD_LRZ_FLIP` leaves stale LRZ across SYSMEM→GMEM transitions, over-culling geometry moving farther away to blank clear color (`0xff1a120d`). Turnip Duo keeps CB disabled by default so every frame stays 100% bit-exact.

---

## Release History (`v10.0` → `v14.5`)

| Version | Highlights | Notes |
| :---: | :--- | :--- |
| **[v14.5](release_notes/14.5.md)** | **Patch 46** lazy sparse-aliasing L2 barriers (`-38.0%` GPU / `1.61×`, `0/262,144` coherency), **Patch 47** dynamic-RP GMEM cache + steady-state SYSMEM autotune throttle + lock-free KGSL submit pool + waiter-gated timeline condvar (`-33.5%` submit CPU, `-10.2%` `T4`, `+2.1–2.9%` Switch/3DS/Peanuts/MSAA, live BOTW `-9.3%` GPU p90), **9-Suite PGO** (`639.7M` counts, `0` mismatches) | [14.5.md](release_notes/14.5.md) |
| **[v14.4](release_notes/14.4.md)** | **Patch 43** A722 far-plane skybox depth clamp fix (MK8D *Sky-High Sundae* `17.77M → 0` salmon glitches, `8.7×` fewer 3-refresh hitches, `99.51%` locked 60 FPS), **Patch 44** fast GPL cache probes & lazy `patchpoints_ctx`, **Patch 45** zero-syscall shared-mmap `mesa_cache_db_multipart` (`81.7×`–`407×` faster GPL misses, `-5%` to `-14%` cold compiles) | [14.4.md](release_notes/14.4.md) |
| **[v14.3](release_notes/14.3.md)** | Live MK8D GMEM physics (`-18.2%` normalized GPU busy vs `prefer_sysmem`), L3/DDR bus boost (`KGSL_PROP_L3_PWR_CONSTRAINT`), 16-slot dynamic tiling/VSC cache, placed-safe 48 MiB GPU BO recycling cache (`256K/1M` realloc `0.01 ms`) | [14.3.md](release_notes/14.3.md) |
| **[v14.2](release_notes/14.2.md)** | MK8D frame-pacing & thermal headroom (`nxnative` dynamic KGSL clock-floor deference), A722 silicon-calibrated per-tile occlusion query (`512 KiB/tile`) & gen1 barrier (`448 KiB/tile`) autotune model (`12/12` optimal GMEM/SYSMEM decisions) | [14.2.md](release_notes/14.2.md) |
| **[v14.1](release_notes/14.1.md)** | MK8D / Peanuts Native shader & rendering hotfix (`DM_VK_PUSH_DELTA` layout persistence, 128 B 8/16-bit SSBO copy, `pow(0,0) == 1.0`, `ir3_valid_flags` `mad32.u16`/`shb` guards, unconditional `CCHE_INVALIDATE`, sticky stencil LRZ scope) | [14.1.md](release_notes/14.1.md) |
| **[v14.0](release_notes/v14.0.md)** | All-Fronts 13-driver showdown #1 crown (`T6 243 FPS`, `MD1 541 FPS`, `MD2 501 FPS`, `AF3 409 FPS`), native A7xx `trig` (`275,000×` more accurate) & 5-op `mulhi`, direct Vulkan entrypoints & push-desc dedup, 5-suite PGO | [v14.0.md](release_notes/v14.0.md) |
| **[v13.0](release_notes/v13.0.md)** | Multi-emulator & Peanuts Native edition: A722 smart small-GMEM hybrid autotuner (Patch 36), `nxnative` driconf (Patch 37), draw-state & sysmem fast paths (Patch 38), UBO prefetch priority (Patch 34) | [v13.0.md](release_notes/v13.0.md) |
| **[v12.1](release_notes/v12.1.md)** | Switch (`Eden`) & 3DS (`Azahar`) tuned PGO + `VK_KHR_dynamic_rendering` / `sub_cs` refinements | [v12.1.md](release_notes/v12.1.md) |
| **[v12.0](release_notes/v12.0.md)** | First Real-Hardware Retroid Pocket Duo edition: 2 MiB SMMU superpages + IO-coherent LLC (`3.55×` `T5`), `KGSL_CONTEXT_TYPE_VK` + L1 GMEM preemption fix, active-submit power constraints, on-device Clang 21 PGO | [v12.0.md](release_notes/v12.0.md) |
| **[v11.0](release_notes/v11.0.md)** | Full LTO (`--lto-O3`), `ir3` matrix reassoc chains (`-66%` to `-75%` VS instrs), CS BO pool, bind-pipeline dedup, KGSL single-sync fast path | [v11.0.md](release_notes/v11.0.md) |
| **[v10.0](release_notes/v10.0.md)** | Static `libzstd` 4 GiB disk shader cache, vertex/push/descriptor dedup, suballocator BO pool, cached dedicated buffers, no-VS-preamble | [v10.0.md](release_notes/v10.0.md) |

---

## Emulator Compatibility & Notes (v14.5)

### 1. Peanuts Native (`nxnative` — Nintendo Switch)
* **Readiness**: **11/11 PASS** (`Vulkan 1.4.370`, `169` extensions: dynamic rendering, timeline semaphores, `VK_KHR_map_memory2`, placed memory, push descriptors, dynamic vertex input, Graphics Pipeline Library).
* **Mario Kart 8 Deluxe**: **99.51% locked 60.0 FPS** on *Sky-High Sundae* with **0 skybox flicker** (Patch 43), **0 shader glitches**, **0 compile stutters**, **`-15.8%` p90 latency**, and **`0` KGSL GPU faults**.
* **The Legend of Zelda: Breath of the Wild**: **29.50 FPS avg** across heat-soaked heavy open-world (`thermal=5`, `≥180` render passes, `≥4,000` draws), **`-9.3%` GPU p90** (`38.50 ms`), **`0` discarded frames**, `41` GPL cache-only misses in `1 ms` total, **`0` KGSL GPU faults**.
* **Automatic Duo Integration**: Patch 37 selects the A722-calibrated `bandwidth` autotuner (`-18.2%` normalized GPU busy vs `prefer_sysmem`); Patch 33 defers GPU core `PWR_MAX` to Peanuts Native's own dynamic KGSL clock-floor governor while keeping L3/DDR bus boost active; Patch 46 eliminates redundant L2 barrier flushes when `sparse tile blocks == 0 MiB`.

### 2. Eden / Citron / Kenji-NX (Nintendo Switch)
* **Performance & Stability**: Universal gains from Patches 01–59 (`SW2 +2.9%` in v14.5, `SW3 104.7 FPS` docked 1080p, `SW1` cold/warm `275 / 2.09 ms`, `OCC_CHECK PASS`). *Mario Kart 8 Deluxe* runs locked 55–60 FPS docked 1080p / locked 60 FPS handheld 720p with zero crashes.
* **Display Pipeline**: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15) + UBWC swapchain usage (Patch 16), eliminating the Android 16 30 FPS swapchain cap.
* **A7xx Gen1 Safety**: Upstream `b3068ad7` restricts `SUBPASS_FENCE` to A7xx gen2+ (emitting cache invalidate + WFI on A722), Patch 58 keeps `force_sample_interp = false` for Eden MSAA blit compatibility, and Patch 46 preserves full sparse-aliased coherency whenever sparse pools are bound.

### 3. Azahar (Nintendo 3DS)
* **Performance**: `N3DS3` 2K PICA batches **`+2.5%` in v14.5 (`101.8 FPS`)**, `N3DS1` cold shader compile **`93.10 ms` (`-13.7%` vs v14.3)** / warm **`2.24 ms`**, `N3DS4` 64 MiB HD texture packs **`10.55 ms`**. *The Legend of Zelda: Ocarina of Time 3D* runs locked 30 FPS at 4× native with 1080p HD texture packs.

### 4. Cemu (Nintendo Wii U)
* *The Legend of Zelda: The Wind Waker HD*: Solid 30 FPS with no vertical purple/black grid artifacts (highest bank bit `15` queried cleanly from KGSL at runtime).

---

## Recommended Retroid Pocket Duo Configuration

* **Performance Mode**: Set to **`Performance`** for Switch emulation (`Standard` is plenty for light retro).
* **Smart Fan Curve** (Retroid Pocket Duo's 5-point curve has a `20%` hardware minimum; set **`Thermal zone reference` → `GPU`** to avoid CPU-spike fan surging, then tap **Save**):

| Curve Point | Recommended (Switch / MK8D / BOTW) | Quiet All-Round | Stock Default *(too timid at 65–85 °C)* |
| :---: | :---: | :---: | :---: |
| **`25 °C`** | **20%** | 20% | 20% |
| **`45 °C`** | **20%** | 20% | 20% |
| **`65 °C`** | **55%** | 35–40% | 45% |
| **`85 °C`** | **95% (or 100%)** | 80–85% | 70% |
| **`105 °C`** | **100%** | 100% | 100% |

* **Peanuts Native Settings**: Select **`Turnip Duo v14.5`**, keep default memory mode (no `TU_DEBUG` override needed), **`Upscaler: SGSR1`**, **`Background pipelines: On`**. Use **`Frame rate cap: 60`** for 60 FPS games (*Mario Kart 8 Deluxe*) and **`Frame rate cap: 30`** for 30 FPS open-world titles (*Zelda: BOTW*) for steady frame pacing and lower thermals.
* **Eden Settings**: Graphics Accuracy `Normal`, VSync `Mailbox` / `FIFO Relaxed`, Window Adapting Filter `Bilinear`.

---

## Architecture, Binary Verification & Patch Stack (v14.5)

Built on upstream Mesa `27.0.0-devel` pinned to commit `dbfb907dbf0d` (2026-12-13, Vulkan `1.4.370`), using **Android NDK r29 (Clang 21.0.0 + `ld.lld`)** targeting Platform SDK 36 with:
* **Whole-Program Full LTO** (`ANDROID_LTO=full`, `-Wl,-O3,--lto-O3,--icf=safe,--gc-sections`)
* **Unified 9-Suite Real On-Device Duo PGO** (`639.7M` hardware basic-block counts across `4,620` functions covering Core Vulkan, AllocLat, Switch, 3DS, Peanuts Native, MSAA 4×/Deferred, All-Fronts, MK8D Real-RP/Occlusion/Barrier/Regression, Far-Plane/GPL/Multipart-DB, and BOTW Sparse-Barrier/Dynamic-RP/Submit suites — **`0` PGO hash mismatches**)
* **Static hidden-visibility `libzstd 1.5.7`** (`-Dzstd=enabled -Dshader-cache-max-size=4G`)
* **Exact Q7790 ARMv8.6-A CPU ISA**: `-march=armv8.6-a+dotprod+fp16 -mtune=cortex-a720 -fno-semantic-interposition -fno-plt -fomit-frame-pointer -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections`

| Binary Quality Gate (`verify-driver.sh 14.5`) | Verified v14.5 Result |
| :--- | :--- |
| **Overall Check Suite** | **46 / 46 PASS** (0 warnings, 0 fuzz across `android`, `glibc`, `zink`) |
| **Binary Size (`libvulkan_freedreno.so` / ZIP)** | `10,304,848` B / `3,371,042` B |
| **Inlined ARMv8.1 LSE Atomics / Outline Helpers** | `541` inlined / `0` outline helpers |
| **ARMv8.3 RCPC `ldapr` Acquire Loads** | `328` |
| **SVE Instructions** | `0` (safe on Q7790 Cortex-A720/A520) |
| **`bl` Call Sites / `@plt` Stubs** | `32,254` `bl` (vs `45,259` in v9.0) · `1,358` `@plt` (vs `7,757` in v9.0) |
| **Android 16 ELF Alignment & ABI Hygiene** | `16 KB` `PT_LOAD` · `0` extra `NEEDED` libs · only `HMI` exported · highest libc `LIBC_R` |
| **Host Sanitizer Unit Suites (ASan+UBSan+LSan)** | `4/4` Patch 46+47 · `9/9` NIR+ir3 · `10/10` Mesa `Cache.*` · `6/6` multi-process/MT DB |

### Active Patches (`patches/` — 34 Applied + 1 Read-Only Guard, All Zero-Fuzz)

* **Patch 01** (`01-u_gralloc-always-use-ubwc-detection.patch`): fallback UBWC flag detection on modern Qualcomm gralloc handles without `'gmsm'` magic.
* **Patch 15** (`15-wn-add-aimapper-gralloc.py` + `aimapper/u_gralloc_aimapper.c`): Android 16 IMapper5 stable-C SP-HAL gralloc backend. Collapses single-plane QTI UBWC `(data, meta)` layouts to 1 compressed plane while preserving multi-plane YCbCr formats (collapsing 4-plane `[Y_data, Y_meta, UV_data, UV_meta]` to 2 planes and keeping 2/3-plane YUV intact), logs UBWC detection once, and fails the build if any Mesa anchor drifts.
* **Patch 16** (`16-wn-add-ubwc-swapchain-usage.py`): requests UBWC-compressed swapchain allocations via Qualcomm's vendor AHB usage bit (`0x10000000`) on non-CPU-accessible allocations.
* **Patch 20** (`20-kgsl-chunk-large-submits.patch`): splits large KGSL IB-list submissions into sequential 256-IB chunks on the same draw context to prevent `VK_ERROR_DEVICE_LOST` on giant command batches (zero overhead for <= 256 IBs).
* **Patch 21** (`21-android-shader-disk-cache.patch`): enables Mesa's Vulkan shader disk cache by default on Android using **`DISK_CACHE_DATABASE`** (`mesa_cache_db_multipart`, 4 GiB max size with static `libzstd 1.5.7` level-1 compression) with an SELinux-safe directory creator (avoids `stat()` on `/data/user/0`) and safe `/data/user/<uid/100000>/<pkg>/cache` fallback resolved from `/proc/self/cmdline` without `setenv()`.
* **Patch 22** (`22-tu-dedup-vertex-buffers.patch`): skips redundant `sub_cs` draw-state allocation and `VFD_VERTEX_BUFFER_BASE/SIZE` writes in `tu_CmdBindVertexBuffers2` when bound `(base, size)` ranges are unchanged (while always applying dynamic `pStrides`).
* **Patch 23** (`23-tu-dedup-push-consts-and-desc-sets.patch`): deduplicates redundant `tu_CmdPushConstants2KHR` updates (64-bit dword validity mask + `memcmp`) and redundant `tu_bind_descriptor_sets` / dynamic-offset uploads (zero-copy UBO dynamic fast path; also fixes upstream's unnecessary `dynamic_desc_set` `sub_cs` reallocation when switching non-dynamic sets). Properly invalidates on reset, begin, descriptor buffer updates, and `vkCmdExecuteCommands`.
* **Patch 24** (`24-tu-suballoc-bo-pool.patch`): expands `tu_suballocator` recycled BO cache from 1 slot to a bounded 4-slot best-fit pool (capping cached BOs at 4× `default_size`) with in-place active BO rewind when `refcnt == 1`, cutting KGSL BO alloc/free and `mmap`/`munmap` thrashing across frames in flight.
* **Patch 25** (`25-tu-cached-dedicated-buffers.patch`): when hardware IO-coherent writeback memory is supported (`has_cached_coherent_memory`, KGSL `IOCOHERENT | WRITEBACK`), promotes dedicated (`VkMemoryDedicatedAllocateInfo`) non-shareable, non-WSI, non-replayable `HOST_VISIBLE | HOST_COHERENT` allocations >= 64 KiB to `HOST_CACHED`.
* **Patch 26** (`26-ir3-no-vs-preamble.patch`): skips single-thread uniform-math `ir3_nir_opt_preamble` on `MESA_SHADER_VERTEX` by default (matching Qualcomm's driver), eliminating per-draw SP front-end preamble serialization and restoring hardware async `early_preamble` for fast `ldc.k` UBO uploads and descriptor prefetch (fragment/compute preambles remain enabled).
* **Patch 27** (`27-tu-dedup-bind-pipeline.patch`): deduplicates redundant graphics and compute `tu_CmdBindPipeline` calls (skipping 60–90 dwords of `CP_SET_DRAW_STATE` and redundant state dirtying when draw states are live, render pass/subpass match, and no precompiled static state was overwritten by `vkCmdSet*`). Invalidates cleanly across all state/pass/command-buffer transitions.
* **Patch 28** (`28-tu-cs-bo-pool.patch`): fixes `tu_cs_add_bo()` to expose the full page-aligned BO capacity on Android 16 (16 KB pages) and adds a bounded, thread-safe read-only BO recycling pool on `tu_device` strictly for per-command-buffer CSes (`refcnt == 1`).
* **Patch 29** (`29-ir3-matrix-reassoc-chain.patch`): loops `nir_opt_reassociate_matrix_mul` (up to 4 iterations) with `nir_opt_dce` + `nir_opt_cse`, fully reassociating 3-matrix and 4-matrix chains (`proj*view*model*pos`, uniform/non-uniform skinning). Measured on Adreno 722 alongside Patch 26: `-66.4%` to `-74.8%` VS instructions (0 NOPs).
* **Patch 30** (`30-tu-z-mutable.py`): keeps `DRM_FORMAT_MOD_QCOM_COMPRESSED` swapchain images tiled (`TILE6_3`) while leaving game-internal mutable image handling pure upstream; fails the build if its anchor is missing.
* **Patch 31** (`31-kgsl-submit-sync-fastpath.patch`): fast-paths `kgsl_queue_submit()` for `wait_count <= 1`, borrowing the single wait syncobj directly for synchronous `IOCTL_KGSL_GPU_COMMAND` submission without `fcntl(F_DUPFD_CLOEXEC)` + `close()` syscalls.
* **Patch 32** (`32-kgsl-superpages-and-llc.patch`): emits `21u << KGSL_MEMALIGN_SHIFT` (`2 MiB` exact ARM64 4K SMMU L2 block size) alongside `64 KiB` and `1 MiB`, promotes app `VkDeviceMemory` `>= 64 KiB` BOs on hardware IO-coherent SoCs to `KGSL_MEMFLAGS_IOCOHERENT | KGSL_CACHEMODE_WRITEBACK` (matching Qualcomm OEM `0x8c0c2600`) while keeping CPU-to-GPU command streams on `WRITECOMBINE`, and adds a bounded thread-safe per-device LRU GPU BO recycling cache (`24` entries, `48 MiB` cap, `64 KiB .. 16 MiB`, strictly unmapped non-`HOST_CACHED` GPU allocations, auto-drained on OOM and destroy).
* **Patch 33** (`33-kgsl-vk-context-prio-pwr-and-preempt.patch`): sets `KGSL_CONTEXT_TYPE_VK`, drops legacy `KGSL_CONTEXT_SAVE_GMEM`, adds `KGSL_CONTEXT_NO_SNAPSHOT`, configures interactive `TU_KGSL_PRIORITY` (default `2`), enables thermally-safe active-submit `KGSL_PROP_PWR_CONSTRAINT` + `KGSL_PROP_L3_PWR_CONSTRAINT` (cleanly released on destroy, never touches `KGSL_PROP_PWRCTRL`), defers GPU core `PWR_MAX` on Peanuts Native (`engine_name == "nxnative"`) to its own dynamic KGSL clock-floor governor while keeping `KGSL_PROP_L3_PWR_CONSTRAINT` active, and restores `SP_UPDATE_CNTL` + `tu_init_hw_rp()` in `tu_emit_bin_preamble()` fixing Android 16 + A722 L1 GMEM preemption frame corruption.
* **Patch 34** (`34-ir3-a722-ubo-prefetch-priority.patch`): prioritizes UBO descriptor prefetches before filling small `a7xx_gen1` (`max_prefetches <= 8`) slots with samplers, with `nir_prefetch_tex_ir3` fallback.
* **Patch 35** (`35-tu-pipeline-suballoc-and-zstd-fast.patch`): expands `pipeline_suballoc` from 128 KiB to 512 KiB, tunes `ZSTD_COMPRESSION_LEVEL` from 3 to 1 for fast cache writes, and skips inactive or const-less shader stages in `tu6_const_size()` / `tu_emit_consts()`.
* **Patch 36** (`36-tu-a722-smart-autotune.patch`): A722-calibrated small-GMEM (`<= 1 MiB`) hybrid autotuner: fixes `tu_pass.cc` bandwidth accounting for A7xx `has_generic_clear` (~1/16 `cpp` UBWC flag clear) and multi-subpass GMEM input attachments, fixes upstream `PROFILED` first-frame tie-break (`<=`), fast-skips UCHE L2-resident tiny passes (`<= 128×128`) and tiny `LOAD_OP_LOAD` split passes (`1–4` draws, `sysmem_bandwidth_per_pixel == 0`) directly to SYSMEM, enables tuning high-value small-draw passes (`> 256×256` `LOAD_OP_CLEAR`, deferred subpasses, transient MSAA resolves), guards against tile explosion (`> 64`/`> 128`), scales per-draw binning overhead with `tile_count` (`4096 + tile_count * 2048` B/draw), models silicon-calibrated A722 per-tile replay costs for occlusion queries (`512 KiB/tile`) and `!has_subpass_fence` in-pass barriers (`448 KiB/tile`) achieving `12/12` optimal GMEM/SYSMEM decisions, and adds scene/coverage-aware GMEM `ZPASS_DONE` throttling (1 in 4 frames once steady after 6 updates) with 2-pass confirmed workload/coverage EMA reset.
* **Patch 37** (`37-tu-driconf-nxnative.patch`): driconf rule selecting Patch 36's A722-calibrated `bandwidth` autotuner for Peanuts Native (`engine_name == "nxnative"`, `-18.2%` normalized live MK8D GPU busy vs `prefer_sysmem`).
* **Patch 38** (`38-tu-draw-state-and-sysmem-fastpath.patch`): guards `tu_emit_draw_state<CHIP>()` with its exact dirty mask, checks `pipeline_draw_states` before `EMIT_STATE()`, skips empty `dynamic_state.set` copies, inlines push-descriptor binding bypassing `vk_common_CmdBindDescriptorSets`, merges `TU_DRAW_STATE_DESC_SETS` into `tu6_draw_common()`'s single `CP_SET_DRAW_STATE` packet, caches `dyn_dirty` per draw, skips redundant `FD_LRZ_FLUSH` / `CLEAR_RENDER_RESOURCE` on color-only passes (when CB is off), and restricts sticky stencil LRZ write-disable to draws with `z_write_enable`.
* **Patch 39** (`39-ir3-a7xx-native-trig-and-mulhi.patch`): skips obsolete A3xx–A6xx `ir3_nir_apply_trig_workarounds` on `gen >= 7` (4 fewer ALU ops + 4 fewer constants per `sin`/`cos` AND `275,000×` better precision `1.19e-07` across `[-1e6, +1e6]`, matching OEM) and emits native 5-op Adreno 7xx `umul_high` (`mull.u + 3× mad32.u16 + shb`) + 11-op signed `imul_high` with full `ir3_valid_flags()` / `ir3_cp` guards.
* **Patch 40** (`40-ir3-a7xx-fast-fpow-and-const-pow.patch`): extends `nir_opt_algebraic` repeated-squaring constant powers (`fmul` & `fmulz`) to `16.0`, `32.0`, and `64.0` while preserving upstream `fmulz` lowering on dynamic 32-bit `pow(x, y)` so `pow(0.0, 0.0) == 1.0` (never `NaN`, fixing Switch/Maxwell shaders & `mesa#11464`).
* **Patch 41** (`41-tu-a7xx-barrier-cche-and-wfi-opt.patch`): eliminates duplicate back-to-back `CP_WAIT_FOR_IDLE` emissions in `tu6_emit_flushes()` when `TU_CMD_FLAG_CCHE_INVALIDATE` and `TU_CMD_FLAG_WAIT_FOR_IDLE` co-occur, while preserving unconditional `TU_CMD_FLAG_CCHE_INVALIDATE` in `tu_flush_for_access()`.
* **Patch 42** (`42-tu-cpu-draw-push-and-mt-fastpaths.patch`): adds direct Vulkan 1.0/KHR entrypoints (`tu_CmdPushConstants`, `tu_CmdBindDescriptorSets`, `tu_CmdPushDescriptorSetKHR`, `tu_CmdBindIndexBuffer`) bypassing `vk_common_*` trampolines, spec-safe `tu_update_push_descriptor_set()` fast path (retaining `push_set.mapped_ptr` across resets for `DM_VK_PUSH_DELTA`, copying full `binding_layout->size` bytes including 128 B 8/16-bit SSBOs, deduplicating unchanged pushes), cached `draw_initiator_base` & per-draw autotune bandwidth cost, 16-slot per-CB dynamic tiling/VSC cache in `tu_setup_dynamic_framebuffer()`, fast-pathed `tu6_emit_vs_params()`, lock-free `tu6_lazy_init_vsc()` common path, and expanded `tu_cs_bo_pool` (`32` BOs/bucket, `16 MiB`).
* **Patch 43** (`43-tu-a7xx-far-plane-depth-clamp.patch`): eliminates Adreno 722 far-plane depth interpolation 1-ULP loss (`0x3f7fffff` vs `0x3f800000`) on `gl_Position.z == gl_Position.w` skybox shaders (fixing *Mario Kart 8 Deluxe — Sky-High Sundae* salmon-pink flickering). Rewrites unconditional top-level VS `VARYING_SLOT_POS` `.z = 2.0 * w` (`nir_fp_exact`), serializes `shader->far_plane_pos`, sets `GRAS_CL_CNTL.zfar_clip_disable` (keeping near clipping intact), and disables `zero_one_depth_clamp` so viewport clamping pins sky fragments bit-exactly to `maxDepth` for both Normal-Z `[0..1]` and Reversed-Z `[1..0]` while preserving foreground occluders 100%.
* **Patch 44** (`44-tu-gpl-fast-cache-probe-and-lazy-rp-ctx.patch`): pre-computes and caches 32-byte `nir_blake3` per stage on `tu_graphics_lib_pipeline`, defers `nir_shader_clone()` past pipeline cache probes, fixes partial-hit `shaders[]` refcount leaks on `VK_PIPELINE_COMPILE_REQUIRED`, and lazily allocates `cmd->patchpoints_ctx` only inside `_tu_create_fdm_bin_patchpoint()` (`-32%` to `-37%` non-FDM dynamic render-pass CPU).
* **Patch 45** (`45-util-mesa-cache-db-multipart-fast-index-lookup.patch`): eliminates Android `mesa_cache_db_multipart`'s 700-syscall-per-miss 50-partition scan by mapping a 4 KiB cross-process `MAP_SHARED` atomic generation page (`mesa_cache_gen`, 0 persistent FDs), lazily opening only existing `part<N>` directories via `opendir()`, satisfying misses directly from each partition's thread-safe in-memory `index_db` with 0 syscalls, skipping non-matching partitions on hits, and staying linearizable across processes (`81.7×`–`407×` faster GPL misses, `-5%` to `-14%` cold compiles).
* **Patch 46** (`46-tu-lazy-sparse-aliasing-barriers.patch`): tracks live non-NULL physical memory binds to `SPARSE_ALIASED` buffers/images via atomic `device->sparse_aliased_bound_count` (incremented on first bind in `queue_submit_sparse()`, decremented on resource destroy) and gates all 6 `sparseResidencyAliased` barrier/subpass-barrier L2-invalidation checks on `tu_device_has_sparse_aliasing(device)` (also fixing upstream's `VK_BUFFER_CREATE_SPARSE_ALIASED_BIT` typo on image barriers). Delivers **`-38.0%` GPU / `1.61×` faster** barrier chains when sparse aliasing is unused while maintaining **`0/262,144` bit-exact coherency** whenever active.
* **Patch 47** (`47-tu-submit-and-dynamic-rp-fastpaths.patch`): adds a 16-slot direct-mapped `dynamic_gmem_cache` on `tu_cmd_buffer` for single-subpass dynamic rendering (`<= 10` attachments), throttles steady-state SYSMEM autotune `ZPASS_DONE` sampling to 1-in-4 frames after `>= 6` settled updates (eliminating 75% of settled SYSMEM `rp_entry` suballocs and per-submit `CACHE_FLUSH_TS` GPU flushes while preserving `input_attachment_read_barrier`), replaces `rp_entry_batch`'s per-CB `unordered_map` with an inline 16-entry flat array + lazy overflow map and in-place `cmd_buf_ctx::reset()` reuse, caches `approx_now_ns` refreshed every 32 submits, throttles 10s autotune maintenance to every 256 submits with empty-batch early-out, adds a lock-free single-slot atomic `kgsl_cached_submit` buffer pool (trimmed >64 KiB, freed on `kgsl_device_finish()`), skips futile `timeline_cond` broadcasts when `device->timeline_waiters == 0`, and skips redundant `vis_stream` mutex locks on steady-state submits and empty-CB resets/destroys.
* **Patch 56** (`56-fd722-blob.py`): applies `a722_raw_magic_regs`, `enable_tp_ubwc_flag_hint = False`, and `QCTDD11168486 = True` (early-preamble `ldc.k` c256+ sync quirk) to the FD722 entry.
* **Patch 57** (`57-fd722-duo.py`): read-only build guard that fails the build unless FD722, `a7xx_gen1`, and `a7xx_base` match all expected hardware parameters and gen1 silicon invariants.
* **Patch 58** (`58-tu-no-force-sample-interp.patch`): keeps `force_sample_interp = false` by default for Eden MSAA blit compatibility (matching MrPurple T30).
* **Patch 59** (`59-vk-android-release-fence-deferred.patch`): in deferred queue mode (KGSL emulated timelines), `QueueSignalReleaseImageANDROID` waits up to 50 ms for a held-back release signal before exporting the fence, using lazy deadline computation (zero clock syscalls on normal frames) and waking waiters immediately if `vk_queue_flush()` loses the device.

---

## Runtime Environment Variables Reference

All optimizations are enabled with safe defaults; no environment variables are required for normal use. Power users and testers can tune or toggle individual features at runtime:

| Variable | Default | Effect |
| :--- | :---: | :--- |
| `TU_AUTOTUNE_ALGO` | `bandwidth` (A722 hybrid) | Override autotuner (`prefer_sysmem`, `prefer_gmem`, `bandwidth`) |
| `TU_AUTOTUNE_ALWAYS_SAMPLE` | `0` | `1` disables 1-in-4 steady-state GMEM/SYSMEM `ZPASS_DONE` throttling |
| `TU_NO_PWR_CONSTRAINT` | `0` | `1` disables active-submit KGSL GPU/L3 power constraints (Patch 33) |
| `TU_FORCE_PWR_CONSTRAINT` | `0` | `1` forces GPU core `PWR_MAX` even on Peanuts Native (`nxnative`) |
| `TU_KGSL_PRIORITY` | `2` | KGSL context priority (`0`–`15`; lower = higher priority) |
| `TU_NO_SUPERPAGES` | `0` | `1` disables 2 MiB SMMU superpage alignment (Patch 32) |
| `TU_NO_LLC_COHERENT` | `0` | `1` disables `IOCOHERENT \| WRITEBACK` LLC promotion on GPU BOs |
| `TU_NO_BO_CACHE` | `0` | `1` disables 48 MiB GPU BO recycling cache (Patch 32) |
| `TU_NO_CS_BO_POOL` | `0` | `1` disables per-CB command-stream BO recycling pool (Patch 28) |
| `TU_NO_CACHED_DEDICATED` | `0` | `1` disables `HOST_CACHED` promotion on >= 64 KiB dedicated buffers (Patch 25) |
| `IR3_VS_PREAMBLE` | `0` | `1` re-enables vertex shader uniform preamble (Patch 26) |
| `IR3_NO_UBO_PREFETCH_PRIO` | `0` | `1` disables UBO prefetch priority over samplers (Patch 34) |
| `IR3_TRIG_WA` | `0` | `1` re-enables legacy A3xx–A6xx trig workaround on A7xx (Patch 39) |
| `IR3_NO_NATIVE_MULHI` | `0` | `1` disables native 5-op A7xx `umul_high`/`imul_high` (Patch 39) |
| `TU_FORCE_SAMPLE_INTERP` | `0` | `1` re-enables `force_sample_interp` (Patch 58) |
| `MESA_VK_ANB_DEFERRED_WAIT_MS` | `50` | Deferred Android release-fence wait timeout in ms (`0` disables, Patch 59) |
| `MESA_SHADER_CACHE_DIR` / `MESA_SHADER_CACHE_DISABLE` | Auto / `false` | Override Android disk shader cache path or disable caching (Patch 21) |

---

## Installation

1. Open the [Releases](https://github.com/chendo24/turnip-adreno722-duo/releases) section of this repository.
2. Download `Turnip-Duo-v14.5.zip` (or the latest release).
3. Open your emulator (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**, **Azahar**, **Cemu**).
4. Import the `.zip` in the GPU Driver Manager and select **Turnip Duo v14.5**.

---

## Building From Source

```bash
# Verify all 35 patches apply with zero fuzz against the pinned Mesa commit
BUILD_VERSION=14.5 MESA_REF=dbfb907dbf0dcc32f49434c7d4d1ba81876ad280 PATCH_ONLY=1 bash turnip_builder.sh

# Build Android AdrenoTools ZIP (Full LTO + static libzstd 1.5.7 + ARMv8.6-A Cortex-A720)
BUILD_VERSION=14.5 MESA_REF=dbfb907dbf0dcc32f49434c7d4d1ba81876ad280 bash turnip_builder.sh

# Optional: build with an on-device merged Clang 21 PGO profile
BUILD_VERSION=14.5 MESA_REF=dbfb907dbf0dcc32f49434c7d4d1ba81876ad280 ANDROID_PGO=/path/to/duo.profdata bash turnip_builder.sh
```

Build overrides: `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, `ANDROID_LTO=full|thin|false`, `ANDROID_ZSTD=1|0`, `ANDROID_PGO=off|gen|<profdata>`, `BUILD_TARGET=android|glibc|zink`.

---

## Credits & Licenses

* **Mesa Freedreno Project**: Mesa graphics development team (MIT License).
* **Base Patch Set**: vauzi (`sw` branch) and WinNative-Emu (IMapper5 / UBWC swapchain).
* **Adreno 722 Hardware Profiling & Earlier Duo Releases**: sherft2607.
* **v8–v14.5 Upstream Rebases, Real-Hardware Profiling, Patches 20–47, Silicon Regression Fixes, PGO Toolchain & Verification**: chendo24.
