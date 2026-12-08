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
| CCU / SP Count | num_ccu = 2 (2 CCUs, 2 SPs), tile_align_h = 16 | Upstream Mesa fix 8c589b89 (Qualcomm). Also sets the SP count used to size shader private memory |
| Async Compute (LPAC) | Disabled | Blob-trace analysis: GPUProps(has_lpac = False), overriding generic a7xx_base |
| UBWC Configuration | Mode 4.0, 32-byte min access | Device tree (qcom,ubwc-mode = 4, qcom,min-access-length = 0x20) |
| Hardware Magic Registers | Dedicated a722_raw_magic_regs | 37-entry table extracted from 116 Qualcomm blob traces, correcting 12 inherited A730 registers |

---

## Performance and Compatibility

### 1. Eden (Nintendo Switch)
* Mario Kart 8 Deluxe: Locked 55 to 60 FPS in 1080p docked mode, locked 60 FPS in 720p handheld mode with zero stability crashes.
* Display Pipeline: Android 16 IMapper5 stable-C SP-HAL gralloc backend (Patch 15), eliminating the 30 FPS swapchain limitation.
* Frequency Lock: Patch 17 gates the KGSL governor via KGSL_PROP_PWRCTRL while queues are active, keeping the GPU at peak operating frequency during emulation.
* In-Race Item Roulette Note: Static 2D HUD components (minimap, coin counter, lap counter, position rank, and item container outline) and 3D geometry render cleanly. The internal spinning item texture inside the top-left circle is currently undergoing subpass investigation.

### 2. Cemu (Nintendo Wii U)
* The Legend of Zelda: The Wind Waker HD: Solid 30 FPS rendering with zero vertical purple or black grid artifacts, resolved by setting the correct UBWC highest bank bit (15).

### 3. Azahar (Nintendo 3DS)
* The Legend of Zelda: Ocarina of Time 3D: Locked 30 FPS at 4x native resolution with 1080p high-resolution custom texture packs enabled.

---

## Architecture and Patch Stack

Built on upstream Mesa 27.0.0-devel pinned to commit 74920caaa0be, using Android NDK r29 targeting Platform SDK 36. Active patches (`patches/`, applied in name order; `*.off` files are disabled):

