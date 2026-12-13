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

The gameplay numbers below were measured on v5.x builds (which still had the KGSL governor lock); v8.x, v9.0, v10.0, and v11.0 have not yet been re-measured on a physical Retroid Pocket Duo. v11.0 has been built and verified locally via 33/33 automated ELF/ABI/16KB-alignment/LSE/RCPC/zero-SVE/Full-LTO checks, zero compiler/linker warnings, generated FD722 struct assertions, Mesa's official `ir3` host tests + a 5-workload real Adreno 722 (`0x43020100`) `ir3` shader benchmark, cross-target `PATCH_ONLY=1` zero-fuzz checks (`android`, `zink`, `glibc`), and 12 ASan/UBSan C/C++ unit test suites.

### 1. Eden (Nintendo Switch)
* Mario Kart 8 Deluxe: Locked 55 to 60 FPS in 1080p docked mode, locked 60 FPS in 720p handheld mode with zero stability crashes (v5.x baseline).
* Display Pipeline: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15) + UBWC swapchain usage (Patch 16), eliminating the 30 FPS swapchain limitation.
* GPU clocks: from v8 the driver no longer disables the KGSL governor. GPU power management is left to the kernel and the app (e.g. Peanuts Native sets its own GPU clock floor).
* In-Race Item Roulette Note: Static 2D HUD components and 3D geometry render cleanly. Upstream Mesa `b3068ad7` now properly restricts `SUBPASS_FENCE` to A7xx gen2+ and emits cache invalidate + WFI on A7xx gen1 (replacing the old v8 patch 25 workaround).

### 2. Cemu (Nintendo Wii U)
* The Legend of Zelda: The Wind Waker HD: Solid 30 FPS with no vertical purple or black grid artifacts (v5.x baseline). The highest bank bit (15) is read from KGSL at runtime.

### 3. Azahar (Nintendo 3DS)
* The Legend of Zelda: Ocarina of Time 3D: Locked 30 FPS at 4x native resolution with 1080p high-resolution custom texture packs enabled (v5.x baseline).

---

## Architecture and Patch Stack (v11.0)

Built on upstream Mesa 27.0.0-devel pinned to commit `e925789d72df` (2026-12-12, Vulkan 1.4.370), using Android NDK r29 (Clang 21.0.0 + `ld.lld`) targeting Platform SDK 36 with **Clang Whole-Program Full LTO** (`ANDROID_LTO=full`), **`-march=armv8.2-a+dotprod+fp16+rcpc -mtune=cortex-a720 -fno-semantic-interposition -fno-plt -fomit-frame-pointer -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections`**, and **`-Wl,-O3,--icf=safe,--gc-sections`**:
* Inlines hardware LSE atomics (463 insns, 0 outline helpers) and hardware RCPC acquire loads (`ldapr`, 366 insns) with 0 SVE instructions (safe across all Adreno 710/720/722 ARMv8.2-A+ / ARMv9.2-A cores: Cortex-A55, A78, A510, A520, A715, A720).
* Full LTO + `-fno-plt` + `-fomit-frame-pointer` cuts `bl` function calls across `libvulkan_freedreno.so` from 45,259 (v9.0) / 41,000 (v10.0) down to 31,411 (-23.4% vs v10.0, -30.6% vs v9.0), cuts `@plt` stub calls from 7,757 to 1,358 (-82.5%), shrinks `.text` by 158 KiB (5.43 MB → 5.27 MB), and cuts `.eh_frame` by 89.4% (230 KiB → 24 KiB). Override via `ANDROID_CPU_FLAGS=`, `ANDROID_LINK_FLAGS=`, or `ANDROID_LTO=false`.

Rebasing from `74920caaa0be` (2026-10-21) to `e925789d72df` (2026-12-12) absorbs all 21 v8/v8.1 backports plus patch 25 (`b3068ad7`), and brings major upstream A722/Turnip/ir3 improvements including generic clear (`BLIT_EVENT_CLEAR`) on A7xx, linear FSR on `a7xx_gen1`, `(ei)` placement in non-start blocks, CS UBWC macrotile alignment, 64-byte `optimalBufferCopy` alignment, `VK_KHR_calibrated_timestamps` on KGSL, `VK_EXT_pipeline_robustness`, `VK_KHR_shader_maximal_reconvergence`, 8/16-bit push constants & buffers, submit-thread CPU affinity decoupling for big.LITTLE SoCs, and dozens of `ir3`/LRZ/FDM/occlusion/autotune fixes.

