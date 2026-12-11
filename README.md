# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Custom Mesa Freedreno (Turnip) Vulkan driver for the Retroid Pocket Duo (Qualcomm Adreno 722 GPU), with a focus on Switch emulation and Peanuts Native.

---

## Target Hardware and Identity

* Device: Retroid Pocket Duo
* Chipset: Qualcomm Dragonwing Q7790 (CQ7790S)
* Platform / SoC ID: sun / SoC ID 732 (Codename: kera)
* GPU Model: Qualcomm Adreno (TM) 722
* GPU Chip ID: 0x43020100 (1124204800)
* Kernel Driver: msm_kgsl (adreno_gpu_core_gen7_17_0, gpurev 0x00071100)
* Operating System: Android 16 (API Level 36)

---

## Hardware Ground Truth

Parameters as read from the Duo (device tree, msm_kgsl.ko, vendor driver blobs, stock vkjson). The magic register table is inherited and unverified (see the last row).

| Hardware Parameter | Value | Source / Verification |
| :--- | :--- | :--- |
| On-Chip GMEM | 1 MiB (0x100000) | Kernel core structure; queried directly via KGSL at runtime |
| Highest Bank Bit | 15 (0xf) | Device tree, verified against kernel RB_NC_MODE_CNTL = 0x814 (bits 2:1 = hbb - 13) |
| Compute Shared Memory | 32 KiB (32768 bytes) | Matches the OEM blob's maxComputeSharedMemorySize and upstream FD722; patch 57 fails the build if it changes |
| Subgroup Size | 64 (OEM blob) | The OEM blob reports 64; Turnip reports 128 (a7xx double threadsize), no patch changes this |
| CCU Geometry | num_ccu = 2, tile_align_h = 16 | Upstream Mesa 8c589b89 ("Fix the A722 CCU count"): the A722 has 2 CCUs / 2 SPs; with 1, spilling shaders overrun their private memory. Builds before v8 used 1 |
| Async Compute (LPAC) | Upstream default | has_lpac is only read on A6XX in Turnip, so the old has_lpac = False override had no effect and was dropped in v8 |
| UBWC Configuration | Mode 4.0, 32-byte min access | Device tree (qcom,ubwc-mode = 4, qcom,min-access-length = 0x20) |
| Hardware Magic Registers | Dedicated a722_raw_magic_regs | 37-entry table carried over from earlier Duo releases; its provenance is not independently verified |

---

## Performance and Compatibility

The results below were measured on v5.x builds (which still had the KGSL governor lock); v8 has not been re-measured yet.

### 1. Eden (Nintendo Switch)
* Mario Kart 8 Deluxe: Locked 55 to 60 FPS in 1080p docked mode, locked 60 FPS in 720p handheld mode with zero stability crashes.
* Display Pipeline: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15), eliminating the 30 FPS swapchain limitation.
* GPU clocks: from v8 the driver no longer disables the KGSL governor (the pre-v8 governor patch). GPU power management is left to the kernel and the app; Peanuts Native, for example, sets its own GPU clock floor.
* In-Race Item Roulette Note: Static 2D HUD components (minimap, coin counter, lap counter, position rank, and item container outline) and 3D geometry render cleanly. The spinning item texture inside the top-left circle was stale on older builds; patch 25 targets it (stale UCHE lines after SUBPASS_FENCE), not yet confirmed on v8.

### 2. Cemu (Nintendo Wii U)
* The Legend of Zelda: The Wind Waker HD: Solid 30 FPS with no vertical purple or black grid artifacts (earlier builds). The highest bank bit (15) is read from the kernel (KGSL) at runtime; v8 does not override it.

### 3. Azahar (Nintendo 3DS)
* The Legend of Zelda: Ocarina of Time 3D: Locked 30 FPS at 4x native resolution with 1080p high-resolution custom texture packs enabled.

---

## Architecture and Patch Stack

Built on upstream Mesa 27.0.0-devel pinned to commit 74920caaa0be, using Android NDK r29 targeting Platform SDK 36.

* Patches 01 & 15: u_gralloc UBWC detection and Android 16 IMapper5 SP-HAL loader.
* Patches 05-14 (v8): upstream Mesa fixes backported to the pinned commit, with their upstream headers (07 is a combined hand backport):
  A722 CCU count (8c589b89), a7xx gen1 varying padding (2fae1d0d), alias.tex array/collect-src checks
  (1446d7f9 + 79cb50651 + 2bbd85f54) and alias.tex half/full quirk (51310dda),
  per-GPU descriptor prefetch limits (8d91b023), KGSL FORCE_32BIT and IB1 rollover (df911094, cc656a6c),
  KGSL wait_any and VA-size fallback (baa85bd0, b10b47de), and s/r-chain pending flushes (8a494f24).
* Patch 16: UBWC-compressed swapchain framebuffers.
* Patches 17-24 and 26-28 (v8.1): further upstream ir3/tu fixes, each with its upstream header: ir3 opt_jump keeps sync (a4a7807c),
  local atomic ss producer (046f0aea), cf original opcode (175382d0), cf same-size uses (71b1ea63),
  array-to-ssa deleted phi (df84ca3e), empty FS dynamic offset (5de9701e), late algebraic fixed point (3fb7bed4),
  cat2/3 float helper move (87afb02b), fsat only on float (5a9db0be), descriptor set UAF (09a0d205)
  and descriptor set alignment after pool reset (cd38201d).
* Patch 25: emits the cache invalidate + WFI unconditionally instead of SUBPASS_FENCE, which only invalidates the GMEM aperture (stale UCHE lines in sysmem render-to-texture).
* Patch 30: keeps QCOM_COMPRESSED (UBWC) swapchain images tiled.
* Patch 36: tu_autotune defaults to PREFER_SYSMEM; the build now fails if it cannot apply.
* Patch 37: driconf entry so Peanuts Native (engine `nxnative`) keeps sysmem autotune even if patch 36 is ever dropped.
* Patch 56 (56-fd722-blob.py): the A722 magic register table and enable_tp_ubwc_flag_hint = False, edited into the upstream FD722 entry without touching anything else.
* Patch 57 (57-fd722-duo.py): read-only guard; the build fails unless FD722 has num_ccu = 2, tile_align_h = 16, cs_shared_mem_size = 32 KiB and the A722 register table.
* Patch 58: no forced per-sample interpolation under sample shading.
* Patch 59: in deferred queue mode (always the case on KGSL), QueueSignalReleaseImageANDROID waits up to 50 ms for a held-back release signal
  to reach the driver before it exports the fence. After that it exports as before and logs one warning.
  `MESA_VK_ANB_DEFERRED_WAIT_MS=<ms>` changes the limit; `0` turns the wait off (v8.0 behaviour).

Earlier experiments (inactive `.off` patches, legacy patches, bisect workflows) were removed in v8; they remain in the git history.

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
* Base Patch Set: vauzi (sw branch).
* Adreno 722 hardware profiling and earlier Duo releases: sherft2607.
* v8 upstream backports and cleanup: chendo24.
