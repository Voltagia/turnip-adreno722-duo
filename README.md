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

**v12.1** was profiled, optimized, and head-to-head benchmarked directly on a physical **Retroid Pocket Duo** (`CQ7790S`, `Adreno 722`, `chip_id=0x43020100`, Android 16 SDK 36, `1150 MHz` max GPU clock, `1 MiB` GMEM, GPU/HTW LLC enabled) across both core Vulkan microbenchmarks **and** dedicated **Nintendo Switch (Eden/Yuzu/Maxwell)** and **Nintendo 3DS (Azahar/PICA200 Dual-Screen 4× Native)** emulation suites, alongside 41/41 automated ELF/ABI/16KB-alignment/LSE/RCPC/zero-SVE/Full-LTO checks (`verify-driver.sh`), zero compiler/linker warnings, zero PGO hash mismatches, Mesa's official `freedreno`/`ir3` unit test suite (`ir3_disasm`, `ir3_delay_test`, `fd5_layout`, `fd6_layout`), and cross-target `PATCH_ONLY=1` zero-fuzz checks (`android`, `zink`, `glibc`).

### Real-Hardware Switch & 3DS Emulation Showdown (Retroid Pocket Duo, Cortex-A720, 1150 MHz)

| Workload | **Turnip Duo v12.1** | `sherft2607` v5.1 | `faux123` v1.3.1-turbo | `Vauzi` v4.8 (sw / unif) | `Banner` 12-12 (710-720 / AIO) | Turnip Duo v11.0 | Qualcomm OEM (`1.3.284`) | **v12.1 vs `sherft` v5.1** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Switch Cold Shaders** (22 pipes, ↓) | **277.9 ms** | 311.4 ms | 311.2 ms | 317.7 / 316.3 ms | 316.2 / 315.9 ms | 351.6 ms | 407.4 ms | **-10.8% faster** |
| **Switch Warm Disk Cache** (22 pipes, ↓) | **2.18 ms** | 311.0 ms | 2.29 ms | 316.0 / 316.4 ms | 316.2 / 316.7 ms | 2.78 ms | 408.3 ms | **142× faster** |
| **Switch 3K Dyn-State Draws** (CPU / Total, ↑) | **1.51 ms / 133.6 FPS** | 2.69 ms / 82.8 FPS | 2.31 ms / 105.3 FPS | 85.5 / 85.4 FPS | 64.6 / 94.8 FPS | 2.10 ms / 104.2 FPS | 2.51 ms / 105.2 FPS | **+61% FPS (1.78× CPU)** |
| **Switch 1080p Docked Frame** (Shadow+MRT+Post, ↑) | **99.7 FPS** (`10.03 ms`) | 37.5 FPS (`26.70 ms`) | 81.3 FPS (`12.29 ms`) | 37.4 / 37.4 FPS | 88.5 / 38.0 FPS | 91.3 FPS (`10.96 ms`) | 99.1 FPS (`10.09 ms`) | **+166% (2.66× FPS)** |
| **3DS PICA200 Warm Disk Cache** (19 pipes, ↓) | **1.45 ms** | 104.6 ms | 1.33 ms | 106.0 / 105.3 ms | 105.5 / 105.7 ms | 1.78 ms | 203.6 ms | **72× faster** |
| **3DS Dual-Screen 4× Native** (`1600×960`+`1280×960`, ↑) | **22.2 FPS** (`45.0 ms`) | 16.7 FPS (`59.9 ms`) | 21.7–21.9 FPS | 16.7 / 16.7 FPS | 18.1 / 17.0 FPS | 22.0 FPS (`45.4 ms`) | 28.4 FPS (`35.3 ms`) | **+33% FPS (#1 Turnip)** |
| **3DS 2K PICA Batches / 8 Flushes** (CPU / Total, ↑) | **1.67 ms / 135.3 FPS** | 2.33 ms / 103.4 FPS | 1.75 ms / 147.6 FPS | 125.9 / 115.1 FPS | 107.1 / 157.2 FPS | 1.81 ms / 138.8 FPS | 2.12 ms / 139.1 FPS | **+31% FPS (1.39× CPU)** |

### Real-Hardware Core Vulkan Showdown (Retroid Pocket Duo, Adreno 722)

Measured on the same physical Retroid Pocket Duo (`final_king_showdown` + interleaved thermal A/B):

| Benchmark | **Turnip Duo v12.0** | `sherft2607` v5.1 | `faux123` v1.3.1-turbo | `Vauzi` v4.8 (unif) | `Banner` 12-12 (710-720 / AIO) | Turnip Duo v11.0 | Qualcomm OEM (1.3.284) | **v12.0 vs `sherft` v5.1** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Vulkan API** | **1.4.370** | 1.4.363 | 1.4.359 | 1.4.368 | 1.4.370 | 1.4.370 | 1.3.284 | Newer spec |
| **T1 Cold Shader Compile** (14 pipes, ↓) | **165.1 ms** | 195.6 ms | 207.4 ms *(170.8 AB)* | 233.7 ms | 234.8 / 235.2 ms | 201.9 ms | 238.5–308.8 ms | **-15.6% faster** |
| **T2 Warm Shader Disk Cache** (14 pipes, ↓) | **1.04 ms** | 183.6 ms | 1.55 ms | 185.3 ms | 185.9 / 186.4 ms | 1.97 ms | 229.8–243.2 ms | **177× faster** |
| **T3 4,000 Draws — CPU Record** (↓) | **0.731–0.770 ms** | 2.995–3.016 ms | 2.074–2.110 ms | 1.985 ms | 8.026 / 2.077 ms | 1.215 ms | 1.255–1.442 ms | **3.9–4.1× faster** |
| **T3 4,000 Draws — Total Frame** (↓) | **2.549–2.598 ms** | 6.139–6.163 ms | 5.297–5.357 ms | 5.090 ms | 15.861 / 5.163 ms | 3.192 ms | 3.638–3.770 ms | **2.4× faster** |
| **T4 200 Queue Submits** (↓) | **10.75–16.80 ms** | 22.82–23.61 ms | 21.76–26.14 ms | 20.87 ms | 20.93 / 22.01 ms | 18.74 ms | 22.42–25.30 ms | **1.36–2.12× faster** |
| **T5 64 MiB SMMU TLB / LLC Compute** (↓) | **57.9 ms** *(41.6 clean)* | 159.7–168.2 ms | 160.9–168.2 ms | 160.9 ms | 165.8 / 163.6 ms | 159.9 ms | 155.6–161.5 ms | **2.76–3.84× faster** |
| **T6 1080p 8×-Overdraw Skinned PBR** (↑) | **226.7 FPS** (`4.41 ms`) | 114.7 FPS (`8.72 ms`) | 209.3 FPS (`4.78 ms`) | 120.3 FPS (`8.32 ms`) | 198.9 / 124.5 FPS | 209.3 FPS (`4.78 ms`) | 226.8 FPS (`4.41 ms`) | **+97.6% (1.98× FPS)** |
| **T7 1080p 8-Layer Alpha-Blend PBR** (↑) | **126.5–127.1 FPS** | 124.2–126.1 FPS | 122.5–124.9 FPS | 123.2 FPS | 121.8 / 125.2 FPS | 126.7 FPS | 127.5–128.5 FPS | **#1 Turnip** |
| **T8 Multi-RP (12× SYSMEM + 2× 1080p GMEM)** (↑) | **191.1–191.8 FPS** | 108.3–112.1 FPS | 114.2–114.9 FPS | 111.0 FPS | 116.5 / 116.7 FPS | 180.6 FPS | 198.9–200.8 FPS | **+77.1% (1.77× FPS)** |
| **MATH2 (`sin`/`cos`, `umul`/`imul`/`idiv`)** | **PASS (`1.19e-07`, 0/36)** | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | FAIL (`3.27e-02`) | FAIL (`3.27e-02`) | FAIL (`3.27e-02`) | PASS (`1.19e-07`) | **275,000× more accurate** |

* **Flawless Stability & Correctness**: **50/50 bit-exact stress passes** (`0/50` bad frames), **Moving-Z (`BENCH_ZSHIFT=1`) 100% bit-exact** match against Qualcomm OEM (`0x06bc8ebe`), **`0` KGSL GPU faults** (`gpufaults = [0 0 0 0 0 0 0 0]`), and **`0` SMMU page faults**. (By contrast, `Vauzi v4.8 base` and `win` corrupted 1080p frames with `8–11` preemptions and collapsed to `9.0` / `17.8` FPS on the Duo.)
* **Why `TU_DEBUG=forcecb` (Concurrent Binning) is intentionally OFF by default**: On-device Moving-Z testing uncovered a real upstream Mesa A722 hardware bug in `forcecb` — double-buffered `FD_LRZ_FLIP` leaves stale LRZ across SYSMEM→GMEM transitions, over-culling geometry moving farther away to blank clear color (`0xff1a120d`). v12.0 keeps CB disabled by default so every frame stays 100% bit-exact.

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

## Architecture and Patch Stack (v12.1)

Built on upstream Mesa 27.0.0-devel pinned to commit `cad5ef5553b8` (2026-12-13, Vulkan 1.4.370), using Android NDK r29 (Clang 21.0.0 + `ld.lld`) targeting Platform SDK 36 with **Clang Whole-Program Full LTO** (`ANDROID_LTO=full`, `--lto-O3`), **Real On-Device Duo PGO** (`520.5M` hardware profile counts across cold/warm shader compile, 4K-draw submission, SYSMEM/GMEM PBR, and compute), **static hidden-visibility `libzstd 1.5.7`** (`-Dzstd=enabled -Dshader-cache-max-size=4G`), **`-march=armv8.6-a+dotprod+fp16 -mtune=cortex-a720 -fno-semantic-interposition -fno-plt -fomit-frame-pointer -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections`**, and **`-Wl,-O3,--lto-O3,--icf=safe,--gc-sections`**:
* Exact Retroid Pocket Duo CPU ISA (`armv8.6-a+dotprod+fp16`, tuned for Cortex-A720/A520) with 479 inlined LSE atomics (0 outline helpers), 277 RCPC `ldapr` acquire loads, 0 SVE instructions, 16 KB `PT_LOAD` alignment, 0 extra `NEEDED` libraries, and only `HMI` exported.
* Full LTO + PGO + `-fno-plt` + `-fomit-frame-pointer` keeps `bl` calls at 31,801 (vs 45,259 in v9.0) and `@plt` stubs at 1,358 (vs 7,757 in v9.0), with 0 compiler/linker warnings and 0 PGO hash mismatches. Override via `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, `ANDROID_LTO=false`, `ANDROID_ZSTD=0`, or `ANDROID_PGO=`.

Active patches (`patches/` — 26 applied + 1 read-only guard, all zero-fuzz):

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
* **Patch 32** (`32-kgsl-superpages-and-llc.patch`): passes `KGSL_MEMALIGN_SHIFT` superpage alignment hints (`64 KiB` / `1 MiB` / `2 MiB` exact ARM64 4K SMMU L2 block size) and promotes app `VkDeviceMemory` `>= 64 KiB` BOs (render targets, textures, SSBOs) on hardware IO-coherent SoCs to `KGSL_MEMFLAGS_IOCOHERENT | KGSL_CACHEMODE_WRITEBACK` (matching Qualcomm OEM `0x8c0c2600`), while keeping CPU-to-GPU command streams (`TU_BO_ALLOC_GPU_READ_ONLY` / `TU_BO_ALLOC_INTERNAL_RESOURCE`) on `WRITECOMBINE` to avoid Cortex-A720 cache pollution and CP snoop overhead (opt-outs: `TU_NO_SUPERPAGES=1`, `TU_NO_LLC_COHERENT=1`).
* **Patch 33** (`33-kgsl-vk-context-prio-pwr-and-preempt.patch`): sets `KGSL_CONTEXT_TYPE_VK`, drops legacy `KGSL_CONTEXT_SAVE_GMEM`, adds `KGSL_CONTEXT_NO_SNAPSHOT`, configures interactive `TU_KGSL_PRIORITY` (default `2`), enables thermally-safe active-submit `KGSL_PROP_PWR_CONSTRAINT` + `KGSL_PROP_L3_PWR_CONSTRAINT` (cleanly released on destroy, opt-out `TU_NO_PWR_CONSTRAINT=1`, never touches `KGSL_PROP_PWRCTRL`), and restores `SP_UPDATE_CNTL` + `tu_init_hw_rp()` in `tu_emit_bin_preamble()` fixing Android 16 + A722 L1 GMEM preemption frame corruption.
* **Patch 34** (`34-ir3-a722-ubo-prefetch-priority.patch`): prioritizes UBO descriptor prefetches before filling small `a7xx_gen1` (`max_prefetches <= 8`) slots with samplers, with `nir_prefetch_tex_ir3` fallback (opt-out `IR3_NO_UBO_PREFETCH_PRIO=1`).
* **Patch 35** (`35-tu-pipeline-suballoc-and-zstd-fast.patch`): expands `pipeline_suballoc` from 128 KiB to 512 KiB, tunes `ZSTD_COMPRESSION_LEVEL` from 3 to 1 for fast cache writes, and skips inactive or const-less shader stages in `tu6_const_size()` / `tu_emit_consts()`.
* **Patch 36** (`36-tu-a722-smart-autotune.patch`): replaces blind `PREFER_SYSMEM` with an A722-calibrated small-GMEM (`<= 1 MiB`) hybrid autotuner: fixes `tu_pass.cc` bandwidth accounting for A7xx `has_generic_clear` (~1/16 `cpp` UBWC flag clear cost) and multi-subpass GMEM input attachments (`patch_input_gmem`), fixes upstream `PROFILED` first-frame tie-break (`<=`), enables tuning high-value small-draw passes (HDR, deferred subpasses, transient MSAA resolves), guards against > 64 / > 128 tile explosion, scales GMEM overhead with `tile_count` and `drawcall_count`, and adds a scene-aware GMEM-only `ZPASS_DONE` throttle (1 in 8 frames once steady after 6 updates; never throttles SYSMEM passes and resets immediately on draw-count, bandwidth, or render-area changes; opt-out `TU_AUTOTUNE_ALWAYS_SAMPLE=1`). All explicit overrides (`TU_AUTOTUNE_ALGO`, `drirc`, `TU_DEBUG`) remain honored.
* **Patch 37** (`37-tu-driconf-nxnative.patch`): driconf rule keeping `prefer_sysmem` for Peanuts Native (engine `nxnative`).
* **Patch 38** (`38-tu-draw-state-and-sysmem-fastpath.patch`): guards `tu_emit_draw_state<CHIP>()` with its exact `TU_CMD_DIRTY_DRAW_STATE_EMIT_MASK` (eliminating millions of useless dirty-state scans on push-constant/descriptor draws), checks `pipeline_draw_states` before `EMIT_STATE()`, skips empty `dynamic_state.set` copies before `vk_cmd_set_dynamic_graphics_state()`, emits differential `CP_SET_DRAW_STATE` packets on pipeline switches, skips redundant `FD_LRZ_FLUSH` / `CLEAR_RENDER_RESOURCE` on color-only render passes (when CB is off), and restricts sticky stencil LRZ write-disable to draws with `z_write_enable`.
* **Patch 39** (`39-ir3-a7xx-native-trig-and-mulhi.patch`): skips obsolete 2016 A3xx–A6xx 4-instruction `ir3_nir_apply_trig_workarounds` on `gen >= 7` (4 fewer ALU ops + 4 fewer constants per `sin`/`cos` AND `275,000×` better precision `1.19e-07`, matching OEM; opt-out `IR3_TRIG_WA=1`) and emits native 5-instruction Adreno 7xx `umul_high` (`mull.u + 3× mad32.u16 + shb`) + 11-instruction signed `imul_high` (opt-out `IR3_NO_NATIVE_MULHI=1`), slashing `umulExtended` and constant integer division from 14 ALU ops to 5.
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
* v8/v9/v10/v11/v12 upstream rebases, real-hardware profiling, optimizations, and verification: chendo24.
