#!/usr/bin/env python3
"""gta5 variant (-mixed for FivePocket / GTA V): upstream handling for
MUTABLE_FORMAT images.

GTA V water shows black tiles with the Turnip-Z changes that keep
MUTABLE_FORMAT images tiled and UBWC-compressed (29-tu-z-mutable-ubwc.py)
and the BGRA swap that goes with them (33/37). This variant changes only
their defaults, so the code stays the same as -mixed:

  TU_Z_MUTABLE    2 -> 0      (linear + no UBWC when the view formats swap,
                               as upstream)
  TU_Z_BGRA_SWAP  true -> false (upstream color swap for BGRA8)

Both can still be set back at run time (TU_Z_MUTABLE=2, TU_Z_BGRA_SWAP=1, or
debug.mesa.tu.z.mutable / debug.mesa.tu.z.bgra.swap).

Run from the Mesa source root after the -mixed patches. All edits are applied
or none; a missing anchor fails the build.
"""
import sys

NAME = "90-tu-gta5-upstream-mutable.py"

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
