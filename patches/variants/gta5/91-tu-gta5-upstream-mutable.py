#!/usr/bin/env python3
"""gta5 variant (A/B test on top of -mixed): upstream handling for MUTABLE_FORMAT
images and BGRA8 color swap (paired with 90-tu-gta5-a730-magic-regs.py).

Changes only the defaults of 29-tu-z-mutable-ubwc.py and 33/37:
  TU_Z_MUTABLE    2 -> 0      (linear + no UBWC when view formats swap, as upstream)
  TU_Z_BGRA_SWAP  true -> false (upstream color swap for BGRA8)

Run from the Mesa source root after the -mixed patches. All edits are applied
or none; a missing anchor fails the build.
"""
import sys

NAME = "91-tu-gta5-upstream-mutable.py"

BGRA_OLD = 'DEBUG_GET_ONCE_BOOL_OPTION(tu_z_bgra_swap, "TU_Z_BGRA_SWAP", true)'
BGRA_NEW = 'DEBUG_GET_ONCE_BOOL_OPTION(tu_z_bgra_swap, "TU_Z_BGRA_SWAP", false)'

EDITS = [
    ("src/freedreno/vulkan/tu_image.cc",
     'DEBUG_GET_ONCE_NUM_OPTION(tu_z_mutable, "TU_Z_MUTABLE", 2)',
     'DEBUG_GET_ONCE_NUM_OPTION(tu_z_mutable, "TU_Z_MUTABLE", 0)'),
    ("src/freedreno/fdl/fd6_format_table.c", BGRA_OLD, BGRA_NEW),
    ("src/freedreno/vulkan/tu_pipeline.cc", BGRA_OLD, BGRA_NEW),
    ("src/freedreno/vulkan/tu_clear_blit.cc", BGRA_OLD, BGRA_NEW),
]


def main():
    files = {}
    for path, old, new in EDITS:
        try:
            s = files.get(path) or open(path, encoding="utf-8").read()
        except OSError as e:
            sys.exit(f"{NAME}: cannot read {path}: {e}")
        if s.count(new) == 1 and s.count(old) == 0:
            continue
        if s.count(old) != 1:
            sys.exit(f"{NAME}: anchor matched {s.count(old)}x (want 1) in {path}: {old}")
        files[path] = s.replace(old, new)
    for path, s in files.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    print(f"{NAME}: applied (TU_Z_MUTABLE=0, TU_Z_BGRA_SWAP=false by default)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
