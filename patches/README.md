# patches

Optional patches applied on top of upstream Mesa by `turnip_builder.sh`.
If this folder has no patch files, the build is plain upstream Mesa.

## What gets applied

Files directly in this folder, sorted by name, applied to every build:

| Extension | How it is applied |
|---|---|
| `.patch`, `.diff` | `git apply` (strict zero-fuzz by default; `ALLOW_FUZZ=1` permits `patch -p1` fallback) |
| `.py` | `python3 <file>`, run from the Mesa source root |
| `.sh` | `bash <file>`, run from the Mesa source root |

Anything else is ignored: this README, sub folders (except `variants/`, `glibc/` and `zink/`),
and files with other extensions. To turn a patch off without deleting it,
rename it, for example `foo.py` to `foo.py.off`.

Use a number prefix when order matters:

```
patches/
  01-some-fix.patch
  02-another-fix.py
```

The build stops if a `.patch` does not apply or a script exits non-zero.
If a patch runs but changes nothing (already merged upstream, or its anchor
text no longer matches), the build continues with a warning and the patch is
left out of the release notes.

Python scripts written for other builders, such as the ones in
[WinNative-Emu/Drivers](https://github.com/WinNative-Emu/Drivers/tree/main/patches),
work as long as they expect to run from the Mesa root. Copy any helper files
they load (for example `aimapper/`) next to them.

## Variants

Each folder under `variants/` produces one extra zip, built from the common
patches above plus the patches in that folder:

```
patches/
  01-some-fix.patch              -> in every zip
  variants/
    lf/
      DESCRIPTION                -> one line, shown in the release notes
      apply_perf_variant.py      -> only in Turnip-Duo-vX-lf.zip
```

Result: `Turnip-Duo-vX.zip` and `Turnip-Duo-vX-lf.zip`. This repo currently has no variants, so a release has one zip.

## glibc-only patches

Files in `glibc/` are applied only to the glibc (Winlator) build, after the
common and variant patches. Use it for changes that make no sense on Android,
such as X11 presentation (WSI) changes:

```
patches/
  glibc/
    01-wsi-something.patch       -> only in the .tzst files
```

## Checking patches without a full build

```
BUILD_VERSION=test PATCH_ONLY=1 bash turnip_builder.sh
BUILD_VERSION=test PATCH_ONLY=1 BUILD_TARGET=glibc bash turnip_builder.sh   # includes glibc/
```

This clones Mesa and applies everything, then stops before downloading the
NDK or compiling.

## Active patch list (40 entries: 39 applied + 1 read-only guard)

| Patch | Purpose |
|---|---|
| `01-u_gralloc-always-use-ubwc-detection.patch` | Fallback UBWC detection when `u_gralloc_aimapper` is unavailable |
| `15-wn-add-aimapper-gralloc.py` (`aimapper/u_gralloc_aimapper.c`) | Android 16 IMapper5 SP-HAL backend, bounds checks (`m6`/`n6`/`p11`), grouped 4-plane NV12 UBWC collapse (`n5`), P010 normalization |
| `16-wn-add-ubwc-swapchain-usage.py` | Qualcomm vendor UBWC swapchain usage bit (`0x10000000`) with `MUTABLE_FORMAT` compatibility check |
| `20-kgsl-chunk-large-submits.patch` | Chunk >256-IB KGSL submits at primary CB boundaries that emitted `tu_init_hw()` (`emitted_init_hw`, `V4-4`/`p1`, preventive hardening — no failure reproduced; avoids splitting before driver-inserted suspended dynamic-rendering CBs or internal helper CSes) |
| `21-android-shader-disk-cache.patch` | Android 4 GiB zstd disk shader cache (`/code_cache`), `ENOENT` wipe recovery, `ir3` toggle switches hashed in cache UUID |
| `22-tu-dedup-vertex-buffers.patch` | Deduplicate unchanged vertex buffer `(base, size)` draw-state emissions |
| `23-tu-dedup-push-consts-and-desc-sets.patch` | Deduplicate unchanged push constants and descriptor-set bindings |
| `24-tu-suballoc-bo-pool.patch` | 4-slot suballocator BO recycle cache with `*fence = 0` reset for `SIMULTANEOUS_USE_BIT` |
| `25-tu-cached-dedicated-buffers.patch` | Promote >=64 KiB dedicated `HOST_VISIBLE\|HOST_COHERENT` non-shareable buffers to `HOST_CACHED` |
| `26-ir3-no-vs-preamble.patch` | Disable VS uniform preamble by default (`IR3_VS_PREAMBLE` toggle) |
| `27-tu-dedup-bind-pipeline.patch` | Deduplicate redundant `tu_CmdBindPipeline` calls |
| `28-tu-cs-bo-pool.patch` | 16 KB aligned `tu_cs_add_bo()` and bounded read-only CS BO pool |
| `29-ir3-matrix-reassoc-chain.patch` | Loop matrix-multiply reassociation with DCE/CSE across both draw and binning VS |
| `30-tu-z-mutable.py` | Keep `DRM_FORMAT_MOD_QCOM_COMPRESSED` swapchain images on `TILE6_3` |
| `31-kgsl-submit-sync-fastpath.patch` | Borrow single wait syncobj in `kgsl_queue_submit()` without extra `fcntl`/`close` |
| `32-kgsl-superpages-and-llc.patch` | 2 MiB SMMU alignment, IO-coherent LLC flags, 48 MiB GPU BO recycle cache with `VK_EXT_zero_initialize_device_memory` bypass & `VK_EXT_memory_budget` accounting |
| `33-kgsl-vk-context-prio-pwr-and-preempt.patch` | Standard KGSL priority mapping (`LOW=12/MEDIUM=8/HIGH=4`, default `TU_KGSL_PRIORITY=-1`), thermally-bounded GPU/L3 constraints, A7xx `BIN_PREAMBLE` BV/BR ordering fix + preventive `CP_COND_REG_EXEC(THREAD_MODE \| BR)` guard (no failure reproduced), per-tile `tu7_emit_tile_render_begin_regs`, and A7xx `RB_UNKNOWN_88F0` (`0x88f0`) + `RB_RESOLVE_SYSTEM_BUFFER_ARRAY_PITCH` (`0x88db`, `p2`) static resets |
| `34-ir3-a722-ubo-prefetch-priority.patch` | Prioritize UBO prefetches on small `a7xx_gen1` tables (`IR3_NO_UBO_PREFETCH_PRIO` toggle) |
| `35-tu-pipeline-suballoc-and-zstd-fast.patch` | 512 KiB `pipeline_suballoc`, `ZSTD_COMPRESSION_LEVEL=1`, skip inactive stage const emission |
| `36-tu-a722-smart-autotune.patch` | Small-GMEM (`<= 1 MiB`) autotuner fixes: 16-byte aligned `tile_gpu_data::samples_start`/`samples_end` for `RB_SAMPLE_COUNTER_BASE`, `ZPASS_DONE` underflow drop, separate GMEM/SYSMEM EMAs + Q8 normalization (`[1.0, 64]`, `p3`) + `+-12.5%` hysteresis, `workload_gen`, sparse-coverage per-pass `vertex_count` (`64 B/vertex * sparse_w`, direct draws only, `V7-5`) + transient-depth UBWC/CCU credit (`D1` resolved in synthetic sweep), `TU_AUTOTUNE_TRACE=1`, `TU_AUTOTUNE_STATS=1` |
| `37-tu-driconf-nxnative.patch` | Select `bandwidth` autotuner for Peanuts Native (`nxnative`) |
| `38-tu-draw-state-and-sysmem-fastpath.patch` | Dirty-masked draw-state emission, merged descriptor draw-state, skip color-only LRZ flush |
| `39-ir3-a7xx-native-trig-and-mulhi.patch` | Native A7xx trig (`IR3_TRIG_WA` toggle) and `umul_high`/`imul_high` (`IR3_NO_NATIVE_MULHI` toggle) |
| `40-ir3-a7xx-fast-fpow-and-const-pow.patch` | Non-negative constant power repeated-squaring for `16/32/64` preserving negative-base `NaN` and `pow(0,0)==1` |
| `41-tu-a7xx-barrier-cche-and-wfi-opt.patch` | Remove duplicate back-to-back `CP_WAIT_FOR_IDLE` after `TU_CMD_FLAG_CCHE_INVALIDATE` |
| `42-tu-cpu-draw-push-and-mt-fastpaths.patch` | Direct entrypoints, push-descriptor fast path, 16-slot tiling/VSC cache, lock-free VSC init, 16 MiB CS BO pool |
| `43-tu-a7xx-far-plane-depth-clamp.patch` | VS/pre-rasterization-only far-plane `z==w` rewrite (`w*(1+2^-20)`) with `gl_FragDepth` viewport-clamp preservation (`n4`) |
| `44-tu-gpl-fast-cache-probe-and-lazy-rp-ctx.patch` | Cached per-stage `nir_blake3` on GPL, deferred `nir_shader_clone`, `fdm_bin_patchpoints` clear, lazy `patchpoints_ctx` |
| `45-util-mesa-cache-db-multipart-fast-index-lookup.patch` | Shared-mmap atomic `mesa_cache_gen`, lazy partition open + failure cap reset (`n2`), race-free `init_part` pointer return (`V4-2`), remap-before-retire wipe recovery (`n1`), skip unreadable/dead partitions in `entry_write()` & `select_victim_part()` (`p10`), in-memory index pre-filter |
| `46-tu-lazy-sparse-aliasing-barriers.patch` | Track active sparse-aliased binds to skip redundant L2 barrier flushes when unused |
| `47-tu-submit-and-dynamic-rp-fastpaths.patch` | 16-slot `dynamic_gmem_cache`, inline `rp_entry_batch`, 1-in-4 steady-state sampling throttle, cached `approx_now_ns`, single-slot `kgsl_cached_submit`, primary CB `emitted_init_hw` boundary tracking (`V4-4`/`p1`), waiter-gated `timeline_cond`, `vis_stream` mutex elision |
| `48-tu-stencil-lrz-per-draw.patch` | Per-draw read-only stencil LRZ write disable |
| `49-tu-ir3-skip-unneeded-safe-const-variant.patch` | Defer monolithic `safe_const_variant` until >512 const overflow, clean `deferred_ir3[]` teardown, `empty_fs_fdm` constlen accounting |
| `50-tu-bind-pipeline-static-dedup-and-push-template.patch` | Fix `tu_CmdBindPipeline` static-state ping-pong and deduplicate push-descriptor template updates |
| `56-fd722-blob.py` | Inherited `a722_raw_magic_regs` (37 entries from `sherft2607/turnip-adreno722-duo`), `enable_tp_ubwc_flag_hint = False`, `QCTDD11168486 = True` |
| `57-fd722-duo.py` | Read-only build guard verifying FD722 / `a7xx_gen1` hardware invariants |
| `58-tu-no-force-sample-interp.patch` | Keep `force_sample_shading` under `sampleShadingEnable`; scope `tu_no_force_sample_interp` via `^(Eden\|yuzu\|citron\|sudachi\|suyu)( .*)?$\|^nxnative$` (`V4-1`) |
| `59-vk-android-release-fence-deferred.patch` | Bounded monotonic condvar wait (`MESA_VK_ANB_DEFERRED_WAIT_MS`, default 2000 ms) with soft fallback (`*pNativeFenceFd = -1`, `VK_SUCCESS`) and real error mapping (`V4-7`) |
| `60-vk-android-nv21-p010.patch` | Bit-30-tagged NV21 Cr/Cb swizzle and Vulkan P010 format/view/plane mappings |
| `61-tu-fix-vpc-strict-aliasing.patch` | Fix strict-aliasing UB in `tu6_emit_vpc()` and `tu6_emit_blend_constants()` |
