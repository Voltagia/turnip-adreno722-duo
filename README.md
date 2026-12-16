# Turnip Duo v14.8.5

**Vulkan driver for the Retroid Pocket Duo · Adreno 722 · Android 16**

[**Download Turnip-Duo-v14.8.5.zip**](https://github.com/chendo24/turnip-adreno722-duo/releases/download/14.8.5/Turnip-Duo-v14.8.5.zip) · [Release notes](release_notes/14.8.5.md) · [Game tests](#game-tests) · [Benchmarks](#benchmarks) · [Known limits](#known-limits) · [Build from source](#technical-reference)

Turnip Duo is an unofficial build of Mesa’s open-source Vulkan driver for the Adreno 722. **14.8.5 fixes the flashes of red light and the black Crazy Cap logo in Super Mario Odyssey** reported on the Retroid Pocket Duo. It includes the Azahar, shader preparation and Breath of the Wild improvements from [14.8](release_notes/14.8.md).

## Download & Install

1. Download the [14.8.5 driver ZIP](https://github.com/chendo24/turnip-adreno722-duo/releases/download/14.8.5/Turnip-Duo-v14.8.5.zip). Leave it zipped.
2. Open the GPU driver manager in an emulator with AdrenoTools support. Import the file and select **Turnip Duo v14.8.5**. Check any per-game driver selection.
3. Restart the game. The first launch may need to prepare shaders. Your saves and existing shader caches can stay in place.

No root access or custom driver properties are needed. To roll back, select your old driver or install [Turnip Duo v14.8](https://github.com/chendo24/turnip-adreno722-duo/releases/tag/14.8) and restart the game.

| Build | Details |
| --- | --- |
| Driver | Mesa 27.0.0-devel · Vulkan 1.4.370 · arm64-v8a |
| Package | AdrenoTools · Android API 30 minimum · 16 KB aligned · tested on Android 16 |
| ZIP SHA-256 | `2d9ed21994003306c128b93d8c637a90d28accbcb651e65d7631d8713bfb6aa9` |

## Super Mario Odyssey on 14.8.5

We reproduced a player’s report in **Peanuts Native 0.2.2.1** with game version **1.4.1**. On the same Duo we replayed the same camera movements with both drivers. Background pipelines stayed on and the emulator settings stayed the same.

| Where to look | 14.8 | 14.8.5 |
| --- | --- | --- |
| Sand Kingdom, facing Tostarena at night | Red pools of light flicker across the sand. Some ice turns green. | The sand and ice keep their expected colours as the camera turns. |
| Crazy Cap, talking to the left clerk | The gold emblem on the hat turns black. | It stays gold throughout the 16-second recording. |
| Camera pans in Tostarena, range of run averages | 59.95–60.00 fps | 59.95–59.98 fps |

[Patch 93](patches/93-ir3-a722-fragment-stc.patch) changes when a small part of a fragment shader can run on Adreno 722. It applies to shaders that store constants during setup, regardless of the game. Other shaders keep their usual scheduling. No game profile, cache wipe or debug setting is needed.

[Video checks, timing and test method](benchmarks/14.8.5-odyssey.md) · [Release notes](release_notes/14.8.5.md)

## Improvements carried over from 14.8

The following comparisons are the original **14.7 vs 14.8** results. The 14.8.5 gameplay tests are listed above.

- **Azahar and Azahar RF** — The GPU tracks which alpha values changed between framebuffer copies. Compatible copies touch smaller regions, and more render targets can stay compressed. In the 3D prologue of *Professor Layton and the Miracle Mask*, standard Azahar rose from **7–8 to 29–30 fps** at 3× resolution.
- **Breath of the Wild** — Vertex uniform uploads stay within the vectors requested by the shader. We recorded **zero new GPU read faults** around the pond at Oman Au on 14.8, down from more than 200 per pass on 14.7. A separate change keeps the foreground of the shrine elevator visible after the loading screen.
- **Shader preparation** — The driver reuses matching shader stages across pipelines. Peanuts Native can prepare more shaders in parallel before the first frame. Preparing the same shaders across five games took **61.2% less time**. Azahar can share large vertex programs across different lighting effects.
- **Rendering fixes** — Depth culling accounts for later stencil writes and fragment shaders that read attachments. Compatible sRGB and UNORM copies preserve the encoded color values. A compiler fix keeps values used only in shader branches.

The driver now waits for a coverage measurement before assuming a pass draws very few pixels. A change in the number of vertices can update the cost of tiling without discarding the measured coverage.

The second-screen priority fix and Sky-High Sundae skybox correction from previous releases are included. See the [patch index](patches/README.md) for the individual changes.

## Game tests

For the latest **14.8.5** results, see [Super Mario Odyssey](#super-mario-odyssey-on-1485). The tables below compare 14.7 and 14.8.

### Switch shader preparation

**207.7 s → 80.6 s across five games.** The same set of shaders took **127.1 seconds less** to prepare on 14.8. The size of the gain depends on the game and how much work is already cached.

| Peanuts Native 0.2.1 | Pipeline keys | 14.7 | 14.8 | Time saved |
| --- | ---: | ---: | ---: | ---: |
| Mario Kart 8 Deluxe | 7,290 | 77.8 s | 27.4 s | 50.4 s (65%) |
| Breath of the Wild | 1,262 | 32.2 s | 13.3 s | 18.9 s (59%) |
| Link’s Awakening | 454 | 20.7 s | 6.8 s | 13.9 s (67%) |
| Super Mario Odyssey | 2,122 | 46.5 s | 19.9 s | 26.6 s (57%) |
| Super Mario Bros. Wonder | 849 | 30.5 s | 13.2 s | 17.3 s (57%) |
| **Five games** | **11,977** | **207.7 s** | **80.6 s** | **127.1 s (61.2%)** |

Each row adds the two preparation phases reported by Peanuts Native. A full launch also includes loading the game. With a populated cache the emulator may have much less to do.

<details>
<summary>How the shader comparison was run</summary>

One run per game and driver on the same Duo. Each run started with an empty driver pipeline cache, the Mesa disk cache disabled and the same two history files for that game. The emulator used four workers with Background pipelines enabled. The histories contained 11,977 pipeline keys and 3,347 shader programs. Each driver built 11,946 pipelines and skipped the same 31 stale Mario Kart entries. A separate cache name isolated the stock 14.7 library where needed. The library bytes were verified against the published ZIP.

[Per-phase times, counts and input hashes](benchmarks/14.8-shaders.csv)

</details>

### Professor Layton on 3DS

Standard Azahar went from **7–8 fps at 25–27% game speed** on 14.7 to **29–30 fps at 99–100%** on 14.8. Both runs used the same saved scene. Azahar RF also reached 29–30 fps with 14.8. These readings come from the overlay with the normal speed limit enabled. VSync was off in standard Azahar and on in RF for these capped runs.

| Prologue in Professor Layton and the Miracle Mask | 14.7 uncapped | 14.8 uncapped | Throughput |
| --- | ---: | ---: | ---: |
| Azahar 2127.1.1 | 7.45 fps | 47.81 fps | 6.42× |
| Azahar RF 333d9c782 | 61.24 fps | 127.78 fps | 2.09× |

For the uncapped comparison above, we timed the same 690 game frames at 3× internal resolution. Both apps used a 1920 × 1080 upper surface, a 1600 × 960 game image with integer scaling and a 1280 × 960 lower surface. Hardware shaders, duplicate-frame skipping and VSync were off. Values above 30 fps measure available processing speed. The game normally targets 30 fps. RF remains faster in this scene. Its bundled v53 driver reached 60.88 fps in the same uncapped test. [Timing data](benchmarks/14.8-layton.csv)

### Switch gameplay

| Game | Route | 14.7 | 14.8 | Runs per build |
| --- | --- | ---: | ---: | ---: |
| Link’s Awakening | Mabe Village | 57.3 fps | 57.3 fps | 2 |
| Super Mario Odyssey | Cascade Kingdom | 59.9 fps | 60.0 fps | 2 |
| Super Mario Bros. Wonder | Welcome to the Flower Kingdom | 60.0 fps | 60.0 fps | 2 |
| Mario Kart 8 Deluxe | Sky-High Sundae | 59.9 fps | 59.9 fps | 1 |

Across these routes the average frame rate changed little. The biggest gains in the Switch tests came before gameplay, while preparing shaders. The table uses existing pipeline histories and the same route sections with video capture off. [Individual runs, frame times and drops](benchmarks/14.8-gameplay.csv) give the average of each run’s five-second fps reports. Frame-time and drop figures use only complete presentation intervals within the route. The p95 column averages the reported 95th percentiles. The emulator reported Android thermal status 3 for both drivers across these gameplay samples. The CSV includes the sampled GPU clocks and load.

In the recorded Sky-High Sundae transition with track history, both versions showed the ice cream cone as soon as the track appeared. Neither skipped a draw during that transition. Later in the race Peanuts Native reported 9 dropped frames out of 1,500 on 14.8 and 0 out of 1,500 on 14.7. The 14.8 run requested three more pipelines and skipped 18 draws while waiting. A single race per driver gives too little data to establish a consistent difference.

### Breath of the Wild

At the Oman Au pond, the water stayed visible throughout a 31-second walk and swim on 14.8. The GPU reported **zero new read faults**. The counters rose by 212 and 210 between the first and last samples on two shorter 14.7 passes. The elevator’s front panel disappeared briefly on 14.7. It stayed visible in two indoor reloads and one descent from the entrance on 14.8. A separate 25-second run without video capture averaged 30.0 fps near the water, with no drops in the 600 frames covered by complete presentation reports.

<details>
<summary>GPU page faults during the pond test</summary>

| Driver | Time between samples | New read faults between samples | New read faults across the entire capture |
| --- | ---: | ---: | ---: |
| 14.7, pass 1 | 15.5 s | 212 | 213 |
| 14.7, pass 2 | 12.4 s | 210 | 230 |
| 14.8 | 30.4 s | 0 | 0 |

These are changes in the KGSL counters for the Peanuts game process. The entire capture includes the time immediately before the first sample and after the last. The two versions were tested on the same route for different lengths of time.

</details>

## Known limits

- **Mario Kart 8 Deluxe** — With Background pipelines on in Peanuts Native 0.2.1, the title demo or a new track can briefly show incomplete scenery. On Sky-High Sundae, median preparation fell from 7.4 to 4.2 s, and the large ice cream cone appeared 0.18 s after the fade instead of 0.40 s. The first texture-heavy frame took **423 ms on 14.8 vs 351 ms on 14.7** (three first visits per version). The game still skipped draws while waiting for shaders. The earlier skybox fix addresses a separate depth issue. [Three first visits per driver](benchmarks/14.8-sky-high.csv)
- **Luigi’s Mansion 2** — With hardware shaders off at 3×, walking outside Gloomy Manor remained slow. Standard Azahar ran at a median of 6 fps and 11% game speed. Azahar RF reached 14 fps and 23% through the game menu. Loading a temporary RF save state froze the scene on both 14.8 and RF’s bundled v53. We excluded the frozen runs from speed comparisons.
- **Scope** — These results cover specific scenes on one Android 16 Duo. Other games, devices and emulator versions can behave differently. If you contact the maintainer, include the game, emulator version and steps to reproduce. Please keep reports about this unofficial build out of upstream Mesa.

## Benchmarks

These are **Vulkan microbenchmarks** on one Retroid Pocket Duo. Both drivers ran the same test executables from the earlier README comparison. The table shows the median of five alternating runs per driver, with the screen off. The order reverses each round. The main suite uses `taskset 80` and the original frame counts. The game tests above time actual emulators.

A positive change means more fps or more time spent, depending on the unit. Small changes can fall within the run-to-run spread. [All five rounds and medians](benchmarks/14.8-vs-14.7.csv) include slower results too.

### Second-screen responsiveness

G7 simulates the second screen by running a UI workload on the system driver alongside a heavy Vulkan workload on Turnip. Higher UI fps is better. The 120 Hz test uses high queue priority and the 60 Hz test uses medium priority. The measurements describe what the UI can render under contention. Actual output can fall well below the requested refresh rate.

| G7 contention | 14.7 UI fps | 14.8 UI fps | Change | GPU busy on 14.8 |
| --- | ---: | ---: | ---: | ---: |
| Full saturation · 120 Hz | 93.4 | 93.5 | +0.1% | 98.7% |
| Full saturation · 60 Hz | 11.7 | 11.6 | -0.9% | 99.0% |
| Game-like load · 120 Hz | 51.9 | 51.8 | -0.2% | 98.8% |
| Game-like load · 60 Hz | 27.3 | 28.3 | +3.7% | 98.8% |

At full saturation with a 120 Hz target, the median UI submission took 10.70 ms on both drivers. See [UI timings per run](benchmarks/14.8-second-screen.csv) for p50, p90, p99 and the share of submissions that exceeded the frame budget. These times cover queue submission and waiting for the fence. They exclude input and display latency. The harness leaves percentiles blank for a run with fewer than 20 samples.

### Same workloads as 14.7

| Workload | Unit | 14.7 | 14.8 | Change |
| --- | ---: | ---: | ---: | ---: |
| Switch 1080p docked (SW3) | fps ↑ | 102.2 | 101.8 | -0.4% |
| Switch 3K draws (SW2) | fps ↑ | 142.9 | 142.5 | -0.3% |
| Cold shader compilation (T1) | ms ↓ | 120.360 | 74.054 | -38.5% |
| 4K draws, CPU (T3) | ms ↓ | 0.628 | 0.672 | +7.0% |
| 64 MiB SMMU/LLC (T5) | ms ↓ | 43.613 | 43.621 | 0.0% |
| Peanuts MK8D frame (PN1) | ms ↓ | 71.079 | 70.957 | -0.2% |
| Peanuts encode, CPU (PN2) | ms ↓ | 1.617 | 1.640 | +1.4% |
| 3DS dual screen at 4× (N3DS2) | fps ↑ | 28.3 | 28.4 | +0.4% |
| 3DS 2K batches (N3DS3) | fps ↑ | 223.2 | 221.8 | -0.6% |
| MSAA 4× 1080p (MD1) | fps ↑ | 526.2 | 521.9 | -0.8% |
| Deferred 1080p (MD2) | fps ↑ | 480.3 | 480.7 | +0.1% |
| Four-thread recording (AF2) | fps ↑ | 504.5 | 502.0 | -0.5% |
| BOTW recording, CPU (BOTW D) | ms ↓ | 0.608 | 0.597 | -1.8% |

**Cold shader compilation took 38.5% less time.** T1 finished faster in all five pairs. The 4,000-draw CPU test went the other way in every pair, from 0.628 to 0.672 ms (+0.044 ms, 7.0%). BOTW command recording took 1.8% less CPU time. All seven throughput medians changed by less than 1%. SW2 varied considerably from run to run. The five 14.7 results ranged from 136.8 to 162.0 fps and the 14.8 results from 132.5 to 152.8 fps.

The 14.7 column is a fresh baseline. The [original comparison with Qualcomm, 14.6 and seven community drivers](https://github.com/chendo24/turnip-adreno722-duo/blob/50cfe486240a8ab7fd06c7c9e023a46b960fddfc/README.md#benchmarks-synthetic-retroid-pocket-duo) remains available with its original conditions and sample counts. The 14.7 compiler profile included the T, SW, PN, N3DS and MD workloads. The 14.8 compiler profile uses captures from games in Azahar, Azahar RF and Peanuts Native.

<details>
<summary>High-resolution render passes and compiler profile tests</summary>

The autotuner test uses the same five render passes as the previous ledger. Both drivers ran these passes without a disk shader cache because the shell cache directory was read-only. Times are medians across five runs. Each run skips the first 40 frames and measures the next 80. A spike is a frame longer than 1.5 times the median for that run. Each spike count is the median of five counts.

| Render pass | 14.7 median | 14.8 median | 14.7 p95 | 14.8 p95 | Spikes, 14.7 → 14.8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `1080p_mrt4_rp_qs035` | 2.08 ms | 2.09 ms | 2.17 ms | 2.17 ms | 0 → 0 |
| `1080p_mrt4_dyn_qs035` | 2.08 ms | 2.10 ms | 2.18 ms | 2.17 ms | 0 → 0 |
| `1440p_mrt4_rp_qs035` | 3.13 ms | 3.15 ms | 3.22 ms | 3.27 ms | 0 → 0 |
| `4k_mrt1_rp_qs025` | 3.46 ms | 3.47 ms | 3.52 ms | 3.56 ms | 0 → 0 |
| `1440p_geom_rp` | 0.70 ms | 0.69 ms | 1.13 ms | 1.16 ms | 16 → 32 |

The 1440p geometry test had more spikes on 14.8. In [20 additional alternating runs per driver](benchmarks/14.8-geometry-repeat.csv) with the disk cache explicitly disabled, 538 of 1,600 frames on 14.8 crossed the relative threshold, compared with 325 on 14.7. The lower median on 14.8 also lowers the threshold. In absolute time the median of the per-run p95 values rose from 1.13 to 1.14 ms.

Each profile-guided optimization (PGO) test compares a driver with a separate build of the same version compiled without its profile. Negative numbers mean less CPU or frame time. These isolated runs use a separate sequence from the complete suite. [PGO samples](benchmarks/14.8-pgo.csv)

| Workload | 14.7 with PGO vs without | 14.8 with PGO vs without |
| --- | ---: | ---: |
| BOTW C record | -25.0% | -21.1% |
| BOTW D record | -11.7% | -14.3% |
| BOTW D submit CPU | -5.0% | -10.2% |
| BOTW D total | -0.8% | -1.0% |

Both [14.7](profiles/parity-guard-v14.7.log) and [14.8](profiles/parity-guard-v14.8.log) passed the S1 through S4 hardware checks. [S12 and S12-FDM](benchmarks/14.8-constant-limit.md) needed a different pattern of reads to reach the original 512-vector boundary on 14.8.

</details>

<details>
<summary>Previous results with Qualcomm and community drivers</summary>

These are the original 14.7 tables. They preserve the comparison with 14.6, Qualcomm and the seven community builds. The new 14.8 comparison above uses a fresh 14.7 baseline. For the original measurements, the three main columns used five rounds. Each community build ran once. Different sample counts and test dates limit direct comparisons.

| Contention Mode | `v14.6` UI FPS | **`v14.7` UI FPS** | Qualcomm OEM (`1.3.284`) |
| :--- | :---: | :---: | :---: |
| **Full Saturation · 120 Hz UI** | `0.2 FPS` *(starved)* | **`93.4 FPS`** | `91.2 FPS` |
| **Full Saturation · 60 Hz UI** | `0.2 FPS` *(starved)* | **`11.0 FPS`** *(2/10 rounds ~6 FPS)* | `10.6 FPS` |
| **Realistic Load · 120 Hz UI** | `0.2 FPS` *(starved)* | **`49.4 FPS`** | `46.9 FPS` |
| **Realistic Load · 60 Hz UI** | `0.2 FPS` *(starved)* | **`25.8 FPS`** | `26.9 FPS` |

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

¹ The Qualcomm driver used a fallback path for PN1 and PN2 because placed memory and graphics pipeline libraries were unavailable. ² The BOTW recording test requires the Turnip HMI symbol.

</details>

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

* **Peanuts Native** — Driver **`Turnip Duo v14.8.5`**, default memory mode (no `TU_DEBUG` override), **`Upscaler: SGSR1`**, **`Background pipelines: On`**.
* **Eden / Citron / Sudachi:** Graphics Accuracy `Normal`, VSync `Mailbox` / `FIFO Relaxed`, Filter `Bilinear`.
* **Azahar** — Select the Vulkan renderer to use a custom driver. The resolution and emulator version can affect game speed.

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
<summary><strong>Release History (`v10.0` → `v14.8.5`)</strong> — click to expand</summary>

| Version | Highlights | Notes |
| :---: | :--- | :--- |
| **[v14.8.5](release_notes/14.8.5.md)** | Corrects flickering light, green ice and the black Crazy Cap logo in Super Mario Odyssey on Adreno 722 | [14.8.5.md](release_notes/14.8.5.md) |
| **[v14.8](release_notes/14.8.md)** | BOTW water and shrine rendering, Azahar framebuffer copies, shader reuse, parallel shader preparation and a new game-based compiler profile | [14.8.md](release_notes/14.8.md) |
| **[v14.7](release_notes/14.7.md)** | Second-screen priority fix, A7xx preemption & `0x88f0`/`0x88db` resets, autotuner oscillation/1440p/4K/geometry fixes, zero-init BO + cache UUID/wipe/EACCES + WSI bounds/NV21/P010 + release-fence + `tu6_emit_vpc` UB fix & parity guard | [14.7.md](release_notes/14.7.md) |
| **[v14.6](release_notes/14.6.md)** | Per-draw read-only stencil LRZ (Patch 48), skip unneeded `safe_const_variant` (Patch 49), static-state ping-pong & push-template dedup (Patch 50) *(historical)* | [14.6.md](release_notes/14.6.md) |
| **[v14.5](release_notes/14.5.md)** | Lazy sparse-aliasing L2 barriers (Patch 46), dynamic-RP GMEM cache & KGSL submit pool (Patch 47) *(historical)* | [14.5.md](release_notes/14.5.md) |
| **[v14.4](release_notes/14.4.md)** | Sky-High Sundae far-plane clamp (Patch 43), fast GPL cache probes (Patch 44), shared-mmap multipart disk cache (Patch 45) *(historical)* | [14.4.md](release_notes/14.4.md) |
| **[v14.0–v14.3](release_notes/14.3.md)** | Native A7xx trig/`mulhi`, MK8D shader fixes, BO recycling, dynamic tiling cache *(historical)* | [14.3](release_notes/14.3.md) · [14.2](release_notes/14.2.md) · [14.1](release_notes/14.1.md) · [14.0](release_notes/v14.0.md) |
| **[v10.0–v13.0](release_notes/v13.0.md)** | Small-GMEM autotuner, 2 MiB SMMU superpages + LLC, Full LTO, `libzstd` disk shader cache *(historical; v12.0 introduced `TU_KGSL_PRIORITY=2`, reverted in v14.7)* | [13.0](release_notes/v13.0.md) · [12.1](release_notes/v12.1.md) · [12.0](release_notes/v12.0.md) · [11.0](release_notes/v11.0.md) · [10.0](release_notes/v10.0.md) |

</details>

<details>
<summary><strong>Release verification and source build</strong></summary>

The [build defaults](release-defaults.env) pin Mesa `dbfb907dbf0dcc32f49434c7d4d1ba81876ad280`, Android NDK r29 and the [Duo compiler profile](profiles/pgo_v1485.profdata). The Android package uses full LTO and static libzstd 1.5.7. The profile keeps the 16 captures from 14.8 with updated counters for one compiler function from a new Odyssey capture. The [patch directory](patches/README.md) contains 71 applied changes and one hardware check.

```bash
# Check that the patches apply to the pinned source
BUILD_VERSION=14.8.5 PATCH_ONLY=1 bash turnip_builder.sh

# Build the Android package
BUILD_VERSION=14.8.5 bash turnip_builder.sh
```

The output is `out/Turnip-Duo-v14.8.5.zip`. Two independent clean builds with the compiler cache disabled produced identical ZIP files. The [hardware test log](profiles/parity-guard-v14.8.5.log) compares the release with a separate build using `-fno-strict-aliasing`. Both ran the same [508 + 4 boundary input](benchmarks/14.8-constant-limit.md) as the 14.8 release. Both passed 34 of 34 suites with matching render checksums and zero GPU faults. LLVM discarded the `ir3_legalize` counters in the comparison build because its control flow differed. Both release builds accepted the updated profile.

| Component | SHA-256 |
| --- | --- |
| `libvulkan_freedreno.so` | `93f5ebaba0eb0d56f370a5be0e65e3985c9d5f5731e5b81c52a60002eec377d4` |
| PGO data | `f3dfc7092921583faf822bbb2a6f4245a7a750dc8810061f14db0d043a284727` |
| Patch set | `7bf0de90493ee9fc5f3194de58329c6efdeee681205f7a7ce91c9366db46b06b` |

For everyday use, leave the memory mode on automatic. Forcing GMEM caused a GPU timeout during a 14.7 diagnostic run of Breath of the Wild. The 14.8 and 14.8.5 game results above use automatic memory selection.

The [release workflow](.github/workflows/turnip_builder.yml) checks the expected driver, patch and PGO hashes and the two compiler builds in the parity log. The [14.7 technical reference](https://github.com/chendo24/turnip-adreno722-duo/blob/50cfe486240a8ab7fd06c7c9e023a46b960fddfc/README.md#technical-reference) lists the earlier runtime switches.

</details>

---


## Credits & Licenses

* **v14.8 and v14.8.5** — Maintained by `chendo24` with OpenAI Codex. The linked backports retain their upstream authorship.
* **Mesa Freedreno Project:** Mesa graphics development team (MIT License).
* **Base Patch Set:** `vauzi` (`sw` branch) and `WinNative-Emu` (IMapper5 / UBWC swapchain).
* **Adreno 722 Hardware Profiling, Patch 56 Magic Regs & Earlier Duo Releases:** `sherft2607`.
* **v8–v14.7 Maintainer, Patches 20–61 (excluding Patch 56), PGO Toolchain & Device Testing:** `chendo24` with **Gemini Neon**.
* **v14.7 Independent Code/Binary Audits & On-Device Benchmark Re-Check:** **Claude Mythos 5.2** (7 audit rounds + 5-round on-device re-verification).
* See [LICENSE](LICENSE) for full repository and third-party license notices.