* 01: u_gralloc UBWC detection for newer Qualcomm gralloc handles.
* 03: Upstream Mesa fixes and performance work from after the pinned commit, backported (a7xx gen1 varying alignment, KGSL waits and VA frees, LRZ on imported depth, occlusion queries, descriptor sets, unused shader-stage base registers, tessellation HS setup, FP16 subnormals, per-GPU descriptor prefetch limits, ir3 scheduler and compiler fixes, fewer redundant constant/sampler uploads). The commit list is at the top of the patch.
* 05: Second upstream backport, fixes only (occlusion query availability order, WFI before reading just-written registers, pending flushes at the end of suspend/resume command buffer chains, ir3 (ss) hazards for resinfo/resbase, 1-bit shuffle results, autotune render pass history use-after-free). The commit list is at the top of the patch.
* 15: Android 16 IMapper5 stable-C SP-HAL gralloc backend.
* 16: Requests UBWC-compressed swapchain buffers from gralloc.
* 17: GPU clock boost. Standard build: KGSL governor off (KGSL_PROP_PWRCTRL) while a queue is open. `-p1` build: per-context KGSL PWR_MAX constraint instead.
* 29: MUTABLE_FORMAT images stay tiled on A722 (v5.1 Turnip-Z behaviour, back in v7.7 for speed). Since v7.40 without UBWC by default (`TU_Z_MUTABLE=1`): with UBWC (`2`, the old default) BotW's Magnesis overlay smeared. `TU_Z_MUTABLE=0` restores upstream (linear, no UBWC).
* 30: Keeps DRM_FORMAT_MOD_QCOM_COMPRESSED images tiled (TILE6_3) so UBWC swapchains are not corrupted.
* 32: texfast, on by default (as in v5.1): anisotropic filtering off, nearest mip filter and +0.45 LOD bias on ordinary samplers, for less texture bandwidth. `TU_Z_TEXFAST=0` turns it off; `TU_Z_LODBIAS` sets the bias in 1/100 steps.
* 33 + 37: Real B8G8R8A8 colour order on tiled images, needed by 29 so BGRA/RGBA views of the same image do not swap red and blue. `TU_Z_BGRA_SWAP=0` turns both off.
* 36: tu_autotune defaults to PREFER_SYSMEM. Override for testing with `adb shell setprop debug.mesa.tu_autotune_algo bandwidth`.
* 56: Dedicated Adreno 722 magic register table, num_ccu = 2, highest_bank_bit = 15, has_lpac = False (TP UBWC flag hint on, as in v5.1).
* 57: Duo profile check (num_ccu = 2, tile_align_h = 16, highest_bank_bit = 15, cs_shared_mem_size = 32 KiB). The build fails if num_ccu or tile_align_h drift.
* 58: No forced per-sample FS interpolation under sample shading (Eden MSAA blits).
* 65: Fourth upstream backport, fixes only (ir3 (ss)/(sy) kept on jumps removed by opt_jump, ir3 RA predicate live-in merge, no dynamic-offset upload for the empty FS). The commit list is at the top of the patch.
* 66: Fifth upstream backport, fixes only (KGSL really keeps IB buffers below the 4 GB boundary for the firmware's preemption bug, only for IB1 buffers; ir3 integer division exact for large divisors; 4444/1555 MSAA resolves in GMEM). The commit list is at the top of the patch.
* 67: A722 UCHE_CACHE_WAYS = 0x00040004 (the A7xx value; A710, A720, A740 and Qualcomm's A722 driver use it, only the A730 table has 0x00840004). The A722 gets its own copy of the A730 table that differs only in this register.
* 74: Off by default. `TU_AUTOTUNE_GENERIC_CLEAR_COST=1` makes the GMEM/direct-to-memory choice (`-mixed`, `-auto`) count pass-start clears of UBWC-capable attachments as free when rendering to memory, because with generic clears (patch 71) they are fast clears (faux123 v1.2.8 did the same for the Duo). Read at device creation, so it can change per game.
* 75: Off by default. `TU_DUO_FLUSHALL=1` cleans and invalidates every GPU cache before each draw, as `TU_DEBUG=flushall` does, but it is read when the Vulkan device is created, so an emulator can set it per game (`TU_DEBUG` is read once per process). A workaround for decals that read depth written earlier in their pass and draw 16-pixel blocks (found by Peanuts Native); costs GPU time.
* 76: On by default. A render pass that attaches one image twice (same mip level and first layer) renders in system memory: in GMEM each attachment gets its own area and the copy the pass did not write is stored over the one it did. Breath of the Wild's G-buffer passes attach the albedo twice (found by Peanuts Native), which lost it now and then on `-auto`/`-mixed` (Link black, walls flat grey). `TU_DUO_ALIAS_SYSMEM=0` turns it off.
* 77: Sixth upstream backport (v7.43). ir3 no longer folds a 16-bit value's conversion when its uses convert to different sizes: a u16 value with both a u16->u8 and a u16->u32 use lost its upper 8 bits (71b1ea63, shaderInt8). ir3 register allocation keeps one dominance stack per merge set, so a merge no longer retests a set against itself: same generated code, faster compiles of very large shaders (df4ac901). The commit list is in the patch's mail headers.
* 78: Seventh upstream backport (v7.44). ir3's scheduler orders a kill after the bary.f's that read its source, through DAG edges, so a fragment shader with an interpolateAtOffset after a demote no longer fails to schedule (c0eb605a).
* 79: The Adreno 722 takes Qualcomm's A722 values for the 11 registers of 56 that v7.19 had put back to the A730 table (TPL1_DBG_ECO_CNTL, TPL1_DBG_ECO_CNTL1, SP_CHICKEN_BITS, SP_CHICKEN_BITS_1, SP_CHICKEN_BITS_2, SP_HLSQ_DBG_ECO_CNTL, SP_DBG_ECO_CNTL, PC_DBG_ECO_CNTL, PC_UNKNOWN_9E24, UCHE_UNKNOWN_0E11, RB_CCU_DBG_ECO_CNTL); with 67, all 12 blob values (v7.44). On the Duo with the v7.43 tree, each group alone and all 11 together (the -test-* builds) left Super Mario 3D World + Bowser's Fury's semi-transparent UI and GTA V's water right.
* PGO (v7.45): the standard build, `-auto` and `-mixed` are compiled with clang `-fprofile-use=patches/pgo/turnip.profdata`, a profile trained on the Duo in Eden Duo (Skyrim, Yo-kai Watch 4, Dark Souls, Batman: Arkham City) and Peanuts Duo (BotW). Same patches and same GPU behaviour; the driver's CPU code is laid out for the paths games use (Skyrim: about 10% fewer driver CPU cycles). `-nopgo` is `-auto` without it.

---

## Installation

1. Open the Releases section of this repository.
2. Download `Turnip-Duo-v<version>.zip` (standard build) or `-mixed.zip` (picks GMEM or direct-to-memory rendering pass by pass, faux123's rules) or `-auto.zip` (the same choice with ARMSX2's autotune rework for the Adreno 722). `-nopgo.zip` is `-auto` built without PGO, for comparison. The p1 and lrz variants are still in `patches/variants/` but are no longer built by default.
3. Open your emulator of choice (Eden, Cemu, Azahar).
4. In its GPU driver manager, install the .zip package.

---

## Recommended Device Configuration

* Retroid Pocket Duo System Settings: Performance Mode set to Performance or Extreme; Fan Mode set to Sport or Smart to prevent thermal throttling.
* Eden Settings: Graphics Accuracy set to Normal, VSync Mailbox / FIFO Relaxed, Window Adapting Filter set to Bilinear.

---

## Credits and Licenses

* Mesa Freedreno Project: Mesa graphics development team.
* Base Patch Set: vauzi (sw branch).
* Adreno 722 Hardware Profiling and Validation: sherft2607, validated on retail Retroid Pocket Duo hardware.
