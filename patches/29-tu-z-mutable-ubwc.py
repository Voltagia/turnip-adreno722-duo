#!/usr/bin/env python3
"""Turnip-Z port: keep MUTABLE_FORMAT images tiled (and UBWC) on GPUs without
ubwc_all_formats_compatible (a6xx, a7xx gen1/gen2 such as FD710).

Env TU_Z_MUTABLE (default 1 since v7.40):
  0  upstream behavior (linear + no UBWC when the format list has swaps)
  1  stay tiled, UBWC off (default)
  2  stay tiled, UBWC kept (Turnip-Z default, the default up to v7.39)

v7.40: default 1. With 2, BotW's Magnesis overlay smeared into large dark red
bands on the A722 (also in sherft v5.1, which has the same patch; fine in
faux123 and with 0 or 1): a7xx gen1 cannot read a UBWC image through a view of
another format. 1 keeps the tiling and drops only the compression.
R8G8<->R16 reinterpretation always falls back to linear, as upstream.

v7.7: brought back from v5.1 (where it was 30-tu-z-mutable.py) together with
33/37, for speed: upstream puts these images in linear memory with UBWC off.
The current 30-tu-z-mutable.py only guards QCOM_COMPRESSED swapchains and is
kept alongside this one.

Run from the Mesa source root. All edits are applied or none.
"""
import sys

NAME = "29-tu-z-mutable-ubwc.py"
MARKER = "TU_Z_MUTABLE"
IMAGE = "src/freedreno/vulkan/tu_image.cc"

EDITS = [
    (IMAGE,
     '#include "tu_wsi.h"\n',
     '#include "tu_wsi.h"\n'
     '\n'
     'DEBUG_GET_ONCE_NUM_OPTION(tu_z_mutable, "TU_Z_MUTABLE", 1)\n',
     1),
    (IMAGE,
     '         } else if (!mutable_ubwc_fc) {\n'
     '            if (ubwc_enabled) {\n',
     '         } else if (!mutable_ubwc_fc) {\n'
     '            int64_t z_mutable = debug_get_option_tu_z_mutable();\n'
     '            if (ubwc_enabled && z_mutable < 2) {\n',
     1),
    (IMAGE,
     '            if (r8g8_r16 || fmt_list_has_swaps) {\n',
     '            if (r8g8_r16 || (fmt_list_has_swaps && z_mutable < 1)) {\n',
     1),
]


def main():
    files = {}
    for path, _, _, _ in EDITS:
        if path not in files:
            try:
                files[path] = open(path, encoding="utf-8").read()
            except OSError as e:
                print(f"{NAME}: WARNING cannot read {path}: {e}; skipped")
                return 0
    if any(MARKER in s for s in files.values()):
        print(f"{NAME}: already applied")
        return 0
    for path, old, new, count in EDITS:
        found = files[path].count(old)
        if found != count:
            print(f"{NAME}: WARNING anchor matched {found}x (want {count}) in {path}; "
                  f"upstream changed, patch skipped")
            return 0
        files[path] = files[path].replace(old, new)
    for path, s in files.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    print(f"{NAME}: applied (TU_Z_MUTABLE, default 1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
