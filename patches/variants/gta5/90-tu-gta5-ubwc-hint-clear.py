#!/usr/bin/env python3
"""gta5 variant (-mixed for FivePocket / GTA V): disable TP UBWC flag hint and
pass-start clear batching to fix black tiles on water and interior doorways.

Both v7.18-gta5 (TU_Z_TEXFAST=0) and v7.18 standard (PREFER_SYSMEM) still showed
black tiles on water and when opening a door from an interior, while the Qualcomm
system driver did not. This variant tests the two remaining UBWC/clear suspects
while keeping full -mixed speed:

  1. enable_tp_ubwc_flag_hint = False (restores Qualcomm A722 blob value
     REG_A6XX_TPL1_DBG_ECO_CNTL1 = 0x00000700 without bit 18 / 0x40000).
  2. TU_Z_BATCH_CLEARS = false (restores per-attachment flush + WFI on sysmem
     pass-start clears).

Run from the Mesa source root after the -mixed patches. A missing anchor fails
the build.
"""
import sys

NAME = "90-tu-gta5-ubwc-hint-clear.py"

BATCH_OLD = 'DEBUG_GET_ONCE_BOOL_OPTION(tu_z_batch_clears, "TU_Z_BATCH_CLEARS", true)'
BATCH_NEW = 'DEBUG_GET_ONCE_BOOL_OPTION(tu_z_batch_clears, "TU_Z_BATCH_CLEARS", false)'

EDITS = [
    ("src/freedreno/common/freedreno_devices.py",
     "        [a7xx_base, a7xx_gen1, GPUProps(has_lpac = False)],\n",
     "        [a7xx_base, a7xx_gen1, GPUProps(has_lpac = False, enable_tp_ubwc_flag_hint = False)],\n"),
    ("src/freedreno/vulkan/tu_clear_blit.cc", BATCH_OLD, BATCH_NEW),
    ("src/freedreno/vulkan/tu_cmd_buffer.cc", BATCH_OLD, BATCH_NEW),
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

    print(f"{NAME}: applied (enable_tp_ubwc_flag_hint=False, TU_Z_BATCH_CLEARS=false)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
