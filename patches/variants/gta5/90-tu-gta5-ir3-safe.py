#!/usr/bin/env python3
"""gta5 variant (final ir3 compiler diagnostic A/B test on top of -mixed):
Force conservative ir3 shader compilation flags by default:
  IR3_DBG_NOFP16 | IR3_DBG_NOPREAMBLE | IR3_DBG_NOUBOOPT |
  IR3_DBG_NOALIASTEX | IR3_DBG_NOALIASRT | IR3_DBG_FULLSYNC

This isolates whether GTA V (FivePocket) water and interior-doorway black
tiles come from ir3 compiler optimizations or intra-shader cat5/cat6 sync.

Run from the Mesa source root after the -mixed patches. A missing anchor fails
the build.
"""
import sys

NAME = "90-tu-gta5-ir3-safe.py"
PATH = "src/freedreno/ir3/ir3_compiler.c"
OLD = "   ir3_shader_debug = debug_get_option_ir3_shader_debug();\n"
NEW = (
    "   ir3_shader_debug = debug_get_option_ir3_shader_debug() |\n"
    "      IR3_DBG_NOFP16 | IR3_DBG_NOPREAMBLE | IR3_DBG_NOUBOOPT |\n"
    "      IR3_DBG_NOALIASTEX | IR3_DBG_NOALIASRT | IR3_DBG_FULLSYNC;\n"
)


def main():
    try:
        s = open(PATH, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"{NAME}: cannot read {PATH}: {e}")
    if NEW in s:
        print(f"{NAME}: already applied")
        return 0
    count = s.count(OLD)
    if count != 1:
        sys.exit(f"{NAME}: anchor matched {count}x (want 1) in {PATH}")
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(OLD, NEW, 1))
    print(f"{NAME}: applied (ir3 safe diagnostic flags)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
