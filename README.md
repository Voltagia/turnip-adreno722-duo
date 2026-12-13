# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Experimental Mesa Freedreno (Turnip) Vulkan driver fork for the **Retroid Pocket Duo (Qualcomm Adreno 722, Android 16)**, building on upstream Mesa and earlier work by `vauzi`, `WinNative-Emu`, and `sherft2607`.

> **Note:** Patches 20–50 in this fork were made with **Gemini Neon** (AI-assisted) and iteratively compiled, benchmarked, and tested directly on a Retroid Pocket Duo over USB. This is an unofficial experimental build — performance and compatibility vary by game, emulator, and thermals, and bugs may still occur. Do **not** report issues from this fork to upstream Mesa.

---

## Latest Release: Turnip Duo v14.6

* **Download**: [Turnip-Duo-v14.6.zip](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.6) (`3,385,139` bytes)
* **SHA-256**: `5FE4073AEB870092B8845F9E079AAEE8F22D496EF111E3D94CBE580817C7F28F`
* **Mesa Base**: Mesa `27.0.0-devel` commit [`dbfb907dbf0d`](https://gitlab.freedesktop.org/mesa/mesa/-/commit/dbfb907dbf0dcc32f49434c7d4d1ba81876ad280) (2026-12-13) · **Vulkan `1.4.370`**
* **Toolchain**: Android NDK r29 (Clang 21.0.0 + `ld.lld`), Full LTO (`--lto-O3`) + on-device 10-suite PGO (`514.1M` counts across `4,623` functions from 23 `.profraw` profiles, `0` hash mismatches), static hidden-visibility `libzstd 1.5.7`
* **Checks**: `46/46` `verify-driver.sh` passed · `14/14` `v14.6` stencil/shader/pipeline pixel-exact checks passed (default & `TU_DEBUG=nolrz`) · `0` KGSL GPU faults (`[0 0 0 0 0 0 0 0]`) · `0` SMMU page faults · Moving-Z bit-exact (`0x06bc8ebe`) · `0/402` math mismatches · `0/262,144` sparse-aliased coherency mismatches
* **Release Notes**: [release_notes/14.6.md](release_notes/14.6.md)

---

## Live Gameplay Notes (Retroid Pocket Duo)

Because all changes live in the Vulkan driver (`libvulkan_freedreno.so`), they apply across emulators (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**, **Azahar**, **Cemu**). Real-world results depend heavily on the specific game, emulator, and thermal headroom.

### 1. *Mario Kart 8 Deluxe — Sky-High Sundae* (`v14.3` vs `v14.5+`)

| Before (`Turnip Duo v14.3` — far-plane 1-ULP depth loss) | After (`Turnip Duo v14.5` — Patch 43 far-plane fix) |
| :---: | :---: |
| ![Sky-High Sundae before fix on Turnip Duo v14.3](assets/screenshots/mk8d-sky-high-sundae-before-v14.3.jpg) | ![Sky-High Sundae after fix on Turnip Duo v14.5](assets/screenshots/mk8d-sky-high-sundae-after-v14.5.jpg) |
| *Flickering salmon-pink skybox triangles · `GPU 10.5 ms` · `1% low 46 FPS`* | *Clean blue sky · `GPU 9.5 ms` · `1% low 49 FPS`* |

Logged on one Retroid Pocket Duo (`Peanuts Native 0.2.1`, 120 Hz panel, `SGSR1`, 60 FPS cap, 36 race windows / 13,200 frames; Patch 43 fix verified unchanged in `v14.6` with `0/20` glitched angles):

| Live Race Metric | Before (`v14.3`) | After (`v14.5`) | Change |
| :--- | :---: | :---: | :---: |
| **Sky-High Sundae salmon skybox flicker** | Present | None observed | Fixed (Patch 43) |
| **Locked 60.0 FPS frames** (1–2 panel refreshes) | 95.70% | 99.51% | +3.81% |
| **3-refresh hitch frames** | 672 / 15,830 (4.25%) | 65 / 13,200 (0.49%) | ~8.7× fewer |
| **4+ refresh stutters** | 9 | 0 | 0 observed |
| **Recording → GPU end latency (`p50 / p90`)** | 11.46 / 14.98 ms | 10.46 / 12.61 ms | -1.00 / -2.37 ms (-15.8% p90) |
| **GPU clock floor boost needed** | 50% of race | 19% of race *(53.3 °C GPU)* | -31% boost time |
| **In-game compile hitches / skipped draws** | 69 / 3,104 draws | 0 / 0 draws | 0 observed |
| **KGSL GPU Faults** | `0 0 0 0 0 0 0 0` | `0 0 0 0 0 0 0 0` | 0 faults |

### 2. *The Legend of Zelda: Link's Awakening* (`Turnip Duo v14.5` vs `v14.6`, 5 min / 16,800 Frames)

Logged on one Retroid Pocket Duo (`Peanuts Native 0.2.1`, `SGSR1`, 60 FPS cap, `0%` KGSL GPU clock-floor boost, peak SoC `71 °C`):

| Live Metric (*Link's Awakening*) | Turnip Duo `v14.5` | **Turnip Duo `v14.6`** | Change |
| :--- | :---: | :---: | :---: |
| **Average Pipeline Creation Time** | 54.3 ms / pipe | **41.1 ms / pipe** | **-24.3% faster** (Patch 49) |
| **Average GPL Shader Library Compile** | 42.7 ms / lib | **21.2 ms / lib** | **-50.4% (`2.0×` faster)** |
| **Async Pipeline Compile (avg / mean wait)** | 69.8 ms (`191–260 ms`) | **41.6 ms (`112–122 ms`)** | **-40.5% faster** |
| **Encoder `draws` / `pipelines` / `dyn state`** | 1.01 / 0.66 / 0.08 µs | **0.89 / 0.56 / 0.06 µs** | **-11.9% / -15.2% / -25.0%** |
| **Encoder `passes` / `barriers` / `part submits`** | 3.08 / 0.51 / 85.0 µs | **2.82 / 0.41 / 72.3 µs** | **-8.4% / -19.6% / -15.0%** |
| **Matched Heavy Replay Recording (`450–550` draws)** | 3.54 ms | **3.25 ms** | **-8.2% faster** |
| **Average FPS / Failed Pipes / Discarded Frames** | 59.5 FPS / 0 / 0 | **59.1 FPS** *(heavier `394` draws/fr avg)* / **0 / 0** | Clean stability |
| **KGSL GPU Faults** | `0 0 0 0 0 0 0 0` | **`0 0 0 0 0 0 0 0`** | **0 faults** |

*(The remaining 9 stutters / 1% low 36 FPS in the 5-minute session came from microSD ROM area loads `15–20 MB / 175–226 ms`, first-time zone texture uploads, and one emulator cache-save lock — none from GPU faults or driver errors.)*

### 3. *The Legend of Zelda: Breath of the Wild* (`Turnip Duo v14.5`, 8 min / 13,396 Frames)

Logged during an 8-minute session on `Peanuts Native 0.2.1` (`SGSR1`, 30 FPS cap, `sparse tile blocks 0 MiB`), looking at sustained warm open-world windows (`thermal=5`, `≥180` render passes, `≥4,000` draws):

| Live Open-World Metric (`thermal=5`, `n=24` heavy windows) | Turnip Duo `v14.5` | Notes |
| :--- | :---: | :--- |
| **Average / Min FPS** | 29.50 FPS *(min 27.4)* | Stayed close to 30 FPS in warm open-world areas (brief dip to ~25.4–26.9 FPS in one very dense scene) |
| **GPU Busy `p50 / p90`** | 26.50 / 38.50 ms | Patch 46 lazy L2 barriers remained active throughout |
| **Replay Recording CPU** | 19.19 ms | Most CPU time is in the emulator's replay thread (`encoder drain 0.2–0.3 ms`) |
| **Encoder `barriers` Cost** | 0.38 µs/call | 321–354 barriers/frame |
| **Discarded Frames / Failed Pipelines** | 0 / 0 | None across the 13,396-frame session |
| **GPL Cache-Only Misses (41 misses)** | 1 ms total (`0.02 ms`/miss) | Patch 44 + 45 cache probe path |
| **KGSL GPU Faults** | `0 0 0 0 0 0 0 0` | None observed during the run |

---

## Synthetic Benchmark Comparison vs Other Drivers / Providers (Retroid Pocket Duo)

The table below compares **Turnip Duo** against 11 community Turnip builds and Qualcomm's OEM driver (`1.3.284`) on the same Retroid Pocket Duo (`Adreno 722`, Cortex-A720, matched `1150 MHz` thermal baseline, plus direct pinned-A720 interleaved `v14.6` vs `v14.5` / `OEM` A/B runs).

> **Keep in mind:** These are **synthetic Vulkan microbenchmarks** designed to stress specific bottlenecks (GMEM vs SYSMEM, stencil LRZ, SMMU TLB/LLC, draw-call submission, MSAA, deferred rendering, cold/warm shader compilation). Real-world game FPS gains are typically much smaller and depend on whether a game is CPU-, GPU-, or emulator-bound.

| Workload (↑ = higher FPS better, ↓ = lower ms better) | **Turnip Duo `v14.6`** *(13-drv baseline + v14.6 A/B)* | `sherft2607` v5.1 | `faux123` v1.3.1-turbo | `MrPurple` T31v2 / T31v1 | `StevenMXZ` v27-R4 | `whitebelyash` V32 | `Vauzi` v4.8 (unif / sw) | `Banner` (710-720 / AIO) | Qualcomm OEM (`1.3.284`) | vs `sherft` v5.1 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Core `T6` 1080p 8×-Overdraw PBR** (↑) | **243.4 FPS** *(216–223 IL)* | 105.6 FPS | 175.9 FPS | 162.7 / 176.8 FPS | 171.9 FPS | 102.0 FPS | 107.9 / 106.5 FPS | 168.0 / 108.4 FPS | 234.7 *(194.9 IL)* | 2.30× (+130%) |
| **Core `T7` 1080p 8-Layer Blend PBR** (↑) | **139.6 FPS** *(126.8 IL)* | 108.1 FPS | 106.3 FPS | 102.8 / 105.2 FPS | 104.0 FPS | 106.3 FPS | 112.0 / 109.7 FPS | 101.1 / 112.6 FPS | 120.3 *(114.0 IL)* | +29.1% |
| **Core `T8` 14-Pass Multi-RP** (↑) | **210.0 FPS** *(185.9 IL)* | 99.9 FPS | 100.4 FPS | 46.2 / 97.1 FPS | 99.6 FPS | 99.6 FPS | 102.7 / 104.1 FPS | 101.5 / 105.8 FPS | 173.6 *(163.7 IL)* | 2.10× (+110%) |
| **Core `T3` 4,000 Draws** (CPU / Total FPS, ↑) | **0.59–0.65 ms / 413.1 FPS** | 2.37 ms / 176.2 | 1.82 ms / 190.9 | 85.9 / 87.1 FPS | 93.3 FPS | 173.9 FPS | 198.3 / 192.7 FPS | 95.8 / 195.2 FPS | 1.05 ms / 290.3 | 2.34× (+134%) |
| **Core `T4` 200 Queue Submits** (↓) | **9.13 ms** *(13.2–13.9 ms warm)* | 20.53 ms | 14.99 ms | 16.44 / 16.94 ms | 11.97 ms | 17.78 ms | 12.85 / 11.65 ms | 14.98 / 13.20 ms | 12.38 ms | 2.25× faster |
| **Core `T5` 64 MiB SMMU TLB / LLC** (↓) | **41.7–45.1 ms** | 148.1 ms | 148.0 ms | 147.8 / 148.3 ms | 148.7 ms | 147.5 ms | 147.8 / 147.8 ms | 147.7 / 147.8 ms | 147.2 ms | ~3.3–3.5× faster |
| **Switch `SW3` 1080p Docked** (Shadow+MRT+Post, ↑) | **103.0 FPS** *(9.70 ms IL)* | 37.4 FPS | 81.4 FPS | 65.1 / 90.2 FPS | 90.7 FPS | 37.0 FPS | 37.5 / 37.6 FPS | 89.0 / 38.0 FPS | 99.8 FPS | 2.75× (+175%) |
| **Switch `SW2` 3K Dyn-State Draws** (↑) | **132.3 FPS** *(v14.6 `+15.4%`, `1.15 ms` CPU)* | 81.4 FPS | 106.6 FPS | 43.9 / 64.1 FPS | 54.2 FPS | 78.8 FPS | 85.2 / 84.9 FPS | 64.8 / 95.3 FPS | 104.8 FPS | +62.5% |
| **Switch `SW1` Cold / Warm Shaders** (22 pipes, ↓) | **182.5 / 1.97 ms** *(v14.6 `-32.1%` cold)* | 313.3 / 310.9 ms | 309.5 / 2.18 ms | 310.6 / 310.2 ms | 316.1 / 315.8 ms | 306.2 / 305.8 ms | 318.6 / 316.3 ms | 317.5 / 316.4 ms | 411.8 / 408.9 ms | 1.72× cold / 158× warm |
| **Peanuts Native `PN1` MK8D 141-Pass 1080p** (↑) | **14.0 FPS** (`71.6 ms` IL, `1.55 ms` enc) | 105.8 ms | 100.6 ms | 224.0 / 90.0 ms | 90.8 ms | 107.4 ms | 105.0 / 104.7 ms | 89.1 / 106.2 ms | 104.5 ms | +48% |
| **Peanuts Native `PN2` Encoder Stress** (↓) | **1.59 ms CPU / 10.34 ms** *(96.7 FPS)* | 2.41 / 15.78 ms | 1.75 / 10.83 ms | 28.75 / 14.35 ms | 13.47 ms | 15.65 ms | 15.28 / 15.74 ms | 13.69 / 12.92 ms | 6.30 / 15.67 ms | +53% |
| **Peanuts Native `PN3` Cold / Warm Shaders** (↓) | **166.9 / 1.66 ms** *(v14.6 `-32.5%` cold)* | 285.6 ms | 2.10 ms warm | 284.9 / 285.9 ms | 290.1 ms | 282.1 ms | 291.4 / 291.8 ms | 291.1 / 292.5 ms | 372.1 ms | 172× warm |
| **3DS `N3DS2` Dual-Screen 4× Native** (↑) | **26.5 FPS** (`37.70 ms` IL; v14.6 `+26.9%` vs v14.5) | 16.4 FPS | 21.7 FPS | 21.9 / 18.2 FPS | 18.3 FPS | 16.5 FPS | 16.4 / 16.4 FPS | 18.1 / 17.1 FPS | 26.3 FPS IL *(28.2 cold)* | +61.6% |
| **3DS `N3DS3` 2K PICA Batches / 8 Flushes** (↑) | **197.1 FPS** (`0.80 ms` CPU; v14.6 `+28.7%`) | 106.6 FPS | 156.3 FPS | 89.0 / 100.4 FPS | 110.1 FPS | 119.6 FPS | 121.6 / 108.3 FPS | 104.5 / 172.8 FPS | 126.3 FPS IL (`2.26 ms`) | +84.9% |
| **MSAA 4× `MD1` Transient 1080p Resolve** (↑) | **524.4–541.1 FPS** *(448.9 warm)* | 27.9–28.2 FPS | 347.6–387.0 FPS | 317.6 / 449.4 FPS | 361.7 FPS | 28.1 FPS | 28.1 / 28.1 FPS | 459.6 / 24.4 FPS | 461.5–463.6 FPS | ~16–19× |
| **Deferred `MD2` 2-Subpass 1080p G-Buffer** (↑) | **497.5–501.0 FPS** *(399.3 warm)* | 61.2–61.9 FPS | 63.9–64.0 FPS | 330.9 / 340.5 FPS | 336.7 FPS | 62.6 FPS | 61.9 / 62.1 FPS | 319.9 / 63.3 FPS | 483.1–488.5 FPS | ~6.5–8.1× |
| **Barriers `AF1` 240-Step Sync Chain** (↓) | **0.55–0.62 ms** (`EXACT_OK`) | 0.62–0.63 ms | 0.59–0.64 ms | 0.62 / 0.61 ms | 0.67 ms | 0.61 ms | 0.64 / 0.63 ms | 0.65 / 0.61 ms | 0.55–0.60 ms | ~10–13% IL |
| **4-Thread MT Record `AF2` (3,200 draws)** (↑) | **512.1 FPS** *(294–301 baseline)* | 273.5 FPS | 259.0–276.5 FPS | 264.6 / 265.4 FPS | 246.7 FPS | 277.7 FPS | 289.4 / 289.5 FPS | 273.3 / 252.1 FPS | 233.2–234.3 FPS | +9–87% |
| **Instanced Loop PBR `AF3` (1080p, 4096 inst)** (↑) | **399.5–409.3 FPS** *(355.4 warm)* | 45.5–46.5 FPS | 48.0–48.4 FPS | 315.9 / 369.1 FPS | 348.8 FPS | 46.1 FPS | 46.3 / 46.0 FPS | 354.5 / 47.3 FPS | 380.8–384.6 FPS | ~7.7–8.8× |
| **MATH2 (`sin`/`cos`, `umul`/`imul`/`idiv`)** | **PASS (`1.19e-07`, 0/36)** | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | — | — | — | FAIL (`3.27e-02`) | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | Precision fix |

*(IL = matched-temperature interleaved A/B round pinned to Cortex-A720; Moving-Z `BENCH_ZSHIFT=1`: bit-exact `0x06bc8ebe` match vs Qualcomm OEM. The 11 community builds were measured in the original matched 1150 MHz comparison sweep; `N3DS2`, `N3DS3`, `SW1–4`, and `PN1–3` reflect direct interleaved `v14.6` vs `v14.5` and `OEM` runs on the same Duo.)*

* **Stability & Correctness Checks**: `50/50` stress & preemption passes, Moving-Z (`BENCH_ZSHIFT=1`) bit-exact match against Qualcomm OEM (`0x06bc8ebe`), `0` KGSL GPU faults (`gpufaults = [0 0 0 0 0 0 0 0]`), and `0` SMMU page faults. (On this Duo, `Vauzi v4.8 base` and `win` showed frame corruption with `8–11` preemptions and dropped to `9.0` / `17.8` FPS in the 1080p test.)
* **Why `TU_DEBUG=forcecb` (Concurrent Binning) stays OFF by default**: On-device Moving-Z testing reproduced an upstream Mesa A722 issue in `forcecb` where double-buffered `FD_LRZ_FLIP` leaves stale LRZ across SYSMEM→GMEM transitions, over-culling geometry moving farther away to clear color (`0xff1a120d`). Concurrent binning is left disabled by default to preserve correctness.

---

## Turnip Duo `v14.6` Targeted Microbenchmarks & Verification Suite

Measured directly on Retroid Pocket Duo (`Adreno 722`, Android 16) on the final `Turnip Duo v14.6` build:

### 1. New `v14.6` Patch Checks (Cortex-A720 Pinned Interleaved A/B: `OEM` vs `v14.5` vs `v14.6`)

| Microbenchmark / Regression Check | Qualcomm OEM | Turnip Duo `v14.5` | **Turnip Duo `v14.6`** | Change (`v14.6` vs `v14.5`) |
| :--- | :---: | :---: | :---: | :---: |
| **Patch 48 — 3DS `N3DS2` `P2_top` (stencil-masked pass)** | 12.74 ms | 22.82 ms | **12.72 ms** | **-44.3%** (matches OEM) |
| **Patch 48 — 3DS `N3DS2` Dual-4× Total Frame** | 37.98 ms (26.3 FPS) | 47.84 ms (20.9 FPS) | **37.70 ms (26.5 FPS)** | **-21.2% ms / +26.9% FPS** |
| **Patch 48 — Stencil Correctness (`48A`–`48E`, default & `nolrz`)** | — | 8/8 (`PASS`) | **8/8 (`PASS`)** | Pixel-exact (incl. same-RP write guard & Rev-Z) |
| **Patch 49 — Switch `SW1` Cold / Warm (22 pipes)** | — | 268.83 / 2.14 ms | **182.45 / 1.97 ms** | **-32.1% cold / -7.9% warm** |
| **Patch 49 — Peanuts `PN3` Cold / Warm (18 pipes)** | — | 247.32 / 1.86 ms | **166.90 / 1.66 ms** | **-32.5% cold / -10.8% warm** |
| **Patch 49 — Core `T1` Cold Shaders (14 pipes)** | — | 158.03 ms | **125.31 ms** | **-20.7% cold** |
| **Patch 49 — Const Overflow (`49B` Mono `716>512`, `49C` GPL `548>512`)** | — | 2/2 (`PASS`) | **2/2 (`PASS`)** | Pixel-exact safe-const trim |
| **Patch 50 — 3DS `N3DS3` 2K PICA Batches (CPU / Total)** | 2.26 ms / 126.3 FPS | 1.40 ms / 153.2 FPS | **0.80 ms / 197.1 FPS** | **-42.8% CPU / +28.7% FPS** |
| **Patch 50 — Switch `SW2` 3K Dyn-State Draws (CPU / Total)** | — | 1.46 ms / 114.7 FPS | **1.15 ms / 132.3 FPS** | **-21.6% CPU / +15.4% FPS** |
| **Patch 50 — Push-Desc Template `50B` (4,000× CPU)** | — | 0.665 ms | **0.121 ms** | **-81.8% CPU (`5.5×`)** |
| **Patch 50 — Static/Dyn Stride & Push-Tmpl Correctness (`50A`/`50B`)** | — | 4/4 (`PASS`) | **4/4 (`PASS`)** | Pixel-exact |

### 2. Earlier Patch Regression Checks (Verified Passing on `v14.6`)

| Microbenchmark / Regression Check | Before Fix | Turnip Duo `v14.6` | Status |
| :--- | :---: | :---: | :---: |
| **Patch 46 — 250 UCHE Barriers** (`sparseResidencyAliased=1`, 0 binds) | 3.569 ms/fr | **2.327 ms/fr** *(CRC `0x55194000`)* | Active & bit-exact |
| **Patch 46 — Live Sparse-Aliased `VkMemoryBarrier2`** (262,144 elems) | 0/262,144 (`PASS`) | **0/262,144 (`PASS`)** | Bit-exact coherency |
| **Patch 47 — BOTW 33 Submits / 198 Dyn-RPs / 4,158 Draws (Rec / Sub)** | 0.714 / 0.535 ms | **0.595 / 0.286 ms** | Active (`-2.5%` rec vs v14.5) |
| **Patch 47 — 40× 720p Dynamic RPs (Record CPU)** | 0.170 ms/fr | **0.137 ms/fr** | Active (`-2.8%` vs v14.5) |
| **Patch 47 — 200× MT Timeline Wait-Before-Signal** | 200/200 (`PASS`) | **200/200 (`PASS`)** | Passed |
| **Patch 44+45 — GPL LTO 66 Cache-Only MISSES / HITS** *(disk cache ON)* | 44.769 / 2.775 ms | **0.104 / 0.265 ms** (`1.6 / 4.0 µs`) | Active (`~430×` miss speedup) |
| **Patch 44 — 73 Dynamic RPs × 100 Frames** | 5.46 ms | **3.41 ms** (`0.034 ms/fr`) | Active |
| **Patch 43 — Far-Plane Normal-Z & Reversed-Z D32F + Two-Mesh `EQUAL`** | 17.77M bad px (`20/20`) | **0 bad px (`0/20`)**, `1,166,400` occluders | Resolved & bit-exact |

### 3. Cross-Emulator Verification Suite (`v14.6`, Warm Governor)

| Suite / Workload | Turnip Duo `v14.6` Result | Status |
| :--- | :---: | :---: |
| **Core `T1` Cold / `T2` Warm (14 pipes)** | **125.31 ms** (`-20.7%`) / **1.17 ms** | Disk cache active |
| **Core `T3` 4,000 Draws CPU / Total** | 0.59–0.66 ms CPU / 2.43–2.56 ms total | OK |
| **Core `T4` 200 Queue Submits** | 13.16–13.92 ms (`0.066 ms`/submit) | OK |
| **Core `T5` 64 MiB SMMU TLB / LLC** | 45.11 ms (`0x76280000`) | Bit-exact |
| **Core `T6` 1080p 8×-Overdraw PBR** | 220.1 FPS (Moving-Z 216.0 FPS, `0x06bc8ebe`) | Bit-exact |
| **Core `T7` 1080p 8-Layer Blend / `T8` 14-Pass** | 126.8 FPS (`7.89 ms`) / 185.9 FPS (`5.38 ms`) | Bit-exact |
| **Switch (`Eden`) `SW1` 22 Pipelines Cold / Warm** | **182.45 ms (`-32.1%`) / 1.97 ms** | Disk cache active |
| **Switch (`Eden`) `SW2` 3K Dyn-State Draw Storm** | **132.3 FPS (`1.15 ms` CPU / `7.56 ms`)** | `+15.4%` vs v14.5 |
| **Switch (`Eden`) `SW3` 1080p Docked / `SW4` ASTC** | 103.0 FPS (`9.70 ms`) / 8.58–8.84 ms (`48 MiB`) | Bit-exact |
| **Peanuts Native Readiness** | 11/11 PASS (`173` exts) | PASS |
| **Peanuts `PN1` MK8D 1080p / `PN2` Encoder** *(A720 IL)* | 71.8 ms (`enc -3.8%`) / 96.7 FPS (`enc -3.7%`) | Bit-exact |
| **Peanuts `PN3` 18 Dyn-RP Cold / Warm** | **166.90 ms (`-32.5%`) / 1.66 ms** | Disk cache active |
| **MK8D Real-RP `R1` (80 RP) / `R2` (1080p)** | 70.69 / 6.82 ms (`nxnative`) | `OCC_CHECK PASS` |
| **3DS (`Azahar`) `N3DS1` Cold / Warm** | 94.87 ms / **1.45 ms** (`-15.8%` warm) | Disk cache active |
| **3DS (`Azahar`) `N3DS2` 4× / `N3DS3` 2K PICA / `N3DS4` HD** | **26.5 FPS (`+26.9%`)** / **197.1 FPS (`+28.7%`)** / 10.74 ms | Bit-exact (beats OEM) |
| **MSAA 4× `MD1` / Deferred `MD2` (1080p)** | 448.9 FPS / 399.3 FPS | Bit-exact |
| **All-Fronts `AF1` / `AF2` (4T) / `AF3` (4096 inst)** | 0.620 ms (`EXACT_OK`) / 512.1 FPS / 355.4 FPS | Bit-exact |
| **GPU BO Realloc (`test_alloc_lat`)** | 256K `0.01` / 1M `0.01` / 4M `9.06` / 8M `23.03` ms | BO cache active |
| **Correctness Torture + Exhaustive Math + `MATH2` + `v14.6` Suite** | `14/14 PASS`, `TOTAL_FAILURES=0`, `0/402`, `0/256`, `0/36` (`1.19e-07`) | PASS |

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

## Release History (`v10.0` → `v14.6`)

| Version | Highlights | Notes |
| :---: | :--- | :--- |
| **[v14.6](release_notes/14.6.md)** | **Patch 48** per-draw read-only stencil LRZ (`N3DS2` `P2_top` `-44.3%`, total `+26.9%` matching OEM), **Patch 49** skip unneeded `safe_const_variant` compiles (`-21%` to `-33%` cold shader compile, live *Link's Awakening* `-24%` to `-50%`), **Patch 50** `BindPipeline` static-state ping-pong fix + push-descriptor template dedup (`N3DS3` `-42.8%` CPU / `+28.7%` FPS, `SW2` `+15.4%`, push template `-81.8%`), **10-Suite PGO** (`514.1M` counts, `0` mismatches) | [14.6.md](release_notes/14.6.md) |
| **[v14.5](release_notes/14.5.md)** | **Patch 46** lazy sparse-aliasing L2 barriers (`-38.0%` GPU / `1.61×`, `0/262,144` coherency), **Patch 47** dynamic-RP GMEM cache + steady-state SYSMEM autotune throttle + lock-free KGSL submit pool + waiter-gated timeline condvar (`-33.5%` submit CPU, `-10.2%` `T4`, `+2.1–2.9%` Switch/3DS/Peanuts/MSAA, live BOTW `-9.3%` GPU p90), **9-Suite PGO** (`639.7M` counts, `0` mismatches) | [14.5.md](release_notes/14.5.md) |
| **[v14.4](release_notes/14.4.md)** | **Patch 43** A722 far-plane skybox depth clamp fix (MK8D *Sky-High Sundae* `17.77M → 0` salmon glitches, `8.7×` fewer 3-refresh hitches, `99.51%` locked 60 FPS), **Patch 44** fast GPL cache probes & lazy `patchpoints_ctx`, **Patch 45** zero-syscall shared-mmap `mesa_cache_db_multipart` (`81.7×`–`407×` faster GPL misses, `-5%` to `-14%` cold compiles) | [14.4.md](release_notes/14.4.md) |
| **[v14.3](release_notes/14.3.md)** | Live MK8D GMEM physics (`-18.2%` normalized GPU busy vs `prefer_sysmem`), L3/DDR bus boost (`KGSL_PROP_L3_PWR_CONSTRAINT`), 16-slot dynamic tiling/VSC cache, placed-safe 48 MiB GPU BO recycling cache (`256K/1M` realloc `0.01 ms`) | [14.3.md](release_notes/14.3.md) |
| **[v14.2](release_notes/14.2.md)** | MK8D frame-pacing & thermal headroom (`nxnative` dynamic KGSL clock-floor deference), A722 silicon-calibrated per-tile occlusion query (`512 KiB/tile`) & gen1 barrier (`448 KiB/tile`) autotune model (`12/12` optimal GMEM/SYSMEM decisions) | [14.2.md](release_notes/14.2.md) |
| **[v14.1](release_notes/14.1.md)** | MK8D / Peanuts Native shader & rendering hotfix (`DM_VK_PUSH_DELTA` layout persistence, 128 B 8/16-bit SSBO copy, `pow(0,0) == 1.0`, `ir3_valid_flags` `mad32.u16`/`shb` guards, unconditional `CCHE_INVALIDATE`, sticky stencil LRZ scope) | [14.1.md](release_notes/14.1.md) |
| **[v14.0](release_notes/v14.0.md)** | 13-driver synthetic benchmark comparison (`T6 243 FPS`, `MD1 541 FPS`, `MD2 501 FPS`, `AF3 409 FPS`), native A7xx `trig` (`1.19e-07` error) & 5-op `mulhi`, direct Vulkan entrypoints & push-desc dedup, 5-suite PGO | [v14.0.md](release_notes/v14.0.md) |
| **[v13.0](release_notes/v13.0.md)** | Multi-emulator & Peanuts Native edition: A722 smart small-GMEM hybrid autotuner (Patch 36), `nxnative` driconf (Patch 37), draw-state & sysmem fast paths (Patch 38), UBO prefetch priority (Patch 34) | [v13.0.md](release_notes/v13.0.md) |
| **[v12.1](release_notes/v12.1.md)** | Switch (`Eden`) & 3DS (`Azahar`) tuned PGO + `VK_KHR_dynamic_rendering` / `sub_cs` refinements | [v12.1.md](release_notes/v12.1.md) |
| **[v12.0](release_notes/v12.0.md)** | First Real-Hardware Retroid Pocket Duo edition: 2 MiB SMMU superpages + IO-coherent LLC (`3.55×` `T5`), `KGSL_CONTEXT_TYPE_VK` + L1 GMEM preemption fix, active-submit power constraints, on-device Clang 21 PGO | [v12.0.md](release_notes/v12.0.md) |
| **[v11.0](release_notes/v11.0.md)** | Full LTO (`--lto-O3`), `ir3` matrix reassoc chains (`-66%` to `-75%` VS instrs), CS BO pool, bind-pipeline dedup, KGSL single-sync fast path | [v11.0.md](release_notes/v11.0.md) |
| **[v10.0](release_notes/v10.0.md)** | Static `libzstd` 4 GiB disk shader cache, vertex/push/descriptor dedup, suballocator BO pool, cached dedicated buffers, no-VS-preamble | [v10.0.md](release_notes/v10.0.md) |

---

## Emulator Compatibility & Notes (v14.6)

### 1. Peanuts Native (`nxnative` — Nintendo Switch)
* **Readiness**: **11/11 PASS** (`Vulkan 1.4.370`, `173` extensions: dynamic rendering, timeline semaphores, `VK_KHR_map_memory2`, placed memory, push descriptors, dynamic vertex input, Graphics Pipeline Library).
* **The Legend of Zelda: Link's Awakening (`v14.6`)**: **59.1 FPS avg** over 5 min (`16,800` frames, `0%` GPU clock-floor boost, peak SoC `71 °C`), **`-24.3%`** pipeline creation time, **`-50.4%`** GPL shader-library compile time, **`-40.5%`** async compile time, **`-8%` to `-25%`** lower per-call encoder CPU, `0` failed pipelines, `0` discarded frames, **`0` KGSL GPU faults**.
* **Mario Kart 8 Deluxe**: **99.51% locked 60.0 FPS** on *Sky-High Sundae* with **0 skybox flicker** (Patch 43), **0 shader glitches**, **0 compile stutters**, **`-15.8%` p90 latency**, and **`0` KGSL GPU faults**.
* **The Legend of Zelda: Breath of the Wild**: **29.50 FPS avg** across warm heavy open-world windows (`thermal=5`, `≥180` render passes, `≥4,000` draws), **`0` discarded frames**, `41` GPL cache-only misses in `1 ms` total, **`0` KGSL GPU faults**.
* **Automatic Duo Integration**: Patch 37 selects the A722-calibrated `bandwidth` autotuner (`-18.2%` normalized GPU busy vs `prefer_sysmem`); Patch 33 defers GPU core `PWR_MAX` to Peanuts Native's own dynamic KGSL clock-floor governor while keeping L3/DDR bus boost active; Patch 46 avoids redundant L2 barrier flushes when `sparse tile blocks == 0 MiB`.

### 2. Eden / Citron / Kenji-NX (Nintendo Switch)
* **Performance & Stability**: Universal gains from Patches 01–59 (`SW1` cold compile **`-32.1%` to `182.5 ms`** / warm **`1.97 ms`**, `SW2` **`+15.4%` to `132.3 FPS`**, `SW3` **`103.0 FPS`** docked 1080p, `OCC_CHECK PASS`).
* **Display Pipeline**: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15) + UBWC swapchain usage (Patch 16), eliminating the Android 16 30 FPS swapchain cap.
* **A7xx Gen1 Safety**: Upstream `b3068ad7` restricts `SUBPASS_FENCE` to A7xx gen2+ (emitting cache invalidate + WFI on A722), Patch 58 keeps `force_sample_interp = false` for Eden MSAA blit compatibility, and Patch 46 preserves full sparse-aliased coherency whenever sparse pools are bound.

### 3. Azahar (Nintendo 3DS)
* **Performance (`v14.6`)**: Patch 48 brings `N3DS2` 4× Dual-Screen from `20.9 FPS` → **`26.5 FPS` (`-21.2%` frametime / `+26.9%` FPS)**, matching/edging out Qualcomm OEM (`26.3 FPS` IL) on the stencil-masked top screen pass (`P2_top` `-44.3%`). Patch 50 brings `N3DS3` 2K PICA batches from `153.2 FPS` → **`197.1 FPS` (`+28.7%` FPS, `-42.8%` CPU, `2.84×` faster CPU than OEM)**; `N3DS1` warm cache **`1.45 ms`** (`-15.8%`).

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

* **Peanuts Native Settings**: Select **`Turnip Duo v14.6`**, keep default memory mode (no `TU_DEBUG` override needed), **`Upscaler: SGSR1`**, **`Background pipelines: On`**. Use **`Frame rate cap: 60`** for 60 FPS games (*Mario Kart 8 Deluxe*, *Link's Awakening*) and **`Frame rate cap: 30`** for 30 FPS open-world titles (*Zelda: BOTW*) for steady frame pacing and lower thermals.
* **Eden Settings**: Graphics Accuracy `Normal`, VSync `Mailbox` / `FIFO Relaxed`, Window Adapting Filter `Bilinear`.

---

## Architecture, Binary Verification & Patch Stack (v14.6)

Built on upstream Mesa `27.0.0-devel` pinned to commit `dbfb907dbf0d` (2026-12-13, Vulkan `1.4.370`), using **Android NDK r29 (Clang 21.0.0 + `ld.lld`)** targeting Platform SDK 36 with:
* **Whole-Program Full LTO** (`ANDROID_LTO=full`, `-Wl,-O3,--lto-O3,--icf=safe,--gc-sections`)
* **Unified 10-Suite Real On-Device Duo PGO** (`514.1M` hardware basic-block counts across `4,623` functions from 23 `.profraw` profiles covering Core Vulkan, AllocLat, Switch, 3DS, Peanuts Native, MSAA 4×/Deferred, All-Fronts, MK8D Real-RP/Occlusion/Barrier/Regression, Far-Plane/GPL/Multipart-DB, BOTW Sparse-Barrier/Dynamic-RP/Submit, and `v14.6` Stencil-LRZ/Shader/Push-Template suites — **`0` PGO hash mismatches**)
* **Static hidden-visibility `libzstd 1.5.7`** (`-Dzstd=enabled -Dshader-cache-max-size=4G`)
* **Exact Q7790 ARMv8.6-A CPU ISA**: `-march=armv8.6-a+dotprod+fp16 -mtune=cortex-a720 -fno-semantic-interposition -fno-plt -fomit-frame-pointer -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections`

| Binary Quality Gate (`verify-driver.sh 14.6`) | Verified v14.6 Result |
| :--- | :--- |
| **Overall Check Suite** | **46 / 46 PASS** (0 warnings, 0 fuzz across `android`, `glibc`, `zink`) |
| **Binary Size (`libvulkan_freedreno.so` / ZIP)** | `10,353,872` B / `3,385,139` B |
| **Inlined ARMv8.1 LSE Atomics / Outline Helpers** | `559` inlined / `0` outline helpers |
| **ARMv8.3 RCPC `ldapr` Acquire Loads** | `338` |
| **SVE Instructions** | `0` (safe on Q7790 Cortex-A720/A520) |
| **`bl` Call Sites / `@plt` Stubs** | `32,311` `bl` (vs `45,259` in v9.0) · `1,358` `@plt` (vs `7,757` in v9.0) |
| **Android 16 ELF Alignment & ABI Hygiene** | `16 KB` `PT_LOAD` · `0` extra `NEEDED` libs · only `HMI` exported · highest libc `LIBC_R` |
| **On-Device & Host Verification Suites** | `14/14` `v14.6` silicon pixel-exact (`default` + `nolrz`) · `4/4` Patch 46+47 ASan/UBSan · `9/9` NIR+ir3 · `10/10` Mesa `Cache.*` |

### Active Patches (`patches/` — 37 Applied + 1 Read-Only Guard, All Zero-Fuzz)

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
* **Patch 45** (`45-util-mesa-cache-db-multipart-fast-index-lookup.patch`): eliminates Android `mesa_cache_db_multipart`'s 700-syscall-per-miss 50-partition scan by mapping a 4 KiB cross-process `MAP_SHARED` atomic generation page (`mesa_cache_gen`, 0 persistent FDs), lazily opening only existing `part<N>` directories via `opendir()`, satisfying misses directly from each partition's thread-safe in-memory `index_db` with 0 syscalls, skipping non-matching partitions on hits, and staying linearizable across processes (`81.7×`–`430×` faster GPL misses, `-5%` to `-14%` cold compiles).
* **Patch 46** (`46-tu-lazy-sparse-aliasing-barriers.patch`): tracks live non-NULL physical memory binds to `SPARSE_ALIASED` buffers/images via atomic `device->sparse_aliased_bound_count` (incremented on first bind in `queue_submit_sparse()`, decremented on resource destroy) and gates all 6 `sparseResidencyAliased` barrier/subpass-barrier L2-invalidation checks on `tu_device_has_sparse_aliasing(device)` (also fixing upstream's `VK_BUFFER_CREATE_SPARSE_ALIASED_BIT` typo on image barriers). Delivers `-38.0%` GPU / `1.61×` faster barrier chains when sparse aliasing is unused while maintaining `0/262,144` bit-exact coherency whenever active.
* **Patch 47** (`47-tu-submit-and-dynamic-rp-fastpaths.patch`): adds a 16-slot direct-mapped `dynamic_gmem_cache` on `tu_cmd_buffer` for single-subpass dynamic rendering (`<= 10` attachments), throttles steady-state SYSMEM autotune `ZPASS_DONE` sampling to 1-in-4 frames after `>= 6` settled updates (eliminating 75% of settled SYSMEM `rp_entry` suballocs and per-submit `CACHE_FLUSH_TS` GPU flushes while preserving `input_attachment_read_barrier`), replaces `rp_entry_batch`'s per-CB `unordered_map` with an inline 16-entry flat array + lazy overflow map and in-place `cmd_buf_ctx::reset()` reuse, caches `approx_now_ns` refreshed every 32 submits, throttles 10s autotune maintenance to every 256 submits with empty-batch early-out, adds a lock-free single-slot atomic `kgsl_cached_submit` buffer pool (trimmed >64 KiB, freed on `kgsl_device_finish()`), skips futile `timeline_cond` broadcasts when `device->timeline_waiters == 0`, and skips redundant `vis_stream` mutex locks on steady-state submits and empty-CB resets/destroys.
* **Patch 48** (`48-tu-stencil-lrz-per-draw.patch`): tracks `has_stencil_write` and `has_stencil_test_depth_write` inside `lrz_stencil_tag` (merged across render-pass / secondary-CB / suspend-resume boundaries) so read-only opaque stencil draws disable `gras_lrz_cntl.lrz_write` per-draw instead of permanently disabling LRZ writes for the remainder of the render pass, while keeping full `tu_lrz_disable_write_for_rp()` escalation for same-RP stencil writes, blending, and occlusion queries (`N3DS2` `P2_top` `-44.3%`, total `+26.9%` matching OEM).
* **Patch 49** (`49-tu-ir3-skip-unneeded-safe-const-variant.patch`): raises `ir3_exceeds_safe_constlen()` threshold from `100` → `256` vec4s for standalone VS (`!has_gs && !tessellation`, safe even in GPL because `trim_constlens()` trims the larger stage first) and defers `safe_const_variant` compilation in monolithic graphics pipelines (`tu_compile_shaders()`) until `ir3_trim_constlen()` confirms actual `> 512` const overflow (`-21%` to `-33%` cold shader compile, live *Link's Awakening* `-24%` to `-50%`).
* **Patch 50** (`50-tu-bind-pipeline-static-dedup-and-push-template.patch`): fixes Patch 27 `tu_CmdBindPipeline` static-state ping-pong triggered by `vkCmdBindVertexBuffers2(..., pStrides)` setting `MESA_VK_DYNAMIC_VI_BINDING_STRIDES`, masks precompiled `static_state_mask` out of `dyn.dirty` in `tu6_draw_common()`, and adds deduplication to `tu_update_push_descriptor_set_with_template<CHIP>()` (`N3DS3` `-42.8%` CPU / `+28.7%` FPS, `SW2` `+15.4%`, push-template `-81.8%`).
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
2. Download `Turnip-Duo-v14.6.zip` (or the latest release).
3. Open your emulator (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**, **Azahar**, **Cemu**).
4. Import the `.zip` in the GPU Driver Manager and select **Turnip Duo v14.6**.

---

## Building From Source

```bash
# Verify all 38 patches apply with zero fuzz against the pinned Mesa commit
BUILD_VERSION=14.6 MESA_REF=dbfb907dbf0dcc32f49434c7d4d1ba81876ad280 PATCH_ONLY=1 bash turnip_builder.sh

# Build Android AdrenoTools ZIP (Full LTO + static libzstd 1.5.7 + ARMv8.6-A Cortex-A720)
BUILD_VERSION=14.6 MESA_REF=dbfb907dbf0dcc32f49434c7d4d1ba81876ad280 bash turnip_builder.sh

# Optional: build with an on-device merged Clang 21 PGO profile
BUILD_VERSION=14.6 MESA_REF=dbfb907dbf0dcc32f49434c7d4d1ba81876ad280 ANDROID_PGO=/path/to/duo.profdata bash turnip_builder.sh
```

Build overrides: `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, `ANDROID_LTO=full|thin|false`, `ANDROID_ZSTD=1|0`, `ANDROID_PGO=off|gen|<profdata>`, `BUILD_TARGET=android|glibc|zink`.

---

## Credits & Licenses

* **Mesa Freedreno Project**: Mesa graphics development team (MIT License).
* **Base Patch Set**: vauzi (`sw` branch) and WinNative-Emu (IMapper5 / UBWC swapchain).
* **Adreno 722 Hardware Profiling & Earlier Duo Releases**: sherft2607.
* **v8–v14.6 Upstream Rebases, Patches 20–50, PGO Toolchain & Duo Testing**: chendo24 (with Gemini Neon).
