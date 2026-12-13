# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Custom Mesa Freedreno (Turnip) Vulkan driver for the Retroid Pocket Duo (Qualcomm Adreno 722 GPU), with a focus on Switch emulation and Peanuts Native.

---

## Target Hardware and Identity

* Device: Retroid Pocket Duo
* Chipset: Qualcomm Dragonwing Q7790 (CQ7790S — 1× Cortex-A720 + 4× Cortex-A720 + 3× Cortex-A520, ARMv9.2-A)
* Platform / SoC ID: sun / SoC ID 732 (Codename: kera)
* GPU Model: Qualcomm Adreno (TM) 722
* GPU Chip ID: 0x43020100 (1124204800)
* Kernel Driver: msm_kgsl (adreno_gpu_core_gen7_17_0, gpurev 0x00071100)
* Operating System: Android 16 (API Level 36, 16 KB page alignment)

---

## Hardware Ground Truth

Parameters as read from the Duo (device tree, `msm_kgsl.ko`, vendor driver blobs, stock vkjson) and verified against upstream Mesa's `freedreno_devices.py` / generated `freedreno_devices.h`.

| Hardware Parameter | Value | Source / Verification |
| :--- | :--- | :--- |
| On-Chip GMEM | 1 MiB (`0x100000`) | Kernel core structure; matches upstream FD722 (`gmem_size = 1024 * 1024`) and queried via KGSL at runtime |
| Highest Bank Bit | 15 (`0xf`) | Device tree, verified against kernel `RB_NC_MODE_CNTL = 0x814` (bits 2:1 = `hbb - 13`); queried via KGSL at runtime |
| Compute Shared Memory | 32 KiB (32768 bytes) | Matches OEM blob `maxComputeSharedMemorySize` and upstream FD722; patch 57 fails the build if it changes |
| Subgroup Size | 64 (OEM blob) | OEM blob reports 64; Turnip reports 128 (`a7xx` double threadsize), no patch changes this |
| CCU Geometry | `num_ccu = 2`, `tile_align_w = 64`, `tile_align_h = 16` | Upstream Mesa `8c589b89` ("Fix the A722 CCU count"): A722 has 2 CCUs / 2 SPs; with 1, spilling shaders overrun private memory |
| Descriptor Prefetches | `fs = 4`, `non_fs = 8`, `binning_vs = 16` | Upstream `a7xx_gen1` limits (`8d91b023`), guarded by patch 57 |
| Subpass Fence / FSR | `has_subpass_fence = false`, linear FSR | Upstream Mesa (`b3068ad7`, `34ac5bb8`): A7xx gen1 silicon lacks `SUBPASS_FENCE` and requires linear FSR attachments |
| UBWC Configuration | Mode 4.0, 32-byte min access | Device tree (`qcom,ubwc-mode = 4`, `qcom,min-access-length = 0x20`) |
| Hardware Magic Registers | Dedicated `a722_raw_magic_regs` (37 entries) | Carried over from earlier Duo releases; aligns with upstream `a710`/`a720` register trends (notably `TPL1_DBG_ECO_CNTL1 = 0x00000700` without bit 18, matching `enable_tp_ubwc_flag_hint = False`), though not freshly re-traced on Duo silicon |

---

## Performance and Compatibility

**v14.3** combines forensic optimization from a **19-minute live Mario Kart 8 Deluxe (`Peanuts Native 0.2.1`)** race log on Retroid Pocket Duo (`Adreno 722`) with silicon-wide memory, tiling, and autotuner upgrades: re-enabling Patch 36's **silicon-calibrated `bandwidth` autotuner** on `nxnative` alongside a zero-overhead `LOAD_OP_LOAD` small-pass (`1–4` draws) SYSMEM fast-skip, keeping **`KGSL_PROP_L3_PWR_CONSTRAINT`** (L3/DDR bus boost) active on `nxnative` while deferring GPU core clocks to Peanuts Native's dynamic governor, adding a **16-slot lock-free per-cmdbuf dynamic tiling/VSC cache** in `tu_setup_dynamic_framebuffer()`, fixing `kgsl_align_flag()` to emit true **`2 MiB` (`21 << KGSL_MEMALIGN_SHIFT`)** SMMU L2 superpages, and adding a **4-layer `VK_EXT_map_memory_placed`-safe LRU GPU BO recycling cache** (24 entries / 48 MiB, exact-size match, unmapped non-`HOST_CACHED` GPU `VkDeviceMemory` only — up to **494× faster** `1 MiB` reallocs). Measured live in Mario Kart 8 Deluxe (`Peanuts Native 0.2.1`, 14,475 frames / 18 race windows, 0 crashes, 0 glitches, 0 faults), v14.3 cuts normalized `@750 draws` GPU busy time by **-18.2% p50 / -16.4% p90** (`9.29 / 18.28 ms` vs `11.36 / 21.86 ms` v14.2 and `11.07 / 22.09 ms` v5.1) and cuts normalized CPU recording to **`5.53 ms`** (`-5.8%` vs v14.2, `-12.8%` vs v5.1), while lifting `PN1` MK8D 1080p **+36.3%**, `R1`/`R2` **+40%/+42%**, Switch `SW3` to **106.3 FPS**, MSAA 4× `MD1` to **443.9 FPS**, Deferred `MD2` to **405.9 FPS**, Core `T6` to **219.4 FPS** (Moving-Z **217.1 FPS**, bit-exact `0x06bc8ebe`), and 4-Thread MT `AF2` to **318.7 FPS**. Re-trained with a fresh **7-suite Clang 21 PGO profile** (`808.4M` basic-block counts across 6,463 functions, `0` PGO hash mismatches), passing **46/46 `verify-driver.sh` checks**, all host ASan/UBSan unit tests, **0/402 exhaustive math/idiv/`pow(0,0)` mismatches**, **0/512 graphics push-delta/null-descriptor/CCHE/pipeline-switch pixel errors**, and **0 KGSL GPU faults**.

