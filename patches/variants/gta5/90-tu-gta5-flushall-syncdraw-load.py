#!/usr/bin/env python3
"""gta5 variant (A/B diagnostic test on top of -mixed):
1. Enable TU_DEBUG_FLUSHALL | TU_DEBUG_SYNCDRAW by default to test whether
   GTA V (FivePocket) water and interior-doorway black tiles come from a
   missing cache flush / pipeline barrier / draw sync.
2. Enable tu_dont_care_as_load by default to test whether LOAD_OP_DONT_CARE
   discards attachment contents that FivePocket expects preserved.

Run from the Mesa source root after the -mixed patches. A missing anchor fails
the build.
"""
import sys

NAME = "90-tu-gta5-flushall-syncdraw-load.py"

UTIL_PATH = "src/freedreno/vulkan/tu_util.cc"
UTIL_OLD = '   tu_env.start_debug = tu_env.debug = parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options);\n'
UTIL_NEW = (
    '   tu_env.start_debug = tu_env.debug =\n'
    '      parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options) |\n'
    '      TU_DEBUG_FLUSHALL | TU_DEBUG_SYNCDRAW;\n'
)

DRIRC_PATH = "src/freedreno/vulkan/tu_drirc_gen.py"
DRIRC_OLD = '        B("tu_dont_care_as_load", False,\n'
DRIRC_NEW = '        B("tu_dont_care_as_load", True,\n'


def patch_file(path, old, new):
    try:
        s = open(path, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"{NAME}: cannot read {path}: {e}")
    if new in s:
        return "already applied"
    count = s.count(old)
    if count != 1:
        sys.exit(f"{NAME}: anchor matched {count}x (want 1) in {path}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(old, new, 1))
    return "applied"


def main():
    r1 = patch_file(UTIL_PATH, UTIL_OLD, UTIL_NEW)
    r2 = patch_file(DRIRC_PATH, DRIRC_OLD, DRIRC_NEW)
    print(f"{NAME}: tu_util.cc={r1} (FLUSHALL|SYNCDRAW), tu_drirc_gen.py={r2} (tu_dont_care_as_load=True)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
