# Turnip Vulkan Driver for Retroid Pocket Duo (Adreno 722)

Experimental Mesa Freedreno (Turnip) Vulkan driver fork tuned for the **Retroid Pocket Duo (Qualcomm Adreno 722, Android 16)**, building on upstream Mesa and earlier work by `vauzi`, `WinNative-Emu`, and `sherft2607`.

> **AI Collaboration & Experimental Notice:** Maintained by `chendo24`. Patches 20–61 (excluding Patch 56, inherited from `sherft2607/turnip-adreno722-duo`), builds, and hardware tests were created with **Gemini Neon**; 7 rounds of independent code/binary auditing and the 5-round on-device benchmark re-check were performed by **Claude Mythos 5.2**. Unofficial experimental build — do **not** report issues from this fork to upstream Mesa.

**Quick Links:** [Download & Install](#download--install) · [What This Driver Does](#what-this-driver-does--whats-new-in-v147) · [Benchmarks](#benchmarks-synthetic-retroid-pocket-duo) · [Sky-High Sundae Fix](#visual-fix-mario-kart-8-deluxe--sky-high-sundae) · [Recommended Settings](#recommended-retroid-pocket-duo-settings) · [Technical Details](#technical-reference) · [Credits](#credits--licenses)

---

## Download & Install

* **Latest Release:** [**Turnip Duo v14.7 (`Turnip-Duo-v14.7.zip`)**](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.7) — Mesa `27.0.0-devel` (`dbfb907dbf0d`), **Vulkan `1.4.370`**, Android 16 (`16 KB` aligned, `minApi 30`), Full LTO + on-device PGO, `libzstd` disk shader cache
* **Full Release Notes:** [release_notes/14.7.md](release_notes/14.7.md)

1. Download **`Turnip-Duo-v14.7.zip`** from [Releases](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.7).
2. Open your emulator (**Peanuts Native**, **Eden**, **Citron**, **Kenji-NX**, **Azahar**, **Cemu**).
3. Import the `.zip` in the GPU Driver Manager and select **Turnip Duo v14.7**.

---

## What This Driver Does & What's New in v14.7

Turnip Duo focuses on the specific bottlenecks and quirks of the **Adreno 722 (`1 MiB` GMEM, Android 16, dual screen)**:

* **Responsive second screen & Android UI *(fixed in v14.7)*:** Reverted a `v12.0`–`v14.6` GPU priority regression (`TU_KGSL_PRIORITY=2` → `-1`), restoring normal Vulkan queue priorities (`LOW`/`MEDIUM`/`HIGH`) so overlays and second-screen menus no longer freeze under heavy GPU load (`0.2 FPS` → `25.8–93.4 FPS` in contention tests).
* **Smarter Adreno 722 (`1 MiB` GMEM) autotuning *(improved in v14.7)*:** Picks `GMEM` (tiled) vs `SYSMEM` (direct) per render pass with zero mode oscillation (`0/200` switches across all 60 sweep points), eliminates 1080p frame-pacing spikes (`p95 -63.8%`), removes the `64`/`128` tile cutoffs (`-69.5%` on 1440p MRT4, `-50.8%` on 4K MRT1), and fixes low-fill 1440p geometry passes.
* **Lower CPU & shader-compile overhead:** Fast Vulkan draw/push-descriptor/pipeline dedup paths, 2 MiB SMMU superpages + IO-coherent LLC flags, on-device PGO + Full LTO, and an Android `libzstd` disk shader cache enabled by default.
* **Emulator & Android 16 compatibility *(hardened in v14.7)*:** Android 16 `IMapper5` gralloc with bounds checks, bit-exact `NV12` / `NV21` / `P010` video/overlay formats, UBWC swapchain hygiene, bounded deferred release-fence waits, per-draw stencil LRZ (3DS), Switch-emulator driconf scoping (`Eden`/`yuzu`/`Peanuts Native`), and the *Mario Kart 8 Deluxe* Sky-High Sundae far-plane fix (`S4` PASS).
* **Stability & safety fixes *(new in v14.7)*:** Fixed A7xx preemption (`BIN_PREAMBLE` BV overwrite + cross-context `0x88f0` / `0x88db` resets — `28,098` live hardware preemptions in a 52-second soak with `0` faults), zero-initialized GPU BO recycling (`C1`), shader cache key UUID (`C2`) + race-free cache wipes, and a C++ strict-aliasing bug in `tu6_emit_vpc` verified via a mandatory dual-build parity guard (`67/67` binary checks, `34/34` hardware correctness checks, bit-identical reproducible builds).

> **Known limits & experimental status:**
> * **Live gameplay (*Breath of the Wild*):** On an earlier `v14.7` candidate (`26f5f314`), *Mario Kart 8 Deluxe* (Sky-High Sundae) and *Link's Awakening* ran without issues, while *Breath of the Wild* hung once (with kernel page-fault lines; root cause not determined). On the final `15d33111` binary, preventive preemption/chunk hardening was added and all synthetic/silicon/soak gates passed with zero faults, but a multi-start live *Breath of the Wild* comparison against `v14.6` has not yet been completed (published by owner decision as an experimental build).
> * **Autotuner & CPU trade-offs:** Indirect draws are not yet counted in the autotuner's vertex term, and first frames / `>25%` vertex-count shifts can momentarily trigger resets (tracked for a future release). Pure CPU command recording is ~`2–6%` slower than `v14.6` in six synthetic rows due to the added correctness guards; GPU totals stay within ~`1.5%`.

---

## Benchmarks (Synthetic, Retroid Pocket Duo)

### 1. Second-Screen / UI Responsiveness Under ~99% GPU Load (G7 Contention, 5 Rounds)

Higher UI FPS = smoother second-screen menu and Android UI while a heavy game saturates the GPU.

| Contention Mode | `v14.6` UI FPS | **`v14.7` UI FPS** | Qualcomm OEM (`1.3.284`) |
| :--- | :---: | :---: | :---: |
| **Full Saturation · 120 Hz UI** | `0.2 FPS` *(starved)* | **`93.4 FPS`** | `91.2 FPS` |
| **Full Saturation · 60 Hz UI** | `0.2 FPS` *(starved)* | **`11.0 FPS`** *(2/10 rounds ~6 FPS)* | `10.6 FPS` |
| **Realistic Load · 120 Hz UI** | `0.2 FPS` *(starved)* | **`49.4 FPS`** | `46.9 FPS` |
| **Realistic Load · 60 Hz UI** | `0.2 FPS` *(starved)* | **`25.8 FPS`** | `26.9 FPS` |

### 2. Turnip Duo `v14.7` vs Qualcomm OEM & Community Turnip Drivers

> **Method & fair disclosure:** Synthetic Vulkan microbenchmarks on one Retroid Pocket Duo (`Adreno 722`, `taskset 80`, screen off, `20–60` frames/test, `0` KGSL GPU faults). This is this fork's own suite: `T*`, `SW*`, `PN*`, `N3DS*`, and `MD*` are in `v14.7`'s PGO training set, while `AF2` and `BOTW D` are held out. **`v14.7`, `v14.6`, and Qualcomm OEM** are 5-round interleaved medians independently re-checked by **Claude Mythos 5.2** (0 kernel page faults); the 7 community builds are 1 run each from the same-day sweep. **Synthetic only — not real-game FPS.**

*(↑ = higher FPS is better · ↓ = lower ms is better)*

| Synthetic Workload | **`v14.7`** *(5-rd)* | `v14.6` *(5-rd)* | Qualcomm OEM *(5-rd)* | `faux123` v1.3.1 | `StevenMXZ` R4-patch | `Banner` 1215-r2 (710) | `MrPurple` T31v2 | `Vauzi` v4.8-unif | `sherft` v5.1 | `whitebelyash` V32 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Switch 1080p Docked (`SW3`, ↑)** | **101.8** | 102.3 | 99.9 | 82.7 | 90.9 | 88.2 | 65.3 | 37.7 | 37.6 | 37.4 |
| **Switch 3K Draws (`SW2`, ↑)** | **147.7** | 152.3 | 105.9 | 106.7 | 66.3 | 64.7 | 44.9 | 83.7 | 82.1 | 79.2 |
| **Cold Shaders (`T1`, ms ↓)** | **121.1** | 122.3 | 241.9 | 177.6 | 184.8 | 186.1 | 184.0 | 187.6 | 185.4 | 178.6 |
| **4K Draws CPU (`T3 CPU`, ms ↓)** | **0.64** | 0.63 | 1.15 | 1.85 | 1.87 | 1.87 | 2.64 | 1.78 | 2.39 | 2.43 |
| **64 MiB SMMU/LLC (`T5`, ms ↓)** | **44.6** | 44.6 | 145.9 | 146.2 | 146.1 | 146.2 | 146.0 | 146.5 | 146.4 | 146.4 |
| **Peanuts MK8D (`PN1`, ms ↓)** | **71.2** | 70.9 | 105.1¹ | 101.5 | 91.2 | 87.5 | 223.7 | 105.2 | 105.5 | 110.5 |
| **Peanuts Enc CPU (`PN2`, ms ↓)** | **1.63** | 1.60 | 6.60¹ | 1.73 | 2.28 | 2.37 | 2.73 | 2.21 | 2.42 | 2.45 |
| **3DS Dual-Screen 4× (`N3DS2`, ↑)** | **28.2** | 28.3 | 28.3 | 21.9 | 18.1 | 18.2 | 21.9 | 16.4 | 16.5 | 16.5 |
| **3DS 2K Batches (`N3DS3`, ↑)** | **222.4** | 224.3 | 144.0 | 171.8 | 109.6 | 115.8 | 88.8 | 111.3 | 108.5 | 121.6 |
| **MSAA 4× 1080p (`MD1`, ↑)** | **516.8** | 532.3 | 511.1 | 359.5 | 417.7 | 455.3 | 380.4 | 27.8 | 28.1 | 28.0 |
| **Deferred 1080p (`MD2`, ↑)** | **484.7** | 481.4 | 506.2 | 63.7 | 334.4 | 342.8 | 319.0 | 62.0 | 63.1 | 62.0 |
| **4-Thread Record (`AF2`, ↑, *held-out*)** | **507.2** | 507.1 | 419.2 | 415.7 | 447.4 | 436.4 | 431.6 | 440.8 | 453.3 | 438.5 |
| **BOTW Record CPU (`BOTW D`, ms ↓, *held-out*)** | **0.62** | 0.60 | *n/a*² | 1.22 | 1.52 | 1.50 | 2.25 | 1.18 | 1.25 | 2.36 |

*¹ Qualcomm OEM runs `PN1`/`PN2` on a fallback path (9/11 readiness: `placed=0`, `gpl=0`). ² `test_v145_botw` requires Turnip's `HMI` symbol and does not run on Qualcomm OEM.*

**What this comparison actually shows:**
* **`v14.7` vs `v14.6`:** Equally fast in this suite (`v14.7` compiles ~1% faster, `v14.6` records ~2% faster in `PN2`), while `v14.7` fixes the `S4` far-plane check (which `v14.6` fails), the second-screen priority starvation, preemption/RB2 resets, autotuner spikes/1440p/4K, and memory/cache/WSI bugs.
* **`v14.7` vs Qualcomm OEM (`1.3.284`):** Same GPU throughput (`SW3`, `N3DS2`, `MD1`, `MD2`), ~`1.4–1.5×` faster in draw-heavy tests (`1.8–4×` less CPU recording), `2–2.4×` faster cold shader compilation, and `3.3×` faster on the 64 MiB compute/SMMU test.
* **`v14.7` vs community Turnip builds:** The large `2–20×` gaps come from **render-mode choice per pass** (`v14.7` picks the faster `GMEM`/`SYSMEM` mode per pass where several builds end up in the slower one — confirmed by forcing `TU_DEBUG=sysmem` on `v14.7`, which drops `MD1`/`MD2`/`SW3` to the same range). Separately, `v14.7` uses **`1.6–4×` less CPU time in command recording** (including on held-out `AF2` and `BOTW D`) and enables Android's disk shader cache by default (upstream Mesa leaves it off by default).

<details>
<summary><strong>More Synthetic Results: High-Res Autotuner & Held-Out PGO</strong> — click to expand</summary>

* **Autotuner ledger (`v14.6` → `v14.7`, 5 interleaved rounds):**
  * `1080p_mrt4_rp_qs035`: `28/80` oscillation spikes → **`0/80` spikes** (`mean -39.2%`, `p95 -63.8%`)
  * `1440p_mrt4_rp_qs035`: `11.01` → **`3.36 ms` (`-69.5%`)**
  * `4k_mrt1_rp_qs025`: `7.43` → **`3.66 ms` (`-50.8%`)**
  * `1440p_geom_rp` (4,096 tiny triangles): `1.34` → **`1.34 ms`** (former `+148%` regression eliminated; `60/60` awake and `56/60` asleep G4 PASS, `0/200` switches)
* **Held-out PGO A/B (`14.7-nopgo` → `v14.7`):** `BOTW_C_DYNRP_REC` **`-24.5%`**, `BOTW_D_FRAME_REC` **`-17.8%`**, `BOTW_D_SUBMIT_CPU` **`-17.8%`**, `BOTW_D_FRAME_TOTAL` **`-15.3%`**, zero rows slower by `>1%`.
* **Silicon check (`S1`–`S4`):** `v14.7` passes `S1`–`S4`; `v14.6` passes `S1`–`S3` and fails `S4`; Qualcomm OEM passes `S2` and `S4`.

</details>

---

## Visual Fix (Mario Kart 8 Deluxe — Sky-High Sundae)

| Before (`v14.3` — far-plane 1-ULP depth loss) | After (`v14.5+` / `v14.7` — Patch 43 fix) |
| :---: | :---: |
| ![Sky-High Sundae before fix on Turnip Duo v14.3](assets/screenshots/mk8d-sky-high-sundae-before-v14.3.jpg) | ![Sky-High Sundae after fix on Turnip Duo v14.5](assets/screenshots/mk8d-sky-high-sundae-after-v14.5.jpg) |
| *Flickering salmon-pink skybox triangles* | *Clean blue sky* |

---

## Recommended Retroid Pocket Duo Settings

* **Performance Mode:** **`Performance`** for Switch emulation (`Standard` is fine for lighter systems).
* **Smart Fan Curve** (`20%` hardware minimum; set **`Thermal zone reference` → `GPU`**, then tap **Save**):

| Temp | Recommended (Switch) | Quiet All-Round | Stock Default |
| :---: | :---: | :---: | :---: |
| **`25 °C`** | **20%** | 20% | 20% |
| **`45 °C`** | **20%** | 20% | 20% |
| **`65 °C`** | **55%** | 35–40% | 45% |
| **`85 °C`** | **95–100%** | 80–85% | 70% |
| **`105 °C`** | **100%** | 100% | 100% |

* **Peanuts Native:** Driver **`Turnip Duo v14.7`**, default memory mode (no `TU_DEBUG` override), **`Upscaler: SGSR1`**, **`Background pipelines: On`**.
* **Eden / Citron / Sudachi:** Graphics Accuracy `Normal`, VSync `Mailbox` / `FIFO Relaxed`, Filter `Bilinear`.
* **Azahar (3DS) / Cemu (Wii U) / DXVK:** Default settings work out of the box (DXVK/vkd3d stay on upstream `prefer_sysmem`).

---

## Technical Reference

<details>
<summary><strong>Target Hardware & Adreno 722 Ground Truth</strong> — click to expand</summary>

| Parameter | Verified Duo Value |
| :--- | :--- |
| **Device / OS** | Retroid Pocket Duo · Android 16 (API 36, `16 KB` `PT_LOAD` page alignment) |
| **SoC / CPU** | Qualcomm Dragonwing Q7790 (`CQ7790S`) — 1× + 4× Cortex-A720 + 3× Cortex-A520 (`armv8.6-a+dotprod+fp16`, no SVE) |
| **GPU / Chip ID** | Qualcomm Adreno (TM) 722 · `0x43020100` (`gpurev 0x00071100`) |
| **GMEM / Bank Bit / Shared Mem** | `1 MiB` on-chip GMEM · `highest_bank_bit = 15` · `32 KiB` compute shared memory |
| **CCU / Prefetches / UBWC** | `num_ccu = 2` (`64×16` tile align) · prefetches `fs=4, non_fs=8, bin_vs=16` · `has_subpass_fence = false` · UBWC `4.0` (`32 B` min) |
| **Magic Regs & `forcecb`** | 37 `a722_raw_magic_regs` (inherited from `sherft2607`, no vendor blob dump archived); `TU_DEBUG=forcecb` stays OFF (reproduced stale LRZ on Moving-Z and unsupported by Patch 33 preemption fix) |

</details>

<details>
<summary><strong>Release History (`v10.0` → `v14.7`)</strong> — click to expand</summary>

| Version | Highlights | Notes |
| :---: | :--- | :--- |
| **[v14.7](release_notes/14.7.md)** | Second-screen priority fix, A7xx preemption & `0x88f0`/`0x88db` resets, autotuner oscillation/1440p/4K/geometry fixes, zero-init BO + cache UUID/wipe/EACCES + WSI bounds/NV21/P010 + release-fence + `tu6_emit_vpc` UB fix & parity guard | [14.7.md](release_notes/14.7.md) |
| **[v14.6](release_notes/14.6.md)** | Per-draw read-only stencil LRZ (Patch 48), skip unneeded `safe_const_variant` (Patch 49), static-state ping-pong & push-template dedup (Patch 50) *(historical)* | [14.6.md](release_notes/14.6.md) |
| **[v14.5](release_notes/14.5.md)** | Lazy sparse-aliasing L2 barriers (Patch 46), dynamic-RP GMEM cache & KGSL submit pool (Patch 47) *(historical)* | [14.5.md](release_notes/14.5.md) |
| **[v14.4](release_notes/14.4.md)** | Sky-High Sundae far-plane clamp (Patch 43), fast GPL cache probes (Patch 44), shared-mmap multipart disk cache (Patch 45) *(historical)* | [14.4.md](release_notes/14.4.md) |
| **[v14.0–v14.3](release_notes/14.3.md)** | Native A7xx trig/`mulhi`, MK8D shader fixes, BO recycling, dynamic tiling cache *(historical)* | [14.3](release_notes/14.3.md) · [14.2](release_notes/14.2.md) · [14.1](release_notes/14.1.md) · [14.0](release_notes/v14.0.md) |
| **[v10.0–v13.0](release_notes/v13.0.md)** | Small-GMEM autotuner, 2 MiB SMMU superpages + LLC, Full LTO, `libzstd` disk shader cache *(historical; v12.0 introduced `TU_KGSL_PRIORITY=2`, reverted in v14.7)* | [13.0](release_notes/v13.0.md) · [12.1](release_notes/v12.1.md) · [12.0](release_notes/v12.0.md) · [11.0](release_notes/v11.0.md) · [10.0](release_notes/v10.0.md) |

</details>

<details>
<summary><strong>Binary Verification, 40-Patch Stack & Runtime Overrides</strong> — click to expand</summary>

* **Binary gates (`v14.7`):** `67/67` `verify-driver.sh` PASS (`22/22` negative tests rejected) · bit-identical `.so` (`15d33111...`, `10.4 MB`) and `.zip` (`99517ed0...`, `3.37 MB`) across clean & `CCACHE_DISABLE=1` builds · `34/34` Gate G1 hardware tests PASS · strict vs `-fno-strict-aliasing` parity guard PASS (`profiles/parity-guard-v14.7.log`) · `0` SVE, `16 KB` `PT_LOAD`, `minApi 30`, `0 0 0 0 0 0 0 0` KGSL GPU faults.
* **Patches (`patches/` — 39 applied + 1 read-only guard, zero fuzz):** See [patches/README.md](patches/README.md) for the complete index of all 40 patches.
* **Key runtime overrides** (none required for normal use): `TU_AUTOTUNE_ALGO` / `debug.mesa.tu.autotune.algo` (`bandwidth` / `prefer_sysmem` / `prefer_gmem`), `TU_AUTOTUNE_TRACE=1`, `TU_AUTOTUNE_STATS=1`, `TU_KGSL_PRIORITY` (default `-1`), `MESA_VK_ANB_DEFERRED_WAIT_MS` (default `2000`), `MESA_SHADER_CACHE_DISABLE=true`, `IR3_VS_PREAMBLE`, `IR3_NO_UBO_PREFETCH_PRIO`, `IR3_TRIG_WA`, `IR3_NO_NATIVE_MULHI` (all four `ir3` switches hashed into cache UUID).

</details>

<details>
<summary><strong>Building From Source & Publishing</strong> — click to expand</summary>

All release pins (`MESA_REF`, NDK r29 clang/lld checksums, `ANDROID_MIN_API=30`, tracked `profiles/pgo_v147.profdata`, and gated `.so`/parity-guard hashes) live in [`release-defaults.env`](release-defaults.env).

```bash
# Check zero-fuzz patch application
BUILD_VERSION=14.7 PATCH_ONLY=1 bash turnip_builder.sh

# Build release Android AdrenoTools ZIP (pinned Mesa, NDK r29, Full LTO, static libzstd 1.5.7, tracked PGO)
BUILD_VERSION=14.7 bash turnip_builder.sh
```

CI (`.github/workflows/turnip_builder.yml`) enforces the pinned PGO, `PATCHES_SHA256`, parity-guard, and gated `.so` hashes. For manual release publishing from a local build directory (with no other `*.zip` in `<build_dir>`), verify `.zip` (`99517ed0...`) and inner `.so` (`15d33111...`), run `verify-driver.sh 14.7`, commit & push to `fork` (`chendo24/turnip-adreno722-duo`), generate notes via `OUT_DIR=<build_dir> python3 release_notes.py > RELEASE_NOTES.md`, publish with `gh release create 14.7 ... --repo chendo24/turnip-adreno722-duo --target <commit>`, and download the asset back to confirm its SHA-256.

</details>

---

## Credits & Licenses

* **Mesa Freedreno Project:** Mesa graphics development team (MIT License).
* **Base Patch Set:** `vauzi` (`sw` branch) and `WinNative-Emu` (IMapper5 / UBWC swapchain).
* **Adreno 722 Hardware Profiling, Patch 56 Magic Regs & Earlier Duo Releases:** `sherft2607`.
* **v8–v14.7 Maintainer, Patches 20–61 (excluding Patch 56), PGO Toolchain & Device Testing:** `chendo24` with **Gemini Neon**.
* **v14.7 Independent Code/Binary Audits & On-Device Benchmark Re-Check:** **Claude Mythos 5.2** (7 audit rounds + 5-round on-device re-verification).
* See [LICENSE](LICENSE) for full repository and third-party license notices.
