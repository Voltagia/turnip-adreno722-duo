#!/usr/bin/env python3
"""gta5 variant (A/B test): revert remaining Duo-only patches (16, 58, 61, HBB=15, has_lpac=False).

Paired with 90-tu-gta5-a730-magic-regs.py and 91-tu-gta5-upstream-mutable.py to
isolate whether the remaining semi-transparent UI box flicker in Super Mario 3D
World comes from one of these four differences vs faux123:
  - 16-wn-add-ubwc-swapchain-usage.py (ahb_vendor_usage_compressed -> 0)
  - 58-tu-no-force-sample-interp.patch (restore upstream force_sample_interp)
  - 61-tu-vb-dedup.py (TU_VB_DEDUP default -> false)
  - 56-fd722-blob.py (remove highest_bank_bit=15 and has_lpac=False; keep num_ccu=2)

Run from the Mesa source root after the -mixed patches. A missing anchor fails the build.
"""
import sys

NAME = "92-tu-gta5-upstream-clean.py"

EDITS = [
    ("src/freedreno/vulkan/tu_device.cc",
     "   device->vk.ahb_vendor_usage_compressed = 0x10000000ull;\n",
     "   device->vk.ahb_vendor_usage_compressed = 0ull;\n"),
    ("src/freedreno/vulkan/tu_pipeline.cc",
     "      /* Like MrPurple T30: Eden's MSAA blits expect pixel-center inputs. */\n"
     "      keys[MESA_SHADER_FRAGMENT].force_sample_interp = false;\n",
     "      keys[MESA_SHADER_FRAGMENT].force_sample_interp =\n"
     "         !builder->rasterizer_discard && msaa_info && msaa_info->sampleShadingEnable;\n"),
    ("src/freedreno/vulkan/tu_cmd_buffer.cc",
     'DEBUG_GET_ONCE_BOOL_OPTION(tu_vb_dedup, "TU_VB_DEDUP", true)\n',
     'DEBUG_GET_ONCE_BOOL_OPTION(tu_vb_dedup, "TU_VB_DEDUP", false)\n'),
    ("src/freedreno/common/freedreno_devices.py",
     "        [a7xx_base, a7xx_gen1, GPUProps(has_lpac = False)],\n",
     "        [a7xx_base, a7xx_gen1],\n"),
    ("src/freedreno/common/freedreno_devices.py",
     "        highest_bank_bit = 15,\n"
     "        raw_magic_regs = a730_raw_magic_regs,\n",
     "        raw_magic_regs = a730_raw_magic_regs,\n"),
]


def main():
    files = {}
    for path, old, new in EDITS:
        try:
            s = files.get(path) or open(path, encoding="utf-8").read()
        except OSError as e:
            sys.exit(f"{NAME}: cannot read {path}: {e}")
        count = s.count(old)
        if count != 1:
            sys.exit(f"{NAME}: anchor matched {count}x (want 1) in {path}: {old!r}")
        files[path] = s.replace(old, new, 1)

    for path, s in files.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)

    print(f"{NAME}: applied (UBWC swapchain off, upstream sample-interp, VB dedup off, upstream A722 HBB/lpac)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
