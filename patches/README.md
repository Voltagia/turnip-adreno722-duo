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

## Active patch list (80 applied patches and one read-only guard)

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
| `36-tu-a722-smart-autotune.patch` | Small-GMEM autotuning with aligned sample counters, underflow rejection, separate GMEM/SYSMEM averages and ±12.5% hysteresis. Sparse coverage requires a measurement. Vertex count affects live binning cost without resetting coverage history. Includes `TU_AUTOTUNE_TRACE` and `TU_AUTOTUNE_STATS`. |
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
| `48-tu-stencil-lrz-per-draw.patch` | Disable LRZ writes per draw for read-only stencil tests. A later stencil write or clear in the pass also invalidates the earlier assumption. |
| `49-tu-ir3-skip-unneeded-safe-const-variant.patch` | Defer monolithic `safe_const_variant` until >512 const overflow, clean `deferred_ir3[]` teardown, `empty_fs_fdm` constlen accounting |
| `50-tu-bind-pipeline-static-dedup-and-push-template.patch` | Fix `tu_CmdBindPipeline` static-state ping-pong and deduplicate push-descriptor template updates |
| `56-fd722-blob.py` | Inherited `a722_raw_magic_regs` (37 entries from `sherft2607/turnip-adreno722-duo`), `enable_tp_ubwc_flag_hint = False`, `QCTDD11168486 = True` |
| `57-fd722-duo.py` | Read-only build guard verifying FD722 / `a7xx_gen1` hardware invariants |
| `58-tu-no-force-sample-interp.patch` | Keep `force_sample_shading` under `sampleShadingEnable`; scope `tu_no_force_sample_interp` via `^(Eden\|yuzu\|citron\|sudachi\|suyu)( .*)?$\|^nxnative$` (`V4-1`) |
| `59-vk-android-release-fence-deferred.patch` | Bounded monotonic condvar wait (`MESA_VK_ANB_DEFERRED_WAIT_MS`, default 2000 ms) with soft fallback (`*pNativeFenceFd = -1`, `VK_SUCCESS`) and real error mapping (`V4-7`) |
| `60-vk-android-nv21-p010.patch` | Bit-30-tagged NV21 Cr/Cb swizzle and Vulkan P010 format/view/plane mappings |
| `61-tu-fix-vpc-strict-aliasing.patch` | Fix strict-aliasing UB in `tu6_emit_vpc()` and `tu6_emit_blend_constants()` |
| `62-tu-nxnative-mrt-reload.patch` | Keep single-sample, fully reloaded multi-target passes with depth in system memory for `nxnative` on small GMEM. |
| `63-ir3-a722-tight-vertex-ubo-ranges.patch` | Align Adreno 722 vertex preamble uploads to the vec4 reads requested by the shader. |
| `64-tu-citra-feedback-copies.patch` | Track changed alpha values on the GPU between repeated Citra Vulkan copies on A722. Preserve complete first and final snapshots. |
| `65-tu-citra-feedback-regions.patch` | Limit repeated Citra copies to the affected region and handle matching subregions used by Azahar RF. |
| `66-tu-citra-mutable-targets.patch` | Enable compression for selected mutable Azahar display targets. Allocate a second backing image on demand for incompatible integer views. |
| `67-tu-copy-srgb-as-unorm.patch` | Copy matching sRGB and UNORM image data directly without a temporary buffer. Keep the existing paths for filtering and resolves. |
| `68-tu-citra-feedback-cells.patch` | Use a GPU bit mask to copy only cells touched by alpha changes between Citra snapshots. |
| `69-tu-a722-stage-cache.patch` | Reuse SPIR-V translations and compiled IR3 variants across A722 pipeline misses with identical inputs. |
| `70-tu-nxnative-compile-pair.patch` | Compile vertex and fragment shaders concurrently for eligible nxnative pipelines. |
| `71-tu-graphics-cache-feedback.patch` | Report application pipeline cache hits only for entries actually found in the application cache. |
| `72-ir3-order-ready-instructions.patch` | Reduce redundant SSA scans and rank ready post-RA instructions in a single pass. |
| `73-ir3-inline-single-use.patch` | Store the first SSA consumer inline and allocate additional use sets on demand. |
| `74-nir-leaf-queries-and-deref-passes.patch` | Handle simple NIR bound queries directly and skip IR3 dereference passes when there are no dereferences. |
| `75-nir-build-algebraic-worklist-once.patch` | Collect algebraic simplification candidates in the initial walk and defer analysis until there is work. |
| `76-tu-a722-stage-budget.patch` | Keep recently used compressed NIR and compiled IR3 stages within a combined 24 MiB budget for data and entry headers. |
| `77-tu-overlap-varying-preparation.patch` | Prepare vertex outputs and fragment inputs on the existing workers before linking the pair. |
| `78-ir3-prune-detached-sources.patch` | Prune references to removed instructions without constructing a reverse index for every dead-code pass. |
| `79-ir3-demand-driven-use-sets.patch` | Build IR3 use sets only after local tests identify a candidate for shared-register or conversion folding. |
| `80-ir3-skip-empty-nir-passes.patch` | Check for relevant dereferences, non-boolean phi nodes and undefined values before scanning NIR. |
| `81-nir-index-scalar-bounds.patch` | Cache component-zero integer bounds by SSA index and retain sparse storage for the rest. |
| `82-nir-lighter-scalar-queries.patch` | Reduce setup for repeated floating-point class queries and hash ALU source swizzles in one operation. |
| `83-nir-prune-repeated-algebraic-matches.patch` | End a failed algebraic search once all remaining permutations duplicate failed choices. |
| `84-nir-cached-integer-operands.patch` | Use existing bounds of ALU operands directly when every input is known. |
| `85-tu-nxnative-reuse-library-stages.patch` | Reuse independently compiled vertex and fragment shaders in Peanuts Native across pipeline caches. Keep full library keys and a bounded set of device-local references. |
| `86-nir-check-common-operands.patch` | Reject impossible repeated operands before recursively matching NIR patterns. Keep the existing checks for swizzles and operand order. |
| `87-nir-skip-unbounded-inputs.patch` | Handle unconstrained NIR loads and simple unsigned upper bounds without a recursive walk. |
| `88-nir-pack-scalar-keys.patch` | Hash scalar instructions using a compact list of operands. Check instruction equality on every hash match. |
| `89-tu-nxnative-translate-on-cold-start.patch` | Translate eligible vertex and fragment modules during the first parallel loading phase of Peanuts Native. Stop when a populated cache is loaded or the first frame is presented. |
| `90-tu-lrz-input-attachments.patch` | Backport Mesa cc3586074. Preserve earlier fragments when an input attachment can read them and a later draw writes depth. |
| `91-nir-retain-conditional-phi-components.patch` | Backport Mesa 6084c28e2. Keep vector components that affect shader control flow even if no other instruction consumes the comparison. |
| `92-tu-a722-share-large-vertex-stages.patch` | Share large vertex shader modules in Azahar across fragment programs. When workers request the same stage concurrently, prepare the fragment shader while the first vertex build completes. |
| `93-ir3-a722-fragment-stc.patch` | On the Duo’s Adreno 722, run the preamble at its normal time if a fragment shader stores constants there with `stc`. This fixes flickering colours and a black shop emblem in Super Mario Odyssey. |
| `94a-vk-device-lifetime.patch` | Handle a failed Vulkan meta cache allocation and fix device resource setup and cleanup. Includes three Mesa changes from merge request 47339. |
| `94b-vk-replace-raster-order.patch` | Replace rasterization order access flags on a state copy so that a later pipeline can clear them. |
| `94c-tu-packed-sample-value.patch` | Pass the packed autotune counter by value for compatibility with GCC. |
| `94d-nir-check-both-derivatives.patch` | Check both texture derivatives before replacing an explicit gradient lookup with a fixed level of detail. |
| `95-vk-skip-equal-state-groups.patch` | Skip identical groups of graphics state on pipeline changes. Preserve dirty flags and the original floating point comparisons. |
| `96-vk-compare-only-bound-state.patch` | Ignore unbound cull, face, bias and line width fields when comparing raster state. Skip unused stencil and shading rate groups. |
| `97-ir3-shuffle-broadcast.patch` | Use a broadcast for a uniform scalar 32-bit shuffle. For varying indices, serve lanes with a common source or relative offset in one iteration. |
| `98-tu-bounded-large-cs-reuse.patch` | Retain up to one large read-only command buffer allocation per eligible stream, up to 16 MiB per device. Release it on expiry, explicit resource release or destruction. |
| `99-tu-cache-dynamic-descriptor-prefix.patch` | Compute dynamic descriptor offsets once per pipeline layout. Avoid rescanning earlier sets when binding at a higher index. |
