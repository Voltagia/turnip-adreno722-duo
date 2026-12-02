#!/usr/bin/env python3
"""gta5 variant (A/B test on top of -mixed): enable TU_DEBUG_NOUBWC | TU_DEBUG_NOLRZ
by default to isolate whether GTA V water and interior-doorway black tiles come
from UBWC compression or LRZ depth culling.

Run from the Mesa source root after the -mixed patches. A missing anchor fails
the build.
"""
import sys

NAME = "90-tu-gta5-noubwc-nolrz.py"
PATH = "src/freedreno/vulkan/tu_util.cc"
OLD = '   tu_env.start_debug = tu_env.debug = parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options);\n'
NEW = (
    '   tu_env.start_debug = tu_env.debug =\n'
    '      parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options) |\n'
    '      TU_DEBUG_NOUBWC | TU_DEBUG_NOLRZ;\n'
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
    print(f"{NAME}: applied (TU_DEBUG |= TU_DEBUG_NOUBWC | TU_DEBUG_NOLRZ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