Active patches (`patches/` — 20 applied + 1 read-only guard, all zero-fuzz):

* **Patch 01** (`01-u_gralloc-always-use-ubwc-detection.patch`): fallback UBWC flag detection on modern Qualcomm gralloc handles without `'gmsm'` magic.
* **Patch 15** (`15-wn-add-aimapper-gralloc.py` + `aimapper/u_gralloc_aimapper.c`): Android 16 IMapper5 stable-C SP-HAL gralloc backend. Collapses single-plane QTI UBWC `(data, meta)` layouts to 1 compressed plane while preserving multi-plane YCbCr formats (collapsing 4-plane `[Y_data, Y_meta, UV_data, UV_meta]` to 2 planes and keeping 2/3-plane YUV intact), logs UBWC detection once, and fails the build if any Mesa anchor drifts.
* **Patch 16** (`16-wn-add-ubwc-swapchain-usage.py`): requests UBWC-compressed swapchain allocations via Qualcomm's vendor AHB usage bit (`0x10000000`) on non-CPU-accessible allocations.
* **Patch 20** (`20-kgsl-chunk-large-submits.patch`): splits large KGSL IB-list submissions into sequential 256-IB chunks on the same draw context to prevent `VK_ERROR_DEVICE_LOST` on giant command batches (zero overhead for <= 256 IBs).
* **Patch 21** (`21-android-shader-disk-cache.patch`): enables Mesa's Vulkan shader disk cache by default on Android using **`DISK_CACHE_DATABASE`** (`mesa_cache_db_multipart`, avoiding thousands of loose small files on Android flash) with an SELinux-safe directory creator (avoids `stat()` on `/data/user/0`) and safe `/data/user/<uid/100000>/<pkg>/cache` fallback resolved from `/proc/self/cmdline` without `setenv()`. Override format via `MESA_DISK_CACHE_MULTI_FILE=1` / `MESA_DISK_CACHE_SINGLE_FILE=1` / `MESA_DISK_CACHE_DATABASE=0`, path via `MESA_SHADER_CACHE_DIR`, or disable via `MESA_SHADER_CACHE_DISABLE=true`.
* **Patch 22** (`22-tu-dedup-vertex-buffers.patch`): skips redundant `sub_cs` draw-state allocation and `VFD_VERTEX_BUFFER_BASE/SIZE` writes in `tu_CmdBindVertexBuffers2` when bound `(base, size)` ranges are unchanged (while always applying dynamic `pStrides`).
* **Patch 23** (`23-tu-dedup-push-consts-and-desc-sets.patch`): deduplicates redundant `tu_CmdPushConstants2KHR` updates (64-bit dword validity mask + `memcmp`) and redundant `tu_bind_descriptor_sets` / dynamic-offset uploads (zero-copy UBO dynamic fast path; also fixes upstream's unnecessary `dynamic_desc_set` `sub_cs` reallocation when switching non-dynamic sets like set 1 textures while set 0 has dynamic UBOs). Properly invalidates on reset, begin, descriptor buffer updates, and `vkCmdExecuteCommands`.
* **Patch 24** (`24-tu-suballoc-bo-pool.patch`): expands `tu_suballocator` recycled BO cache from 1 slot to a bounded 4-slot best-fit pool (capping cached BOs at 4× `default_size`) with in-place active BO rewind when `refcnt == 1`, cutting KGSL BO alloc/free and `mmap`/`munmap` thrashing across frames in flight.
* **Patch 25** (`25-tu-cached-dedicated-buffers.patch`): when hardware IO-coherent writeback memory is supported (`has_cached_coherent_memory`, KGSL `IOCOHERENT | WRITEBACK`), promotes dedicated (`VkMemoryDedicatedAllocateInfo`) non-shareable, non-WSI, non-replayable `HOST_VISIBLE | HOST_COHERENT` allocations >= 64 KiB to `HOST_CACHED` (opt-out via `TU_NO_CACHED_DEDICATED=1`).
* **Patch 26** (`26-ir3-no-vs-preamble.patch`): skips single-thread uniform-math `ir3_nir_opt_preamble` on `MESA_SHADER_VERTEX` by default (matching Qualcomm's driver), eliminating per-draw SP front-end preamble serialization and restoring hardware async `early_preamble` for fast `ldc.k` UBO uploads and descriptor prefetch (opt-in via `IR3_VS_PREAMBLE=1`; fragment/compute preambles remain enabled).
* **Patch 27** (`27-tu-dedup-bind-pipeline.patch`): deduplicates redundant graphics and compute `tu_CmdBindPipeline` calls (skipping 60–90 dwords of `CP_SET_DRAW_STATE` and redundant `DESC_SETS`/`SHADER_CONSTS`/`VS_PARAMS`/`PROGRAM` dirtying when draw states are live, render pass/subpass match, and no precompiled static state was overwritten by `vkCmdSet*`, while syncing non-precompiled static state if set). Invalidates cleanly on begin/reset, render pass/dynamic rendering/subpass transitions, `tu_CmdExecuteCommands`, `tu_disable_draw_states`, sysmem clear, and AS build compute state save/restore.
* **Patch 28** (`28-tu-cs-bo-pool.patch`): fixes `tu_cs_add_bo()` to expose the full page-aligned BO capacity on Android 16 (16 KB pages, eliminating half-page waste on `sub_cs`/`tile_store_cs`) and adds a bounded, thread-safe read-only BO recycling pool on `tu_device` (2 buckets: regular vs IB1, max 16 BOs/bucket, max 512 KiB/BO, max 8 MiB total) strictly for per-command-buffer CSes (`refcnt == 1`, opt-out `TU_NO_CS_BO_POOL=1`).
* **Patch 29** (`29-ir3-matrix-reassoc-chain.patch`): loops `nir_opt_reassociate_matrix_mul` (up to 4 iterations) with `nir_opt_dce` + `nir_opt_cse` when progress is made, fully reassociating 3-matrix and 4-matrix chains (`proj*view*model*pos`, `proj*view*model*bone*pos`, `vec4(xyz,1.0)`, and non-uniform skinning). Measured on Adreno 722 (`0x43020100`) alongside Patch 26: `VS_mvp_vec4` 146 → 49 instrs (-66.4%, 0 nops, 3.27× faster compile vs v9.0), `VS_skin4_uniform` 258 → 65 instrs (-74.8%, 0 nops), `VS_skin_nonuniform` 270 → 77 instrs (-71.5%).
* **Patch 30** (`30-tu-z-mutable.py`): keeps `DRM_FORMAT_MOD_QCOM_COMPRESSED` swapchain images tiled (`TILE6_3`) while leaving game-internal mutable image handling pure upstream; fails the build if its anchor is missing.
* **Patch 31** (`31-kgsl-submit-sync-fastpath.patch`): fast-paths `kgsl_queue_submit()` for `wait_count <= 1`, borrowing the single wait syncobj directly for synchronous `IOCTL_KGSL_GPU_COMMAND` submission without `fcntl(F_DUPFD_CLOEXEC)` + `close()` syscalls.
* **Patch 36** (`36-tu-a722-smart-autotune.patch`): replaces blind `PREFER_SYSMEM` with an A722-calibrated small-GMEM (`<= 1 MiB`) hybrid autotuner: fixes `tu_pass.cc` bandwidth accounting for A7xx `has_generic_clear` (~1/16 `cpp` UBWC flag clear cost) and multi-subpass GMEM input attachments (`patch_input_gmem`), fixes upstream `PROFILED` first-frame tie-break (`<=`), enables tuning high-value small-draw passes (HDR, deferred subpasses, transient MSAA resolves), guards against > 64 / > 128 tile explosion, and scales GMEM overhead with `tile_count` and `drawcall_count`. All explicit overrides (`TU_AUTOTUNE_ALGO`, `drirc`, `TU_DEBUG`) remain honored.
* **Patch 37** (`37-tu-driconf-nxnative.patch`): driconf rule keeping `prefer_sysmem` for Peanuts Native (engine `nxnative`).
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
* v8/v9/v10/v11 upstream rebases, optimizations, and verification: chendo24.