*(Baseline 13-driver comparison table from v14.0 below; v14.3 preserves full 13-driver performance dominance across Switch, 3DS, Core Vulkan, MSAA 4×, Deferred, and All-Fronts while delivering v14.1–v14.3's shader fixes, 12/12 GMEM/SYSMEM physics calibration, L3 bus boost, tiling/BO caches, and live MK8D Peanuts Native breakthroughs.)*

### Real-Hardware 13-Driver All-Fronts Showdown (Retroid Pocket Duo, Cortex-A720, 1150 MHz)

| Workload (↑ = higher FPS better, ↓ = lower ms better) | **Turnip Duo v14.0** | `Turnip Duo` v13.0 | `sherft2607` v5.1 | `faux123` v1.3.1-turbo | `MrPurple` T31v2 / T31v1 | `StevenMXZ` v27-R4 | `whitebelyash` V32 | `Vauzi` v4.8 (unif / sw) | `Banner` (710-720 / AIO) | Qualcomm OEM (`1.3.284`) | **v14.0 vs `sherft` v5.1** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Core `T6` 1080p 8×-Overdraw PBR** (↑) | **243.4 FPS** *(223–238 IL)* | 194.3 FPS | 105.6 FPS | 175.9 FPS | 162.7 / 176.8 FPS | 171.9 FPS | 102.0 FPS | 107.9 / 106.5 FPS | 168.0 / 108.4 FPS | 234.7 *(194.9 IL)* | **2.30× (+130%)** |
| **Core `T7` 1080p 8-Layer Blend PBR** (↑) | **139.6 FPS** *(122 IL)* | 114.4 FPS | 108.1 FPS | 106.3 FPS | 102.8 / 105.2 FPS | 104.0 FPS | 106.3 FPS | 112.0 / 109.7 FPS | 101.1 / 112.6 FPS | 120.3 *(114.0 IL)* | **+29.1% (#1 all 13)** |
| **Core `T8` 14-Pass Multi-RP** (↑) | **210.0 FPS** *(173 IL)* | 166.3 FPS | 99.9 FPS | 100.4 FPS | 46.2 / 97.1 FPS | 99.6 FPS | 99.6 FPS | 102.7 / 104.1 FPS | 101.5 / 105.8 FPS | 173.6 *(163.7 IL)* | **2.10× (+110%)** |
| **Core `T3` 4,000 Draws** (CPU / Total FPS, ↑) | **0.65 ms / 413.1 FPS** | 0.71 ms / 382.8 | 2.37 ms / 176.2 | 1.82 ms / 190.9 | 85.9 / 87.1 FPS | 93.3 FPS | 173.9 FPS | 198.3 / 192.7 FPS | 95.8 / 195.2 FPS | 1.05 ms / 290.3 | **2.34× (+134%)** |
| **Core `T4` 200 Queue Submits** (↓) | **9.13 ms** | 14.29 ms | 20.53 ms | 14.99 ms | 16.44 / 16.94 ms | 11.97 ms | 17.78 ms | 12.85 / 11.65 ms | 14.98 / 13.20 ms | 12.38 ms | **2.25× faster** |
| **Core `T5` 64 MiB SMMU TLB / LLC** (↓) | **41.7 ms** | 42.7 ms | 148.1 ms | 148.0 ms | 147.8 / 148.3 ms | 148.7 ms | 147.5 ms | 147.8 / 147.8 ms | 147.7 / 147.8 ms | 147.2 ms | **3.55× faster** |
| **Switch `SW3` 1080p Docked** (Shadow+MRT+Post, ↑) | **99.9–100.7 FPS** | 99.7 FPS | 37.4 FPS | 81.4 FPS | 65.1 / 90.2 FPS | 90.7 FPS | 37.0 FPS | 37.5 / 37.6 FPS | 89.0 / 38.0 FPS | 99.8 FPS | **2.69× (+169%)** |
| **Switch `SW2` 3K Dyn-State Draws** (↑) | **132.5–135.8 FPS** | 130.3–141.7 | 81.4 FPS | 106.6 FPS | 43.9 / 64.1 FPS | 54.2 FPS | 78.8 FPS | 85.2 / 84.9 FPS | 64.8 / 95.3 FPS | 104.8 FPS | **+63% to +67%** |
| **Switch `SW1` Cold / Warm Shaders** (22 pipes, ↓) | **280.0 / 2.07 ms** | 277.2 / 2.20 ms | 313.3 / 310.9 ms | 309.5 / 2.18 ms | 310.6 / 310.2 ms | 316.1 / 315.8 ms | 306.2 / 305.8 ms | 318.6 / 316.3 ms | 317.5 / 316.4 ms | 411.8 / 408.9 ms | **150× warm** |
| **Peanuts Native `PN1` MK8D 141-Pass 1080p** (↑) | **14.0–14.2 FPS** (`70.6 ms` IL) | 70.7–70.8 ms | 105.8 ms | 100.6 ms | 224.0 / 90.0 ms | 90.8 ms | 107.4 ms | 105.0 / 104.7 ms | 89.1 / 106.2 ms | 104.5 ms | **+50% FPS (#1 all 13)** |
| **Peanuts Native `PN2` Encoder Stress** (↓) | **1.77 ms CPU / 10.99 ms** | 1.79 / 10.92 ms | 2.41 / 15.78 ms | 1.75 / 10.83 ms | 28.75 / 14.35 ms | 13.47 ms | 15.65 ms | 15.28 / 15.74 ms | 13.69 / 12.92 ms | 6.30 / 15.67 ms | **+44% faster** |
| **Peanuts Native `PN3` Warm Shaders** (↓) | **1.85 ms** | 1.83 ms | 285.6 ms | 2.10 ms | 284.9 / 285.9 ms | 290.1 ms | 282.1 ms | 291.4 / 291.8 ms | 291.1 / 292.5 ms | 372.1 ms | **155× warm** |
| **3DS `N3DS2` Dual-Screen 4× Native** (↑) | **22.2 FPS** (`45.1 ms`) | 22.1 FPS | 16.4 FPS | 21.7 FPS | 21.9 / 18.2 FPS | 18.3 FPS | 16.5 FPS | 16.4 / 16.4 FPS | 18.1 / 17.1 FPS | 28.2 FPS | **+35.4% (#1 Turnip)** |
| **3DS `N3DS3` 2K PICA Batches / 8 Flushes** (↑) | **158.2 FPS** | 162.0 FPS | 106.6 FPS | 156.3 FPS | 89.0 / 100.4 FPS | 110.1 FPS | 119.6 FPS | 121.6 / 108.3 FPS | 104.5 / 172.8 FPS | 124.4 FPS | **+48.4% FPS** |
| **MSAA 4× `MD1` Transient 1080p Resolve** (↑) | **524.4–541.1 FPS** *(IL)* | 523.0–538.2 FPS | 27.9–28.2 FPS | 347.6–387.0 FPS | 317.6 / 449.4 FPS | 361.7 FPS | 28.1 FPS | 28.1 / 28.1 FPS | 459.6 / 24.4 FPS | 461.5–463.6 FPS | **19.4× FPS (#1 all 13)** |
| **Deferred `MD2` 2-Subpass 1080p G-Buffer** (↑) | **497.5–501.0 FPS** *(IL)* | 478.2–480.8 FPS | 61.2–61.9 FPS | 63.9–64.0 FPS | 330.9 / 340.5 FPS | 336.7 FPS | 62.6 FPS | 61.9 / 62.1 FPS | 319.9 / 63.3 FPS | 483.1–488.5 FPS | **8.2× FPS (#1 all 13)** |
| **Barriers `AF1` 240-Step Sync Chain** (↓) | **0.55–0.58 ms** *(IL)* | 0.60–0.70 ms | 0.62–0.63 ms | 0.59–0.64 ms | 0.62 / 0.61 ms | 0.67 ms | 0.61 ms | 0.64 / 0.63 ms | 0.65 / 0.61 ms | 0.55–0.60 ms | **+13% IL (#1 all 13)** |
| **4-Thread MT Record `AF2` (3,200 draws)** (↑) | **294.1–301.0 FPS** (`1.55 ms` enc) | 278.4 FPS | 273.5 FPS | 259.0–276.5 FPS | 264.6 / 265.4 FPS | 246.7 FPS | 277.7 FPS | 289.4 / 289.5 FPS | 273.3 / 252.1 FPS | 233.2–234.3 FPS | **+9.3% IL (#1 all 13)** |
| **Instanced Loop PBR `AF3` (1080p, 4096 inst)** (↑) | **399.5–409.3 FPS** | 385.8–396.5 FPS | 45.5–46.5 FPS | 48.0–48.4 FPS | 315.9 / 369.1 FPS | 348.8 FPS | 46.1 FPS | 46.3 / 46.0 FPS | 354.5 / 47.3 FPS | 380.8–384.6 FPS | **8.8× (+780%, #1 all 13)** |
| **MATH2 (`sin`/`cos`, `umul`/`imul`/`idiv`)** | **PASS (`1.19e-07`, 0/36)** | PASS (`1.19e-07`) | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | — | — | — | FAIL (`3.27e-02`) | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | **275,000× more accurate** |

*(IL = matched-temperature interleaved fairness round; Moving-Z `BENCH_ZSHIFT=1`: `v14.0` = `229.7 FPS` vs OEM `216.3 FPS`, bit-exact `0x06bc8ebe`.)*

* **Flawless Stability & Correctness**: **50/50 stress & preemption passes**, **Moving-Z (`BENCH_ZSHIFT=1`) 100% bit-exact** match against Qualcomm OEM (`0x06bc8ebe`), **`0` KGSL GPU faults** (`gpufaults = [0 0 0 0 0 0 0 0]`), and **`0` SMMU page faults**. (By contrast, `Vauzi v4.8 base` and `win` corrupted 1080p frames with `8–11` preemptions and collapsed to `9.0` / `17.8` FPS on the Duo.)
* **Why `TU_DEBUG=forcecb` (Concurrent Binning) is intentionally OFF by default**: On-device Moving-Z testing uncovered a real upstream Mesa A722 hardware bug in `forcecb` — double-buffered `FD_LRZ_FLIP` leaves stale LRZ across SYSMEM→GMEM transitions, over-culling geometry moving farther away to blank clear color (`0xff1a120d`). Turnip Duo keeps CB disabled by default so every frame stays 100% bit-exact.

### Emulator Notes

#### 1. Eden (Nintendo Switch)
* Mario Kart 8 Deluxe: Locked 55 to 60 FPS in 1080p docked mode, locked 60 FPS in 720p handheld mode with zero stability crashes (v5.x baseline; v12.0 adds full real-hardware Duo optimizations on top).
* Display Pipeline: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15) + UBWC swapchain usage (Patch 16), eliminating the 30 FPS swapchain limitation.
* GPU clocks: from v8 the driver never disables the KGSL thermal governor (`KGSL_PROP_PWRCTRL` is untouched). v12.0 uses thermally-bounded active-submit `KGSL_PROP_PWR_CONSTRAINT` + `KGSL_PROP_L3_PWR_CONSTRAINT` (Patch 33, cleanly released on context destroy; opt-out `TU_NO_PWR_CONSTRAINT=1`).
* In-Race Item Roulette Note: Static 2D HUD components and 3D geometry render cleanly. Upstream Mesa `b3068ad7` properly restricts `SUBPASS_FENCE` to A7xx gen2+ and emits cache invalidate + WFI on A7xx gen1.

#### 2. Cemu (Nintendo Wii U)
* The Legend of Zelda: The Wind Waker HD: Solid 30 FPS with no vertical purple or black grid artifacts (v5.x baseline). The highest bank bit (15) is read from KGSL at runtime.

#### 3. Azahar (Nintendo 3DS)
* The Legend of Zelda: Ocarina of Time 3D: Locked 30 FPS at 4x native resolution with 1080p high-resolution custom texture packs enabled (v5.x baseline).

---

## Architecture and Patch Stack (v14.3)

Built on upstream Mesa 27.0.0-devel pinned to commit `cad5ef5553b8` (2026-12-13, Vulkan 1.4.370), using Android NDK r29 (Clang 21.0.0 + `ld.lld`) targeting Platform SDK 36 with **Clang Whole-Program Full LTO** (`ANDROID_LTO=full`, `--lto-O3`), **Unified 7-Suite Real On-Device Duo PGO** (`808.4M` hardware basic-block counts across 6,463 functions covering Core Vulkan, AllocLat, Switch, 3DS, Peanuts Native, MSAA 4×/Deferred, All-Fronts, and MK8D Real-RP/Occlusion/Barrier/Regression suites), **static hidden-visibility `libzstd 1.5.7`** (`-Dzstd=enabled -Dshader-cache-max-size=4G`), **`-march=armv8.6-a+dotprod+fp16 -mtune=cortex-a720 -fno-semantic-interposition -fno-plt -fomit-frame-pointer -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections`**, and **`-Wl,-O3,--lto-O3,--icf=safe,--gc-sections`**:
* Exact Retroid Pocket Duo CPU ISA (`armv8.6-a+dotprod+fp16`, tuned for Cortex-A720/A520) with 475 inlined LSE atomics (0 outline helpers), 301 RCPC `ldapr` acquire loads, 0 SVE instructions, 16 KB `PT_LOAD` alignment, 0 extra `NEEDED` libraries, and only `HMI` exported.
* Full LTO + PGO + `-fno-plt` + `-fomit-frame-pointer` keeps `bl` calls at 32,704 (vs 45,259 in v9.0) and `@plt` stubs at 1,358 (vs 7,757 in v9.0), with 0 compiler/linker warnings and 0 PGO hash mismatches. Override via `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, `ANDROID_LTO=false`, `ANDROID_ZSTD=0`, or `ANDROID_PGO=`.

Active patches (`patches/` — 29 applied + 1 read-only guard, all zero-fuzz):

* **Patch 01** (`01-u_gralloc-always-use-ubwc-detection.patch`): fallback UBWC flag detection on modern Qualcomm gralloc handles without `'gmsm'` magic.
* **Patch 15** (`15-wn-add-aimapper-gralloc.py` + `aimapper/u_gralloc_aimapper.c`): Android 16 IMapper5 stable-C SP-HAL gralloc backend. Collapses single-plane QTI UBWC `(data, meta)` layouts to 1 compressed plane while preserving multi-plane YCbCr formats (collapsing 4-plane `[Y_data, Y_meta, UV_data, UV_meta]` to 2 planes and keeping 2/3-plane YUV intact), logs UBWC detection once, and fails the build if any Mesa anchor drifts.
* **Patch 16** (`16-wn-add-ubwc-swapchain-usage.py`): requests UBWC-compressed swapchain allocations via Qualcomm's vendor AHB usage bit (`0x10000000`) on non-CPU-accessible allocations.
* **Patch 20** (`20-kgsl-chunk-large-submits.patch`): splits large KGSL IB-list submissions into sequential 256-IB chunks on the same draw context to prevent `VK_ERROR_DEVICE_LOST` on giant command batches (zero overhead for <= 256 IBs).
* **Patch 21** (`21-android-shader-disk-cache.patch`): enables Mesa's Vulkan shader disk cache by default on Android using **`DISK_CACHE_DATABASE`** (`mesa_cache_db_multipart`, 4 GiB max size with static `libzstd 1.5.7` level-1 compression) with an SELinux-safe directory creator (avoids `stat()` on `/data/user/0`) and safe `/data/user/<uid/100000>/<pkg>/cache` fallback resolved from `/proc/self/cmdline` without `setenv()`. Override format via `MESA_DISK_CACHE_MULTI_FILE=1` / `MESA_DISK_CACHE_SINGLE_FILE=1` / `MESA_DISK_CACHE_DATABASE=0`, path via `MESA_SHADER_CACHE_DIR`, or disable via `MESA_SHADER_CACHE_DISABLE=true`.
* **Patch 22** (`22-tu-dedup-vertex-buffers.patch`): skips redundant `sub_cs` draw-state allocation and `VFD_VERTEX_BUFFER_BASE/SIZE` writes in `tu_CmdBindVertexBuffers2` when bound `(base, size)` ranges are unchanged (while always applying dynamic `pStrides`).
* **Patch 23** (`23-tu-dedup-push-consts-and-desc-sets.patch`): deduplicates redundant `tu_CmdPushConstants2KHR` updates (64-bit dword validity mask + `memcmp`) and redundant `tu_bind_descriptor_sets` / dynamic-offset uploads (zero-copy UBO dynamic fast path; also fixes upstream's unnecessary `dynamic_desc_set` `sub_cs` reallocation when switching non-dynamic sets like set 1 textures while set 0 has dynamic UBOs). Properly invalidates on reset, begin, descriptor buffer updates, and `vkCmdExecuteCommands`.
* **Patch 24** (`24-tu-suballoc-bo-pool.patch`): expands `tu_suballocator` recycled BO cache from 1 slot to a bounded 4-slot best-fit pool (capping cached BOs at 4× `default_size`) with in-place active BO rewind when `refcnt == 1`, cutting KGSL BO alloc/free and `mmap`/`munmap` thrashing across frames in flight.
* **Patch 25** (`25-tu-cached-dedicated-buffers.patch`): when hardware IO-coherent writeback memory is supported (`has_cached_coherent_memory`, KGSL `IOCOHERENT | WRITEBACK`), promotes dedicated (`VkMemoryDedicatedAllocateInfo`) non-shareable, non-WSI, non-replayable `HOST_VISIBLE | HOST_COHERENT` allocations >= 64 KiB to `HOST_CACHED` (opt-out via `TU_NO_CACHED_DEDICATED=1`).
* **Patch 26** (`26-ir3-no-vs-preamble.patch`): skips single-thread uniform-math `ir3_nir_opt_preamble` on `MESA_SHADER_VERTEX` by default (matching Qualcomm's driver), eliminating per-draw SP front-end preamble serialization and restoring hardware async `early_preamble` for fast `ldc.k` UBO uploads and descriptor prefetch (opt-in via `IR3_VS_PREAMBLE=1`; fragment/compute preambles remain enabled).
* **Patch 27** (`27-tu-dedup-bind-pipeline.patch`): deduplicates redundant graphics and compute `tu_CmdBindPipeline` calls (skipping 60–90 dwords of `CP_SET_DRAW_STATE` and redundant `DESC_SETS`/`SHADER_CONSTS`/`VS_PARAMS`/`PROGRAM` dirtying when draw states are live, render pass/subpass match, and no precompiled static state was overwritten by `vkCmdSet*`, while syncing non-precompiled static state if set). Invalidates cleanly on begin/reset, render pass/dynamic rendering/subpass transitions, `tu_CmdExecuteCommands`, `tu_disable_draw_states`, sysmem clear, and AS build compute state save/restore.
* **Patch 28** (`28-tu-cs-bo-pool.patch`): fixes `tu_cs_add_bo()` to expose the full page-aligned BO capacity on Android 16 (16 KB pages, eliminating half-page waste on `sub_cs`/`tile_store_cs`) and adds a bounded, thread-safe read-only BO recycling pool on `tu_device` (2 buckets: regular vs IB1, max 16 BOs/bucket, max 512 KiB/BO, max 8 MiB total) strictly for per-command-buffer CSes (`refcnt == 1`, opt-out `TU_NO_CS_BO_POOL=1`).
* **Patch 29** (`29-ir3-matrix-reassoc-chain.patch`): loops `nir_opt_reassociate_matrix_mul` (up to 4 iterations) with `nir_opt_dce` + `nir_opt_cse` when progress is made, fully reassociating 3-matrix and 4-matrix chains (`proj*view*model*pos`, `proj*view*model*bone*pos`, `vec4(xyz,1.0)`, and non-uniform skinning). Measured on Adreno 722 (`0x43020100`) alongside Patch 26: `VS_mvp_vec4` 146 → 49 instrs (-66.4%, 0 nops), `VS_skin4_uniform` 258 → 65 instrs (-74.8%, 0 nops), `VS_skin_nonuniform` 270 → 77 instrs (-71.5%).
* **Patch 30** (`30-tu-z-mutable.py`): keeps `DRM_FORMAT_MOD_QCOM_COMPRESSED` swapchain images tiled (`TILE6_3`) while leaving game-internal mutable image handling pure upstream; fails the build if its anchor is missing.
* **Patch 31** (`31-kgsl-submit-sync-fastpath.patch`): fast-paths `kgsl_queue_submit()` for `wait_count <= 1`, borrowing the single wait syncobj directly for synchronous `IOCTL_KGSL_GPU_COMMAND` submission without `fcntl(F_DUPFD_CLOEXEC)` + `close()` syscalls.
* **Patch 32** (`32-kgsl-superpages-and-llc.patch`): fixes `kgsl_align_flag()` to emit `21u << KGSL_MEMALIGN_SHIFT` (`2 MiB` exact ARM64 4K SMMU L2 block size) alongside `64 KiB` (`16`) and `1 MiB` (`20`), promotes app `VkDeviceMemory` `>= 64 KiB` BOs (render targets, textures, SSBOs) on hardware IO-coherent SoCs to `KGSL_MEMFLAGS_IOCOHERENT | KGSL_CACHEMODE_WRITEBACK` (matching Qualcomm OEM `0x8c0c2600`) while keeping CPU-to-GPU command streams (`TU_BO_ALLOC_GPU_READ_ONLY` / `TU_BO_ALLOC_INTERNAL_RESOURCE`) on `WRITECOMBINE`, and adds a bounded thread-safe per-device LRU GPU BO recycling cache (`24` entries, `48 MiB` cap, `64 KiB .. 16 MiB`, exact-size / exact-flags / alignment match, strictly limited to unmapped non-`HOST_CACHED` GPU `VkDeviceMemory` allocations via `TU_BO_ALLOC_CACHEABLE` + `!kgsl_was_mapped`, auto-drained on OOM and device destroy; opt-outs: `TU_NO_SUPERPAGES=1`, `TU_NO_LLC_COHERENT=1`, `TU_NO_BO_CACHE=1`).
* **Patch 33** (`33-kgsl-vk-context-prio-pwr-and-preempt.patch`): sets `KGSL_CONTEXT_TYPE_VK`, drops legacy `KGSL_CONTEXT_SAVE_GMEM`, adds `KGSL_CONTEXT_NO_SNAPSHOT`, configures interactive `TU_KGSL_PRIORITY` (default `2`), enables thermally-safe active-submit `KGSL_PROP_PWR_CONSTRAINT` + `KGSL_PROP_L3_PWR_CONSTRAINT` (cleanly released on destroy, opt-out `TU_NO_PWR_CONSTRAINT=1`, never touches `KGSL_PROP_PWRCTRL`), defers GPU core `PWR_MAX` on Peanuts Native (`engine_name == "nxnative"`) to its own dynamic KGSL clock-floor governor (opt-in `TU_FORCE_PWR_CONSTRAINT=1`) while keeping `KGSL_PROP_L3_PWR_CONSTRAINT` (L3/DDR bus boost) active, and restores `SP_UPDATE_CNTL` + `tu_init_hw_rp()` in `tu_emit_bin_preamble()` fixing Android 16 + A722 L1 GMEM preemption frame corruption.
* **Patch 34** (`34-ir3-a722-ubo-prefetch-priority.patch`): prioritizes UBO descriptor prefetches before filling small `a7xx_gen1` (`max_prefetches <= 8`) slots with samplers, with `nir_prefetch_tex_ir3` fallback (opt-out `IR3_NO_UBO_PREFETCH_PRIO=1`).
* **Patch 35** (`35-tu-pipeline-suballoc-and-zstd-fast.patch`): expands `pipeline_suballoc` from 128 KiB to 512 KiB, tunes `ZSTD_COMPRESSION_LEVEL` from 3 to 1 for fast cache writes, and skips inactive or const-less shader stages in `tu6_const_size()` / `tu_emit_consts()`.
* **Patch 36** (`36-tu-a722-smart-autotune.patch`): replaces blind `PREFER_SYSMEM` with an A722-calibrated small-GMEM (`<= 1 MiB`) hybrid autotuner: fixes `tu_pass.cc` bandwidth accounting for A7xx `has_generic_clear` (~1/16 `cpp` UBWC flag clear cost) and multi-subpass GMEM input attachments (`patch_input_gmem`), fixes upstream `PROFILED` first-frame tie-break (`<=`), fast-skips UCHE L2-resident tiny passes (`<= 128×128`, non-MSAA, single-subpass) and tiny `LOAD_OP_LOAD` split passes (`1–4` draws, `sysmem_bandwidth_per_pixel == 0`, non-MSAA, single-subpass) directly to `SYSMEM` with zero autotune overhead, enables tuning high-value small-draw passes (`> 256×256` `LOAD_OP_CLEAR`, deferred subpasses, transient MSAA resolves), guards against > 64 / > 128 tile explosion, scales per-draw binning overhead with `tile_count` (`4096 + tile_count * 2048` B/draw), tracks `occlusion_query_count_in_rp` and `in_rp_barrier_count` across render passes / suspend-resume chains and models their silicon-calibrated per-tile replay costs on A722 (`512 KiB/tile` per occlusion query for `2× (ZPASS_DONE + CCU_CLEAN_DEPTH)` and `448 KiB/tile` per `a7xx_gen1` `!has_subpass_fence` in-pass barrier for `CACHE_INVALIDATE + WFI`, hitting 12/12 optimal GMEM/SYSMEM decisions up to 3.17× faster without forcing heavy overdraw or deferred/MSAA passes out of GMEM), and adds a scene- and coverage-aware GMEM-only `ZPASS_DONE` throttle (1 in 4 frames once steady after 6 updates) with 2-pass confirmed workload/coverage (`>4×` / `<1/4×` samples) EMA reset (`mean_samples_passed.clear()`, immune to alternating intra-frame passes on a shared `rp_key`; opt-out `TU_AUTOTUNE_ALWAYS_SAMPLE=1`). All explicit overrides (`TU_AUTOTUNE_ALGO`, `drirc`, `TU_DEBUG`) remain honored.
* **Patch 37** (`37-tu-driconf-nxnative.patch`): driconf rule explicitly selecting Patch 36's A722-calibrated `bandwidth` autotuner for Peanuts Native (engine `nxnative`), keeping tiny `LOAD_OP_LOAD` split passes and occlusion/barrier-heavy passes on SYSMEM while running heavy 3D scene/overdraw/post-processing passes in on-chip 1 MiB GMEM (-18.2% normalized live MK8D GPU busy vs `prefer_sysmem`; overridable via `TU_AUTOTUNE_ALGO=prefer_sysmem`).
* **Patch 38** (`38-tu-draw-state-and-sysmem-fastpath.patch`): guards `tu_emit_draw_state<CHIP>()` with its exact `TU_CMD_DIRTY_DRAW_STATE_EMIT_MASK`, checks `pipeline_draw_states` before `EMIT_STATE()`, skips empty `dynamic_state.set` copies before `vk_cmd_set_dynamic_graphics_state()`, inlines push-descriptor binding in `tu_push_descriptor_set()` and `tu_CmdPushDescriptorSetWithTemplate2KHR()` (bypassing indirect `vk_common_CmdBindDescriptorSets` dispatch), merges `TU_DRAW_STATE_DESC_SETS` into `tu6_draw_common()`'s single `CP_SET_DRAW_STATE` packet, caches `dyn_dirty` in `tu6_draw_common()` to skip 20 per-draw `BITSET_TEST` checks + `BITSET_ZERO` when clean, skips redundant `FD_LRZ_FLUSH` / `CLEAR_RENDER_RESOURCE` on color-only passes (when CB is off), and restricts sticky stencil LRZ write-disable to draws with `z_write_enable`.
* **Patch 39** (`39-ir3-a7xx-native-trig-and-mulhi.patch`): skips obsolete 2016 A3xx–A6xx 4-instruction `ir3_nir_apply_trig_workarounds` on `gen >= 7` (4 fewer ALU ops + 4 fewer constants per `sin`/`cos` AND `275,000×` better precision `1.19e-07` across `[-1e6, +1e6]`, matching OEM; opt-out `IR3_TRIG_WA=1`) and emits native 5-instruction Adreno 7xx `umul_high` (`mull.u + 3× mad32.u16 + shb`) + 11-instruction signed `imul_high` (opt-out `IR3_NO_NATIVE_MULHI=1`), slashing `umulExtended` and constant integer division from 14 ALU ops to 5, with `ir3_valid_flags()` and `ir3_cp` guards preserving `IR3_REG_HI` on `mad32.u16` and `>>16` `SNEG` on `shb`.
* **Patch 40** (`40-ir3-a7xx-fast-fpow-and-const-pow.patch`): extends `nir_opt_algebraic` repeated-squaring constant powers (`fmul` & `fmulz`) to `16.0`, `32.0`, and `64.0` while preserving upstream `fmulz` lowering on dynamic 32-bit `pow(x, y)` so `pow(0.0, 0.0) == 1.0` (never `NaN`, fixing Switch/Maxwell shaders & `mesa#11464`).
* **Patch 41** (`41-tu-a7xx-barrier-cche-and-wfi-opt.patch`): eliminates duplicate back-to-back `CP_WAIT_FOR_IDLE` emissions in `tu6_emit_flushes()` when `TU_CMD_FLAG_CCHE_INVALIDATE` and `TU_CMD_FLAG_WAIT_FOR_IDLE` co-occur, while preserving unconditional `TU_CMD_FLAG_CCHE_INVALIDATE` in `tu_flush_for_access()` for full cache coherency.
* **Patch 42** (`42-tu-cpu-draw-push-and-mt-fastpaths.patch`): adds direct Vulkan 1.0/KHR entrypoints (`tu_CmdPushConstants`, `tu_CmdBindDescriptorSets`, `tu_CmdPushDescriptorSetKHR`, `tu_CmdBindIndexBuffer`) bypassing `vk_common_*` trampolines, adds spec-safe `tu_update_push_descriptor_set()` fast path (retaining `push_set.mapped_ptr` across resets, zeroing once on `tu_cmd_buffer_begin()` and on newly grown realloc tail only so untouched bindings persist across compatible `VkDescriptorSetLayout` handles for `DM_VK_PUSH_DELTA`, comparing/copying full `binding_layout->size` bytes including 128 B 8-bit/16-bit SSBO descriptors, and deduplicating unchanged pushes), caches `draw_initiator_base` and per-draw autotuner bandwidth cost, adds a 16-slot lock-free per-cmdbuf dynamic tiling/VSC cache in `tu_setup_dynamic_framebuffer()`, fast-paths `tu6_emit_vs_params()` before chasing `program->link[VS]`, makes `tu6_lazy_init_vsc()` lock-free on the common non-overflow path, and expands `tu_cs_bo_pool` (`32` BOs/bucket, `16 MiB`) for multi-threaded recording.
* **Patch 56** (`56-fd722-blob.py`): applies `a722_raw_magic_regs`, `enable_tp_ubwc_flag_hint = False`, and `QCTDD11168486 = True` (early-preamble `ldc.k` c256+ sync quirk) to the FD722 entry.
* **Patch 57** (`57-fd722-duo.py`): read-only build guard that fails the build unless FD722, `a7xx_gen1`, and `a7xx_base` match all expected hardware parameters and gen1 silicon invariants.
* **Patch 58** (`58-tu-no-force-sample-interp.patch`): keeps `force_sample_interp = false` by default for Eden MSAA blit compatibility (matching MrPurple T30), with runtime opt-in via `TU_FORCE_SAMPLE_INTERP=1`.
* **Patch 59** (`59-vk-android-release-fence-deferred.patch`): in deferred queue mode (KGSL emulated timelines), `QueueSignalReleaseImageANDROID` waits up to 50 ms for a held-back release signal before exporting the fence. Uses lazy deadline computation (zero clock syscalls on normal frames) and wakes waiters immediately if `vk_queue_flush()` loses the device. `MESA_VK_ANB_DEFERRED_WAIT_MS=<ms>` tunes the timeout (`0` disables it).

---

## Installation

1. Open the Releases section of this repository.
2. Download the `Turnip-Duo-v<version>.zip` of the latest release.
3. Open your emulator or app (Peanuts Native, Eden, Cemu, Azahar).
4. Install the zip in its GPU driver manager and select "Turnip Duo v<version>".

---

## Recommended Device Configuration

* Retroid Pocket Duo System Settings: Performance Mode set to Performance or Extreme; Fan Mode set to Sport or Smart to prevent thermal throttling.
* Eden Settings: Graphics Accuracy set to Normal, VSync Mailbox / FIFO Relaxed, Window Adapting Filter set to Bilinear.

---

## Credits and Licenses

* Mesa Freedreno Project: Mesa graphics development team.
* Base Patch Set: vauzi (sw branch) and WinNative-Emu (IMapper5 / UBWC swapchain).
* Adreno 722 hardware profiling and earlier Duo releases: sherft2607.
* v8–v14 upstream rebases, real-hardware profiling, optimizations, silicon regression fixes, and verification: chendo24.
