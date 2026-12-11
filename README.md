# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Custom, hardware-verified Mesa Freedreno (Turnip) Vulkan driver engineered specifically for the Retroid Pocket Duo (Qualcomm Adreno 722 GPU).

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

Parameters extracted and verified from physical Retroid Pocket Duo hardware via ADB kernel device trees, msm_kgsl.ko, vendor driver blobs, and stock_vkjson.json:

| Hardware Parameter | Value | Source / Verification |
| :--- | :--- | :--- |
| On-Chip GMEM | 1 MiB (0x100000) | Kernel core structure; queried directly via KGSL at runtime |
| Highest Bank Bit | 15 (0xf) | Device tree, verified against kernel RB_NC_MODE_CNTL = 0x814 (bits 2:1 = hbb - 13) |
| Compute Shared Memory | 32 KiB (32768 bytes) | Verified against OEM blob maxComputeSharedMemorySize; corrects community 64 KiB over-allocation |
| Subgroup Size | 64 | OEM blob reports subgroupSize = 64 |
| CCU Geometry | num_ccu = 2, tile_align_h = 16 | Upstream Mesa 8c589b89 ("Fix the A722 CCU count"): the A722 has 2 CCUs / 2 SPs; with 1, spilling shaders overrun their private memory. Builds before v8 used 1 |
| Async Compute (LPAC) | Upstream default | has_lpac is only read on A6XX in Turnip, so the old has_lpac = False override had no effect and was dropped in v8 |
| UBWC Configuration | Mode 4.0, 32-byte min access | Device tree (qcom,ubwc-mode = 4, qcom,min-access-length = 0x20) |
| Hardware Magic Registers | Dedicated a722_raw_magic_regs | 37-entry table carried over from earlier Duo releases; its provenance is not independently verified |

---

## Performance and Compatibility

### 1. Eden (Nintendo Switch)
* Mario Kart 8 Deluxe: Locked 55 to 60 FPS in 1080p docked mode, locked 60 FPS in 720p handheld mode with zero stability crashes.
* Display Pipeline: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15), eliminating the 30 FPS swapchain limitation.
* Frequency Lock: from v8 the KGSL governor lock (patch 17, KGSL_PROP_PWRCTRL) is only in the separate `-p2` zip. The standard zip leaves GPU power management to the kernel and the app (Peanuts Native, for example, sets its own GPU clock floor).
* In-Race Item Roulette Note: Static 2D HUD components (minimap, coin counter, lap counter, position rank, and item container outline) and 3D geometry render cleanly. The internal spinning item texture inside the top-left circle is currently undergoing subpass investigation.

### 2. Cemu (Nintendo Wii U)
* The Legend of Zelda: The Wind Waker HD: Solid 30 FPS rendering with zero vertical purple or black grid artifacts, resolved by setting the correct UBWC highest bank bit (15).

### 3. Azahar (Nintendo 3DS)
* The Legend of Zelda: Ocarina of Time 3D: Locked 30 FPS at 4x native resolution with 1080p high-resolution custom texture packs enabled.

---

## Architecture and Patch Stack

Built on upstream Mesa 27.0.0-devel pinned to commit 74920caaa0be, using Android NDK r29 targeting Platform SDK 36.

* Patches 01 & 15: u_gralloc UBWC detection and Android 16 IMapper5 SP-HAL loader.
* Patches 05-14 (v8): upstream Mesa fixes backported to the pinned commit, each with its upstream header:
  A722 CCU count (8c589b89), a7xx gen1 varying padding (2fae1d0d) and alias.tex quirk (51310dda),
  per-GPU descriptor prefetch limits (8d91b023), KGSL FORCE_32BIT and IB1 rollover (df911094, cc656a6c),
  KGSL wait_any and VA-size fallback (baa85bd0, b10b47de), and s/r-chain pending flushes (8a494f24).
* Patch 16: UBWC-compressed swapchain framebuffers.
* Patch 25: unconditional cache invalidate + WFI instead of SUBPASS_FENCE (which a7xx gen1 does not have).
* Patch 30: keeps QCOM_COMPRESSED (UBWC) swapchain images tiled.
* Patch 36: tu_autotune defaults to PREFER_SYSMEM.
* Patch 56 (56-fd722-blob.py): the A722 magic register table and enable_tp_ubwc_flag_hint = False, edited into the upstream FD722 entry without touching anything else.
* Patch 57 (57-fd722-duo.py): read-only guard; the build fails unless FD722 has num_ccu = 2, tile_align_h = 16, cs_shared_mem_size = 32 KiB and the A722 register table.
* Patch 58: no forced per-sample interpolation under sample shading.
* variants/p2: patch 17 (KGSL governor lock and autotune bandwidth tweak), built as a separate `-p2` zip.

---

## Installation

1. Navigate to the Releases section of this repository.
2. Download Turnip-Duo-v5.1.zip (or latest recommended release).
3. Open your emulator of choice (Eden, Cemu, Azahar).
4. Navigate to GPU Driver Manager and install the .adpkg.zip package.

---

## Recommended Device Configuration

* Retroid Pocket Duo System Settings: Performance Mode set to Performance or Extreme; Fan Mode set to Sport or Smart to prevent thermal throttling.
* Eden Settings: Graphics Accuracy set to Normal, VSync Mailbox / FIFO Relaxed, Window Adapting Filter set to Bilinear.

---

## Credits and Licenses

* Mesa Freedreno Project: Mesa graphics development team.
* Base Patch Set: vauzi (sw branch).
* Adreno 722 Hardware Profiling and Validation: sherft2607, validated on retail Retroid Pocket Duo hardware.
